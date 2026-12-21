"""Petites fonctions utilitaires réutilisées dans toute l'interface : icônes,
couleurs, formatage, dimensionnement/armature des boîtes de dialogue,
confirmations, et dessin des motifs de couche."""

from pathlib import Path

import qtawesome as qta
from PySide6.QtCore import Qt, QPointF, QRectF, QSize
from PySide6.QtGui import QBrush, QColor, QIcon, QPainter, QPen
from PySide6.QtWidgets import (
    QApplication,
    QDialog,
    QDialogButtonBox,
    QFrame,
    QLineEdit,
    QMessageBox,
    QScrollArea,
    QTableWidgetItem,
    QVBoxLayout,
    QWidget,
)

from database.db import ProjetThermique
from models.ouvrage import Ouvrage
from service.projet_service import libelle_valeur, seuil_pour, texte_limite_facteur_solaire, valeur_limite
from ui.constants import COLOR_ERROR, COLOR_SUCCESS, COLOR_WHITE, MOTIFS_BRUSH_STYLE
from ui.paths import BASE_DIR, STYLE_PATH

def dessiner_motif_couche(painter: QPainter, rect: QRectF, couleur_hex: str, motif: str) -> None:
    couleur = QColor(couleur_hex)
    if motif in MOTIFS_BRUSH_STYLE:
        painter.fillRect(rect, QBrush(couleur, MOTIFS_BRUSH_STYLE[motif]))
    else:
        painter.fillRect(rect, couleur.lighter(118))
        painter.save()
        painter.setClipRect(rect)
        painter.setPen(QPen(couleur.darker(150), 1))
        if motif == "briques":
            pas = 14
            y = rect.top()
            decalage = 0
            while y < rect.bottom():
                painter.drawLine(QPointF(rect.left(), y), QPointF(rect.right(), y))
                x = rect.left() + decalage
                while x < rect.right():
                    painter.drawLine(QPointF(x, y), QPointF(x, min(y + pas, rect.bottom())))
                    x += pas * 2
                decalage = 0 if decalage else pas
                y += pas
        elif motif == "cercles":
            pas = 16
            y = rect.top() + pas / 2
            while y < rect.bottom():
                x = rect.left() + pas / 2
                while x < rect.right():
                    painter.drawEllipse(QPointF(x, y), 4, 4)
                    x += pas
                y += pas
        elif motif == "chevrons":
            pas = 12
            hauteur = max(rect.height(), 1)
            x = rect.left() - hauteur
            while x < rect.right():
                painter.drawLine(QPointF(x, rect.bottom()), QPointF(x + hauteur / 2, rect.top()))
                painter.drawLine(QPointF(x + hauteur / 2, rect.top()), QPointF(x + hauteur, rect.bottom()))
                x += pas
        painter.restore()


def fa_icon(name: str, color: str = COLOR_WHITE) -> QIcon:
    """Charge une icône Font Awesome (via qtawesome) dans une couleur donnée."""
    return qta.icon(name, color=color)


def couleur_texte_lisible(couleur_hex: str) -> str:
    couleur = QColor(couleur_hex)
    if not couleur.isValid():
        return COLOR_WHITE
    luminance = (0.299 * couleur.red() + 0.587 * couleur.green() + 0.114 * couleur.blue()) / 255
    return "#111827" if luminance > 0.6 else COLOR_WHITE


def format_zone(zone_code: str) -> str:
    if not zone_code:
        return ""
    return zone_code.replace("_", " ")


# Prépare les seuils et les libellés réglementaires affichés dans l'interface.
def regulatory_info(ouvrage: Ouvrage, type_element: str) -> dict[str, str]:
    """Rassemble les informations réglementaires à afficher pour un type d'élément."""
    coefficient_texte = "Renseignez d'abord les données générales."
    facteur_solaire_texte = "Renseignez d'abord les données générales."
    try:
        if type_element == "baie":
            seuils = seuil_pour(ouvrage.usageBatiment, ouvrage.zoneClimatique)
            coefficient_texte = (
                f"U simple vitrage ≤ {seuils['u_vitrage_simple_max']} ; "
                f"U double vitrage ≤ {seuils['u_vitrage_double_max']} W/(m².K)"
            )
            facteur_solaire_texte = texte_limite_facteur_solaire(ouvrage)
        else:
            limite = valeur_limite(type_element, ouvrage)
            if limite is None:
                coefficient_texte = "Aucun seuil prescriptif pour cet élément dans le tableau 3."
            else:
                coefficient_texte = f"{libelle_valeur(type_element)} ≤ {limite} (référentiel togolais/UEMOA)"
    except (ValueError, KeyError, TypeError) as erreur:
        coefficient_texte = f"Seuil indicatif indisponible : {erreur}"
    return {
        "zone": format_zone(ouvrage.zoneClimatique) or "Non définie",
        "usage": ouvrage.usageBatiment or "Non défini",
        "coefficient": coefficient_texte,
        "facteur_solaire": facteur_solaire_texte,
    }


def load_stylesheet() -> str:
    if STYLE_PATH.exists():
        return STYLE_PATH.read_text(encoding="utf-8")
    return ""


def status_item(conforme: bool | None) -> QTableWidgetItem:
    if conforme is None:
        item = QTableWidgetItem("Non évalué")
        item.setIcon(fa_icon("fa5s.question-circle", "#92400e"))
        item.setForeground(QColor("#92400e"))
    elif conforme:
        item = QTableWidgetItem("Dans les seuils")
        item.setIcon(fa_icon("fa5s.check-circle", COLOR_WHITE))
        item.setForeground(QColor(COLOR_SUCCESS))
    else:
        item = QTableWidgetItem("Hors seuils")
        item.setIcon(fa_icon("fa5s.times-circle", COLOR_ERROR))
        item.setForeground(QColor(COLOR_ERROR))
    item.setTextAlignment(Qt.AlignCenter)
    return item


def readonly_line(value: str = "") -> QLineEdit:
    line = QLineEdit(value)
    line.setReadOnly(True)
    return line


def taille_dialogue_adaptee(largeur_preferee: int, hauteur_preferee: int) -> QSize:
    ecran = QApplication.primaryScreen()
    if ecran is None:
        return QSize(largeur_preferee, hauteur_preferee)
    disponible = ecran.availableGeometry()
    largeur = min(largeur_preferee, max(480, disponible.width() - 60))
    hauteur = min(hauteur_preferee, max(420, disponible.height() - 90))
    return QSize(largeur, hauteur)


# Crée une boîte de dialogue avec contenu défilant et boutons fixes.
def construire_dialogue_defilant(dialog: QDialog) -> QVBoxLayout:
    outer = QVBoxLayout(dialog)
    outer.setContentsMargins(0, 0, 0, 0)
    outer.setSpacing(0)

    scroll = QScrollArea()
    scroll.setWidgetResizable(True)
    scroll.setFrameShape(QFrame.NoFrame)
    scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarAlwaysOff)

    content = QWidget()
    content_layout = QVBoxLayout(content)
    content_layout.setContentsMargins(16, 16, 16, 8)
    content_layout.setSpacing(10)
    scroll.setWidget(content)

    outer.addWidget(scroll, 1)
    dialog._zone_boutons = QVBoxLayout()
    dialog._zone_boutons.setContentsMargins(16, 8, 16, 16)
    outer.addLayout(dialog._zone_boutons)
    return content_layout


def ajouter_boutons_dialogue(dialog: QDialog, boutons: QDialogButtonBox) -> None:
    dialog._zone_boutons.addWidget(boutons)


# Demande confirmation avant une action qui peut faire perdre des modifications.
def question_confirmation(
    parent: QWidget, titre: str, texte: str, avec_annuler: bool = False
) -> QMessageBox.StandardButton:
    boite = QMessageBox(parent)
    boite.setWindowTitle(titre)
    boite.setText(texte)
    boite.setIcon(QMessageBox.Question)
    boutons = QMessageBox.Yes | QMessageBox.No
    if avec_annuler:
        boutons |= QMessageBox.Cancel
    boite.setStandardButtons(boutons)
    boite.setDefaultButton(QMessageBox.Cancel if avec_annuler else QMessageBox.No)
    boite.button(QMessageBox.Yes).setText("Oui")
    boite.button(QMessageBox.No).setText("Non")
    if avec_annuler:
        boite.button(QMessageBox.Cancel).setText("Annuler")
    return boite.exec()


# Fournit un ouvrage au projet, en le créant s'il n'existe pas encore.
def ensure_ouvrage(projet: ProjetThermique) -> Ouvrage:
    if projet.ouvrage is None:
        projet.ouvrage = Ouvrage()
    return projet.ouvrage


def unique_project_path() -> Path:
    dossier = BASE_DIR / "Projets"
    dossier.mkdir(exist_ok=True)
    base = dossier / "Nouveau_projet.trm"
    if not base.exists():
        return base
    index = 2
    while True:
        candidate = dossier / f"Nouveau_projet_{index}.trm"
        if not candidate.exists():
            return candidate
        index += 1

