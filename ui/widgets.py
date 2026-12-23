
import math

from PySide6.QtCore import Qt, QRectF, QSize, Signal
from PySide6.QtGui import QColor, QPainter, QPen
from PySide6.QtWidgets import (
    QFormLayout,
    QFrame,
    QGroupBox,
    QHBoxLayout,
    QLabel,
    QPushButton,
    QScrollArea,
    QSizePolicy,
    QVBoxLayout,
    QWidget,
)

from models.couche import Couche
from models.ouvrage import Ouvrage
from ui.constants import COLOR_WHITE
from ui.helpers import dessiner_motif_couche, fa_icon, regulatory_info

class MessageBanner(QFrame):
    """Bandeau de message affiché directement dans la page, sans ouvrir de fenêtre."""

    ERROR_STYLE = "background:#fca5a5; border:1px solid #f87171;"
    SUCCESS_STYLE = "background:#bbf7d0; border:1px solid #86efac;"
    ERROR_TEXT_STYLE = "color:#7f1d1d; font-weight:600; background:transparent; border:none;"
    SUCCESS_TEXT_STYLE = "color:#14532d; font-weight:600; background:transparent; border:none;"

    def __init__(self) -> None:
        super().__init__()
        self.setObjectName("messageBanner")
        self.setVisible(False)
        layout = QHBoxLayout(self)
        layout.setContentsMargins(14, 10, 14, 10)
        self.icon_label = QLabel()
        self.icon_label.setObjectName("messageBannerIcon")
        self.icon_label.setStyleSheet("background:transparent; border:none;")
        self.text_label = QLabel("")
        self.text_label.setWordWrap(True)
        self.text_label.setObjectName("messageBannerText")
        layout.addWidget(self.icon_label)
        layout.addWidget(self.text_label, 1)

    def show_message(self, text: str, kind: str = "error") -> None:
        icon_name = "fa5s.ban" if kind == "error" else "fa5s.check-circle"
        icon_color = "#7f1d1d" if kind == "error" else COLOR_WHITE
        self.icon_label.setPixmap(fa_icon(icon_name, icon_color).pixmap(QSize(18, 18)))
        self.setStyleSheet(self.ERROR_STYLE if kind == "error" else self.SUCCESS_STYLE)
        self.text_label.setStyleSheet(self.ERROR_TEXT_STYLE if kind == "error" else self.SUCCESS_TEXT_STYLE)
        self.text_label.setText(text)
        self.setVisible(True)

    def clear(self) -> None:
        self.text_label.setText("")
        self.setVisible(False)


class ConfirmBanner(QFrame):
    """Bandeau de confirmation (Oui/Non) intégré à la page, sans fenêtre supplémentaire."""

    confirmed = Signal()
    cancelled = Signal()

    def __init__(self, confirm_label: str = "Confirmer", cancel_label: str = "Annuler") -> None:
        super().__init__()
        self.setObjectName("messageBanner")
        self.setStyleSheet(MessageBanner.ERROR_STYLE)
        self.setVisible(False)
        layout = QVBoxLayout(self)
        layout.setContentsMargins(14, 10, 14, 10)
        top = QHBoxLayout()
        icon_label = QLabel()
        icon_label.setPixmap(fa_icon("fa5s.exclamation-triangle", "#7f1d1d").pixmap(QSize(18, 18)))
        icon_label.setStyleSheet("background:transparent; border:none;")
        self.text_label = QLabel("")
        self.text_label.setWordWrap(True)
        self.text_label.setStyleSheet(MessageBanner.ERROR_TEXT_STYLE)
        top.addWidget(icon_label)
        top.addWidget(self.text_label, 1)
        layout.addLayout(top)
        actions = QHBoxLayout()
        actions.addStretch()
        self.cancel_button = QPushButton(fa_icon("fa5s.times"), cancel_label)
        self.confirm_button = QPushButton(fa_icon("fa5s.check"), confirm_label)
        self.cancel_button.clicked.connect(self._on_cancel)
        self.confirm_button.clicked.connect(self._on_confirm)
        actions.addWidget(self.cancel_button)
        actions.addWidget(self.confirm_button)
        layout.addLayout(actions)

    def show_confirm(self, text: str) -> None:
        self.text_label.setText(text)
        self.setVisible(True)

    def clear(self) -> None:
        self.text_label.setText("")
        self.setVisible(False)

    def _on_confirm(self) -> None:
        self.clear()
        self.confirmed.emit()

    def _on_cancel(self) -> None:
        self.clear()
        self.cancelled.emit()


class RegulatoryInfoBox(QGroupBox):
    """Bandeau récapitulatif des informations réglementaires applicables à un élément."""

    def __init__(self) -> None:
        super().__init__("Exigences réglementaires")
        form = QFormLayout(self)
        self.zone_value = QLabel("-")
        self.usage_value = QLabel("-")
        self.tgbv_value = QLabel("-")
        self.coefficient_value = QLabel("-")
        self.coefficient_value.setWordWrap(True)
        self.facteur_solaire_value = QLabel("-")
        self.facteur_solaire_value.setWordWrap(True)
        form.addRow("Zone climatique", self.zone_value)
        form.addRow("Usage du bâtiment", self.usage_value)
        form.addRow("Taux global des baies vitrées (TGBV)", self.tgbv_value)
        form.addRow("Coefficient de transmission thermique (W/m²·K)", self.coefficient_value)
        form.addRow("Facteur solaire (FS)", self.facteur_solaire_value)
        self.facteur_solaire_row = form.rowCount() - 1
        self._form = form

    # Met à jour les exigences thermiques affichées pour l'ouvrage.
    def refresh(self, ouvrage: Ouvrage, type_element: str) -> None:
        infos = regulatory_info(ouvrage, type_element)
        self.zone_value.setText(infos["zone"])
        self.usage_value.setText(infos["usage"])
        self.tgbv_value.setText(infos["tgbv"])
        self.coefficient_value.setText(infos["coefficient"])
        self.facteur_solaire_value.setText(infos["facteur_solaire"])
        est_baie = type_element == "baie"
        self._form.setRowVisible(self.facteur_solaire_row, est_baie)


class SectionPage(QWidget):
    """Page generique de l'assistant : titre + contenu defilant + boutons Precedent/Suivant."""

    previous_requested = Signal()
    next_requested = Signal()

    def __init__(self, title: str) -> None:
        super().__init__()
        self.main_layout = QVBoxLayout(self)
        self.main_layout.setContentsMargins(24, 20, 24, 16)
        self.main_layout.setSpacing(16)

        self.title_label = QLabel(title)
        self.title_label.setObjectName("pageTitle")
        self.main_layout.addWidget(self.title_label)


        self._content_container = QWidget()
        self._content_container.setObjectName("contentContainer")
        self.content_layout = QVBoxLayout(self._content_container)
        self.content_layout.setContentsMargins(0, 0, 4, 0)
        self.content_layout.setSpacing(14)

        self._scroll_area = QScrollArea()
        self._scroll_area.setWidgetResizable(True)
        self._scroll_area.setFrameShape(QFrame.NoFrame)
        self._scroll_area.setObjectName("pageScrollArea")
        self._scroll_area.setWidget(self._content_container)
        self.main_layout.addWidget(self._scroll_area, 1)

        nav = QHBoxLayout()
        nav.addStretch()
        self.previous_button = QPushButton(fa_icon("fa5s.arrow-left"), "Précédent")
        self.next_button = QPushButton(fa_icon("fa5s.arrow-right"), "Suivant")
        self.previous_button.clicked.connect(self.previous_requested.emit)
        self.next_button.clicked.connect(self.next_requested.emit)
        nav.addWidget(self.previous_button)
        nav.addWidget(self.next_button)
        self.main_layout.addLayout(nav)

    def set_nav(self, previous_enabled: bool, next_enabled: bool) -> None:
        self.previous_button.setEnabled(previous_enabled)
        self.next_button.setEnabled(next_enabled)


class CrossSectionWidget(QWidget):
    """Dessine la coupe schematique d'une paroi (empilement de ses couches + legende)."""

    def __init__(self) -> None:
        super().__init__()
        self.couches: list[Couche] = []
        self.setMinimumHeight(150)

    def set_couches(self, couches: list[Couche]) -> None:
        self.couches = couches
        self.update()

    def paintEvent(self, event) -> None:
        painter = QPainter(self)
        painter.setRenderHint(QPainter.Antialiasing)
        painter.fillRect(self.rect(), QColor("#ffffff"))
        if not self.couches:
            painter.setPen(QColor("#64748b"))
            painter.drawText(self.rect(), Qt.AlignCenter, "Ajoutez au moins une couche")
            return

        margin = 12
        legend_width = min(260, max(150, self.width() // 3))
        draw_rect = self.rect().adjusted(margin, margin, -legend_width - margin, -margin)
        total = sum(max(couche.epaisseur, 0.1) for couche in self.couches)
        y = draw_rect.top()
        painter.setPen(QPen(QColor("#334155"), 1))
        for index, couche in enumerate(self.couches, start=1):
            height = max(18, draw_rect.height() * max(couche.epaisseur, 0.1) / total)
            rect = QRectF(draw_rect.left(), y, draw_rect.width(), height)
            dessiner_motif_couche(painter, rect, couche.couleur, couche.motif)
            painter.setPen(QPen(QColor("#334155"), 1))
            painter.drawRect(rect)
            painter.drawText(rect, Qt.AlignCenter, str(index))
            y += height

        x = draw_rect.right() + 18
        y_text = margin + 18
        painter.setPen(QColor("#0f172a"))
        for index, couche in enumerate(self.couches, start=1):
            painter.fillRect(QRectF(x, y_text - 11, 14, 14), QColor(couche.couleur))
            painter.drawText(
                QRectF(x + 22, y_text - 16, legend_width - 30, 34),
                Qt.AlignVCenter | Qt.TextWordWrap,
                f"{index}. {couche.materiau.nom} - {couche.epaisseur:.1f} cm",
            )
            y_text += 34


class CompassWidget(QWidget):
    """Boussole cliquable pour choisir l'orientation d'une baie vitree (Nord, Sud, ...)."""

    orientation_changed = Signal(str)

    DIRECTIONS = ["Nord", "Nord-Est", "Est", "Sud-Est", "Sud", "Sud-Ouest", "Ouest", "Nord-Ouest"]

    def __init__(self) -> None:
        super().__init__()
        self.orientation = "Nord"
        self.setMinimumSize(220, 220)
        self.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Expanding)

    def mousePressEvent(self, event) -> None:
        center = self.rect().center()
        dx = event.position().x() - center.x()
        dy = center.y() - event.position().y()
        angle = (math.degrees(math.atan2(dx, dy)) + 360) % 360
        index = int((angle + 22.5) // 45) % 8
        self.orientation = self.DIRECTIONS[index]
        self.orientation_changed.emit(self.orientation)
        self.update()

    def paintEvent(self, event) -> None:
        painter = QPainter(self)
        painter.setRenderHint(QPainter.Antialiasing)
        side = min(self.width(), self.height()) - 18
        rect = QRectF((self.width() - side) / 2, (self.height() - side) / 2, side, side)
        colors = ["#bfdbfe", "#d9f99d", "#bbf7d0", "#fde68a", "#fecaca", "#fed7aa", "#ddd6fe", "#bae6fd"]
        for index, direction in enumerate(self.DIRECTIONS):
            painter.setBrush(QColor("#0f766e" if direction == self.orientation else colors[index]))
            painter.setPen(QPen(QColor("#ffffff"), 2))
            painter.drawPie(rect, int((90 - index * 45 - 22.5) * 16), int(-45 * 16))
        painter.setPen(QColor("#0f172a"))
        painter.drawText(rect, Qt.AlignCenter, self.orientation)

