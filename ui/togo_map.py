"""Carte interactive du Togo permettant de choisir la region du projet en
cliquant directement sur la carte (remplace la selection par liste
deroulante). Reprend le meme decoupage geographique (5 regions) et la
meme palette noir/blanc/rouge que la maquette de reference fournie.

Fournit egalement EmplacementDialog : la boite de dialogue ouverte depuis
le champ « Emplacement » des donnees generales, qui regroupe la carte et
le choix de la localite au meme endroit."""

import json
import math

from PySide6.QtCore import QPointF, QRectF, Qt, Signal
from PySide6.QtGui import QColor, QPainter, QPainterPath, QPen
from PySide6.QtWidgets import (
    QComboBox,
    QDialog,
    QDialogButtonBox,
    QFormLayout,
    QLabel,
    QLineEdit,
    QSizePolicy,
    QVBoxLayout,
    QWidget,
)

from ui.constants import LOCALITES
from ui.paths import BASE_DIR

TOGO_REGIONS_PATH = BASE_DIR / "data" / "togo_regions.json"

NOM_REGION_APPLICATION = {
    "Savanes": "Savane",
    "Kara": "Kara",
    "Centre": "Centrale",
    "Plateaux": "Plateaux",
    "Maritime": "Maritime",
}

COULEUR_FOND = QColor("#ffffff")
COULEUR_BORD = QColor("#111111")
COULEUR_SURVOL = QColor("#e6e6e6")
COULEUR_SELECTION = QColor("#e11212")
COULEUR_SELECTION_BORD = QColor("#7a0a0a")


class TogoMapWidget(QWidget):
    """Carte cliquable des 5 regions du Togo : une region est mise en rouge
    quand elle est selectionnee, comme sur la carte HTML de reference."""

    region_selected = Signal(str)

    def __init__(self) -> None:
        super().__init__()
        self.setMinimumSize(260, 340)
        self.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Expanding)
        self.setMouseTracking(True)
        self._regions: list[dict] = []
        self._region_selectionnee: str | None = None
        self._region_survolee: str | None = None
        self._charger_regions()

    def _charger_regions(self) -> None:
        with open(TOGO_REGIONS_PATH, encoding="utf-8") as f:
            geojson = json.load(f)

        lons: list[float] = []
        lats: list[float] = []
        anneaux_par_region: list[tuple[str, list[list[tuple[float, float]]]]] = []

        for feature in geojson["features"]:
            nom_brut = feature["properties"]["name"]
            nom = NOM_REGION_APPLICATION.get(nom_brut, nom_brut)
            geometrie = feature["geometry"]
            polygones = (
                geometrie["coordinates"]
                if geometrie["type"] == "MultiPolygon"
                else [geometrie["coordinates"]]
            )
            anneaux: list[list[tuple[float, float]]] = []
            for polygone in polygones:
                for anneau in polygone:
                    points = [(lon, lat) for lon, lat in anneau]
                    anneaux.append(points)
                    for lon, lat in points:
                        lons.append(lon)
                        lats.append(lat)
            anneaux_par_region.append((nom, anneaux))

        self._lon_min, self._lon_max = min(lons), max(lons)
        self._lat_min, self._lat_max = min(lats), max(lats)
        self._anneaux_par_region = anneaux_par_region
        self._regenerer_chemins()

    def _regenerer_chemins(self) -> None:
        marge = 12
        largeur_dispo = max(self.width() - 2 * marge, 1)
        hauteur_dispo = max(self.height() - 2 * marge, 1)

        etendue_lon = max(self._lon_max - self._lon_min, 1e-9)
        etendue_lat = max(self._lat_max - self._lat_min, 1e-9)
        # Cette correction réduit la déformation est-ouest à la latitude moyenne du Togo.
        correction = math.cos(math.radians((self._lat_min + self._lat_max) / 2))
        echelle = min(largeur_dispo / (etendue_lon * correction), hauteur_dispo / etendue_lat)

        largeur_carte = etendue_lon * correction * echelle
        hauteur_carte = etendue_lat * echelle
        decalage_x = marge + (largeur_dispo - largeur_carte) / 2
        decalage_y = marge + (hauteur_dispo - hauteur_carte) / 2

        def projeter(lon: float, lat: float) -> QPointF:
            x = decalage_x + (lon - self._lon_min) * correction * echelle
            y = decalage_y + (self._lat_max - lat) * echelle
            return QPointF(x, y)

        self._regions = []
        for nom, anneaux in self._anneaux_par_region:
            chemins = []
            for anneau in anneaux:
                chemin = QPainterPath()
                points = [projeter(lon, lat) for lon, lat in anneau]
                if not points:
                    continue
                chemin.moveTo(points[0])
                for point in points[1:]:
                    chemin.lineTo(point)
                chemin.closeSubpath()
                chemins.append(chemin)
            self._regions.append({"nom": nom, "chemins": chemins})

    def resizeEvent(self, event) -> None:
        self._regenerer_chemins()
        super().resizeEvent(event)

    def region_actuelle(self) -> str | None:
        return self._region_selectionnee

    # Sélectionne et met en valeur la région choisie sur la carte.
    def definir_region(self, nom: str) -> None:
        """Selectionne une region par programme (ex. au chargement d'un projet),
        sans emettre le signal region_selected."""
        if nom != self._region_selectionnee:
            self._region_selectionnee = nom or None
            self.update()

    def _region_sous_le_point(self, position: QPointF) -> str | None:
        for region in self._regions:
            for chemin in region["chemins"]:
                if chemin.contains(position):
                    return region["nom"]
        return None

    def mouseMoveEvent(self, event) -> None:
        nom = self._region_sous_le_point(event.position())
        if nom != self._region_survolee:
            self._region_survolee = nom
            self.setCursor(Qt.PointingHandCursor if nom else Qt.ArrowCursor)
            self.update()

    def leaveEvent(self, event) -> None:
        if self._region_survolee is not None:
            self._region_survolee = None
            self.update()
        super().leaveEvent(event)

    def mousePressEvent(self, event) -> None:
        nom = self._region_sous_le_point(event.position())
        if nom:
            self._region_selectionnee = nom
            self.update()
            self.region_selected.emit(nom)

    def paintEvent(self, event) -> None:
        painter = QPainter(self)
        painter.setRenderHint(QPainter.Antialiasing)
        for region in self._regions:
            nom = region["nom"]
            if nom == self._region_selectionnee:
                painter.setBrush(COULEUR_SELECTION)
                painter.setPen(QPen(COULEUR_SELECTION_BORD, 2.5))
            elif nom == self._region_survolee:
                painter.setBrush(COULEUR_SURVOL)
                painter.setPen(QPen(COULEUR_BORD, 2))
            else:
                painter.setBrush(COULEUR_FOND)
                painter.setPen(QPen(COULEUR_BORD, 1.5))
            for chemin in region["chemins"]:
                painter.drawPath(chemin)

        if self._region_survolee and self._region_survolee != self._region_selectionnee:
            painter.setPen(QColor("#111827"))
            painter.drawText(QRectF(0, self.height() - 22, self.width(), 20), Qt.AlignCenter, self._region_survolee)


class ClickableLineEdit(QLineEdit):
    """Champ texte en lecture seule qui se comporte comme un bouton : un
    clic dessus (ou sur l'icone) emet le signal `clicked`."""

    clicked = Signal()

    def __init__(self, value: str = "") -> None:
        super().__init__(value)
        self.setReadOnly(True)
        self.setCursor(Qt.PointingHandCursor)

    def mousePressEvent(self, event) -> None:
        self.clicked.emit()
        super().mousePressEvent(event)


class EmplacementDialog(QDialog):
    """Boite de dialogue regroupant la carte du Togo et le choix de la
    localite : on clique une region sur la carte, puis on choisit la
    localite dans la liste qui apparait juste en dessous."""

    def __init__(self, region_initiale: str = "", localite_initiale: str = "", parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self.setWindowTitle("Choisir l'emplacement")
        self.resize(420, 560)

        layout = QVBoxLayout(self)

        self.carte = TogoMapWidget()
        layout.addWidget(self.carte)

        form = QFormLayout()
        self.region_label = QLabel("Aucune région sélectionnée")
        self.region_label.setObjectName("metricLabel")
        self.localite = QComboBox()
        form.addRow("Région *", self.region_label)
        form.addRow("Localité *", self.localite)
        layout.addLayout(form)

        boutons = QDialogButtonBox(QDialogButtonBox.Ok | QDialogButtonBox.Cancel)
        boutons.button(QDialogButtonBox.Ok).setText("Valider")
        boutons.button(QDialogButtonBox.Cancel).setText("Annuler")
        boutons.accepted.connect(self.accept)
        boutons.rejected.connect(self.reject)
        layout.addWidget(boutons)

        self.carte.region_selected.connect(self._region_choisie)

        self._region = region_initiale
        if region_initiale:
            self.carte.definir_region(region_initiale)
            self.region_label.setText(region_initiale)
            self.localite.addItems(LOCALITES.get(region_initiale, ()))
            if localite_initiale:
                self.localite.setCurrentText(localite_initiale)

    def _region_choisie(self, region: str) -> None:
        self._region = region
        self.region_label.setText(region)
        self.localite.clear()
        self.localite.addItems(LOCALITES.get(region, ()))

    def region_selectionnee(self) -> str:
        return self._region

    def localite_selectionnee(self) -> str:
        return self.localite.currentText()
