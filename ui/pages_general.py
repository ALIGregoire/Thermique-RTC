
from PySide6.QtCore import Qt, Signal
from PySide6.QtGui import QPixmap
from PySide6.QtWidgets import (
    QComboBox,
    QDialog,
    QDoubleSpinBox,
    QFormLayout,
    QFrame,
    QGroupBox,
    QLabel,
    QLineEdit,
    QPushButton,
    QVBoxLayout,
    QWidget,
)

from database.db import ProjetThermique
from models.maitreOuvrage import MaitreOuvrage
from models.signataire import Signataire
from service.projet_service import USAGES_BATIMENT, erreurs_donnees_generales, erreurs_donnees_projet
from ui.constants import LOCALITES, ZONE_PAR_REGION
from ui.helpers import ensure_ouvrage, fa_icon, format_zone, readonly_line
from ui.paths import LOGO_PATH
from ui.togo_map import ClickableLineEdit, EmplacementDialog
from ui.widgets import MessageBanner, SectionPage

DEFAULT_REGION = "Maritime"
DEFAULT_LOCALITE = "Lome"


class IntroductionPage(SectionPage):
    """Premiere page affichee : logo, description du logiciel, bouton Demarrer."""

    start_requested = Signal()

    def __init__(self) -> None:
        super().__init__("Introduction")
        self.title_label.hide()
        hero = QFrame()
        hero.setObjectName("hero")
        layout = QVBoxLayout(hero)
        layout.setAlignment(Qt.AlignCenter)

        logo_plate = QFrame()
        logo_plate.setObjectName("logoPlate")
        logo_layout = QVBoxLayout(logo_plate)
        logo_layout.setContentsMargins(28, 18, 28, 18)
        logo = QLabel()
        logo.setAlignment(Qt.AlignCenter)
        logo_pixmap = QPixmap(str(LOGO_PATH))
        if not logo_pixmap.isNull():
            logo.setPixmap(
                logo_pixmap.scaledToWidth(320, Qt.SmoothTransformation)
            )
        else:
            logo.setText("ThermoRTC")
            logo.setObjectName("heroTitle")
        logo_layout.addWidget(logo)

        subtitle = QLabel(
            "ThermoRTC est un logiciel de bureau qui permet de comparer les caractéristiques thermiques "
            "d’un bâtiment aux seuils du référentiel RTCM de référence : il guide l’utilisateur à travers "
            "la création d’un projet, la saisie des données générales de l’ouvrage puis la "
            "description détaillée de son enveloppe thermique et baies vitrées."
        )
        subtitle.setObjectName("heroSubtitle")
        subtitle.setWordWrap(True)
        subtitle.setAlignment(Qt.AlignCenter)
        subtitle.setMaximumWidth(640)
        start = QPushButton(fa_icon("fa5s.play", "#0f766e"), "Démarrer")
        start.setObjectName("primaryButton")
        start.clicked.connect(self.start_requested.emit)
        layout.addStretch()
        layout.addWidget(logo_plate, alignment=Qt.AlignCenter)
        layout.addSpacing(6)
        layout.addWidget(subtitle, alignment=Qt.AlignCenter)
        layout.addSpacing(18)
        layout.addWidget(start, alignment=Qt.AlignCenter)
        layout.addStretch()
        self.content_layout.addWidget(hero)
        self.previous_button.hide()


class GeneralDataPage(SectionPage):
    """Page "Données générales" : region/localite, zone climatique, usage, TGBV."""

    data_changed = Signal()

    def __init__(self, projet: ProjetThermique) -> None:
        super().__init__("Données générales")
        self.projet = projet

        form_box = QGroupBox("Localisation et usage")
        form = QFormLayout(form_box)

        self.emplacement = ClickableLineEdit()
        self.emplacement.setPlaceholderText("Cliquez pour choisir la région et la localité")
        self.emplacement.clicked.connect(self._ouvrir_choix_emplacement)
        self._region_actuelle = ""
        self._localite_actuelle = ""

        self.zone = readonly_line()
        self._zone_code = ""
        self.usage = QComboBox()
        self.usage.addItems(USAGES_BATIMENT)
        self.tgbv = QDoubleSpinBox()
        self.tgbv.setRange(0, 100)
        self.tgbv.setSuffix(" %")
        self.tgbv.setDecimals(1)
        self.tgbv.setSingleStep(0.5)
        self.tgbv.setValue(0)

        self.error = QLabel("")
        self.error.setObjectName("errorText")
        self.banner = MessageBanner()
        self.tgbv_note = QLabel(
            "L'approche prescriptive ne s'applique pas dans le cas où le TGBV "
            "est supérieur à 45% de la surface des murs extérieurs."
        )
        self.tgbv_note.setObjectName("limitBox")

        form.addRow("Emplacement *", self.emplacement)
        form.addRow("Zone climatique", self.zone)
        form.addRow("Usage du bâtiment *", self.usage)
        form.addRow("TGBV *", self.tgbv)

        self.content_layout.addWidget(form_box)
        self.content_layout.addWidget(self.tgbv_note)
        self.content_layout.addWidget(self.banner)
        self.content_layout.addWidget(self.error)
        self.content_layout.addStretch()

        self.usage.currentTextChanged.connect(self.save)
        self.tgbv.valueChanged.connect(self._check_tgbv)
        self.tgbv.valueChanged.connect(self.save)
        self.load()

    def _ouvrir_choix_emplacement(self) -> None:
        region_depart = self._region_actuelle or DEFAULT_REGION
        localite_depart = self._localite_actuelle or DEFAULT_LOCALITE
        dialogue = EmplacementDialog(region_depart, localite_depart, self)
        if dialogue.exec() == QDialog.Accepted:
            region = dialogue.region_selectionnee()
            localite = dialogue.localite_selectionnee()
            if region and localite:
                self._region_actuelle = region
                self._localite_actuelle = localite
                self.emplacement.setText(f"{region} - {localite}")
                self._update_zone()
                self.save()

    def _check_tgbv(self, value: float) -> None:
        if value > 45:
            self.banner.show_message("Le TGBV dépasse la plage couverte par les données RTCM de référence (0 à 45 %).")
            self.tgbv.blockSignals(True)
            self.tgbv.setValue(45)
            self.tgbv.blockSignals(False)
        else:
            self.banner.clear()

    def _update_zone(self) -> None:
        self._zone_code = ZONE_PAR_REGION.get(self._region_actuelle, "")
        self.zone.setText(format_zone(self._zone_code))

    # Recharge la localisation et les paramètres thermiques du projet.
    def load(self) -> None:
        self._loading = True
        try:
            ouvrage = ensure_ouvrage(self.projet)
            if ouvrage.emplacement:
                parts = ouvrage.emplacement.split(" - ", 1)
                region, localite = parts[0], (parts[1] if len(parts) > 1 else "")
            else:
                region, localite = DEFAULT_REGION, DEFAULT_LOCALITE
            if region in LOCALITES:
                self._region_actuelle = region
                self._localite_actuelle = localite or (LOCALITES[region][0] if LOCALITES[region] else "")
                self.emplacement.setText(f"{self._region_actuelle} - {self._localite_actuelle}")
            if ouvrage.zoneClimatique:
                self._zone_code = ouvrage.zoneClimatique
                self.zone.setText(format_zone(self._zone_code))
            else:
                self._update_zone()
            if ouvrage.usageBatiment:
                self.usage.setCurrentText(ouvrage.usageBatiment)
            self.tgbv.setValue(ouvrage.tgbv or 0)
        finally:
            self._loading = False

    # Enregistre la localisation, l'usage, la zone et le TGBV saisis.
    def save(self) -> None:
        if getattr(self, "_loading", False):
            # Ignore les sauvegardes jusqu'à la synchronisation complète des champs.
            return
        ouvrage = ensure_ouvrage(self.projet)
        ouvrage.emplacement = f"{self._region_actuelle} - {self._localite_actuelle}"
        ouvrage.zoneClimatique = self._zone_code
        ouvrage.usageBatiment = self.usage.currentText()
        ouvrage.tgbv = self.tgbv.value()
        self.validate()
        self.data_changed.emit()

    # Contrôle les champs requis avant de passer à l'étape suivante.
    def validate(self) -> bool:
        self.save_without_signal()
        erreurs = erreurs_donnees_generales(ensure_ouvrage(self.projet))
        if erreurs:
            self.error.setText("\n".join(erreurs))
            return False
        self.error.setText("")
        return True

    def save_without_signal(self) -> None:
        if getattr(self, "_loading", False):
            return
        if not self._region_actuelle or not self._localite_actuelle:
            return
        ouvrage = ensure_ouvrage(self.projet)
        ouvrage.emplacement = f"{self._region_actuelle} - {self._localite_actuelle}"
        ouvrage.zoneClimatique = self._zone_code
        ouvrage.usageBatiment = self.usage.currentText()
        ouvrage.tgbv = self.tgbv.value()


class ProjectDataPage(SectionPage):
    """Page "Données du projet" : infos generales + maitre d'ouvrage + signataire."""

    data_changed = Signal()

    def __init__(self, projet: ProjetThermique) -> None:
        super().__init__("Données du projet")
        self.projet = projet
        container = QWidget()
        self.form_layout = QVBoxLayout(container)

        self.usage = readonly_line()
        self.intitule = QLineEdit()
        self.adresse = QLineEdit()
        self.emplacement = readonly_line()

        self.mo_nom = QLineEdit()
        self.mo_adresse = QLineEdit()
        self.mo_tel = QLineEdit()
        self.mo_fax = QLineEdit()
        self.mo_email = QLineEdit()

        self.sg_nom = QLineEdit()
        self.sg_adresse = QLineEdit()
        self.sg_tel = QLineEdit()
        self.sg_fax = QLineEdit()
        self.sg_email = QLineEdit()

        self.error = QLabel("")
        self.error.setObjectName("errorText")
        self.error.setWordWrap(True)
       
        self.form_layout.addWidget(self.error)
        self.form_layout.addWidget(self._ouvrage_box())
        self.form_layout.addWidget(self._personne_box("Maître d'ouvrage", "mo"))
        self.form_layout.addWidget(self._personne_box("Signataire", "sg"))
        self.form_layout.addStretch()
        self.content_layout.addWidget(container)

        for widget in self.findChildren(QLineEdit):
            widget.textChanged.connect(self.save)
        self.load()

    def _ouvrage_box(self) -> QGroupBox:
        box = QGroupBox("Ouvrage")
        form = QFormLayout(box)
        form.addRow("Usage du bâtiment", self.usage)
        form.addRow("Intitulé du projet *", self.intitule)
        form.addRow("Adresse *", self.adresse)
        form.addRow("Emplacement", self.emplacement)
        return box

    def _personne_box(self, title: str, prefix: str) -> QGroupBox:
        box = QGroupBox(title)
        form = QFormLayout(box)
        adresse_label = "Adresse (facultatif)" if prefix == "sg" else "Adresse *"
        form.addRow("Nom et prénom *", getattr(self, f"{prefix}_nom"))
        form.addRow(adresse_label, getattr(self, f"{prefix}_adresse"))
        form.addRow("Téléphone *", getattr(self, f"{prefix}_tel"))
        form.addRow("Fax (facultatif)", getattr(self, f"{prefix}_fax"))
        form.addRow("Email *", getattr(self, f"{prefix}_email"))
        return box

    # Recharge l'identification du projet et les coordonnées des intervenants.
    def load(self) -> None:
        self._loading = True
        try:
            ouvrage = ensure_ouvrage(self.projet)
            self.usage.setText(ouvrage.usageBatiment)
            self.intitule.setText(ouvrage.intitule)
            self.adresse.setText(ouvrage.adresse)
            self.emplacement.setText(ouvrage.emplacement)
            self.mo_nom.setText(ouvrage.maitreOuvrage.nomPrenom)
            self.mo_adresse.setText(ouvrage.maitreOuvrage.adresse)
            self.mo_tel.setText(ouvrage.maitreOuvrage.telephone)
            self.mo_fax.setText(ouvrage.maitreOuvrage.fax)
            self.mo_email.setText(ouvrage.maitreOuvrage.email)
            self.sg_nom.setText(ouvrage.signataire.nomPrenom)
            self.sg_adresse.setText(ouvrage.signataire.adresse)
            self.sg_tel.setText(ouvrage.signataire.telephone)
            self.sg_fax.setText(ouvrage.signataire.fax)
            self.sg_email.setText(ouvrage.signataire.email)
        finally:
            self._loading = False

    # Enregistre les informations administratives du projet.
    def save(self) -> None:
        if getattr(self, "_loading", False):
            return
        ouvrage = ensure_ouvrage(self.projet)
        ouvrage.intitule = self.intitule.text().strip()
        ouvrage.adresse = self.adresse.text().strip()
        ouvrage.maitreOuvrage = MaitreOuvrage(
            None,
            self.mo_nom.text().strip(),
            self.mo_adresse.text().strip(),
            self.mo_tel.text().strip(),
            self.mo_fax.text().strip(),
            self.mo_email.text().strip(),
        )
        ouvrage.signataire = Signataire(
            None,
            self.sg_nom.text().strip(),
            self.sg_adresse.text().strip(),
            self.sg_tel.text().strip(),
            self.sg_fax.text().strip(),
            self.sg_email.text().strip(),
        )
        self.validate(show_errors=False)
        self.data_changed.emit()

    # Vérifie les informations requises pour la fiche technique.
    def validate(self, show_errors: bool = True) -> bool:
        self.save_without_signal()
        erreurs = erreurs_donnees_projet(ensure_ouvrage(self.projet))
        if erreurs:
            if show_errors:
                self.error.setText("\n".join(erreurs))
            return False
        self.error.setText("")
        return True

    def save_without_signal(self) -> None:
        if getattr(self, "_loading", False):
            return
        ouvrage = ensure_ouvrage(self.projet)
        ouvrage.intitule = self.intitule.text().strip()
        ouvrage.adresse = self.adresse.text().strip()
        ouvrage.maitreOuvrage = MaitreOuvrage(
            None,
            self.mo_nom.text().strip(),
            self.mo_adresse.text().strip(),
            self.mo_tel.text().strip(),
            self.mo_fax.text().strip(),
            self.mo_email.text().strip(),
        )
        ouvrage.signataire = Signataire(
            None,
            self.sg_nom.text().strip(),
            self.sg_adresse.text().strip(),
            self.sg_tel.text().strip(),
            self.sg_fax.text().strip(),
            self.sg_email.text().strip(),
        )

