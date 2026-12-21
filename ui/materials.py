
from PySide6.QtCore import QSize, Qt
from PySide6.QtGui import QColor
from PySide6.QtWidgets import (
    QColorDialog,
    QComboBox,
    QDialog,
    QDialogButtonBox,
    QDoubleSpinBox,
    QFormLayout,
    QFrame,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QListWidget,
    QListWidgetItem,
    QPushButton,
    QVBoxLayout,
    QWidget,
)

from models.couche import Couche
from models.materiau import Materiau
from service.bibliotheque import charger_bibliotheque_par_categorie
from ui.constants import ICONES_CATEGORIES, MOTIFS_DISPONIBLES, PALETTE_COULEURS_COUCHES
from ui.helpers import (
    ajouter_boutons_dialogue,
    construire_dialogue_defilant,
    couleur_texte_lisible,
    fa_icon,
    taille_dialogue_adaptee,
)
from ui.widgets import MessageBanner

class MaterialCard(QFrame):
    """Petite carte affichant un materiau (nom + lambda, masse volumique, chaleur specifique)."""

    def __init__(self, materiau: Materiau, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self.materiau = materiau
        self.setObjectName("materialCard")
        self.setProperty("selected", False)
        self.setCursor(Qt.PointingHandCursor)

        layout = QVBoxLayout(self)
        layout.setContentsMargins(12, 10, 12, 10)
        layout.setSpacing(6)

        en_tete = QHBoxLayout()
        en_tete.setSpacing(8)
        icone = QLabel()
        icone.setPixmap(fa_icon("fa5s.layer-group", "#0f766e").pixmap(QSize(16, 16)))
        en_tete.addWidget(icone)
        nom = QLabel(materiau.nom)
        nom.setObjectName("materialName")
        nom.setWordWrap(True)
        en_tete.addWidget(nom, 1)
        layout.addLayout(en_tete)

        badges = QHBoxLayout()
        badges.setSpacing(6)
        for texte in (
            f"λ  {materiau._lambda:g} W/(m·K)",
            f"ρ (masse volumique)  {materiau.masseVolumique:g} kg/m³",
            f"c  {materiau.chaleurSpecifique:g} J/(kg·K)",
        ):
            badge = QLabel(texte)
            badge.setObjectName("materialBadge")
            badges.addWidget(badge)
        badges.addStretch(1)
        layout.addLayout(badges)

    def set_selected(self, selected: bool) -> None:
        self.setProperty("selected", selected)
        self.style().unpolish(self)
        self.style().polish(self)


class MaterialLibraryDialog(QDialog):
    """Boite de dialogue pour choisir un materiau dans la bibliotheque (par categorie ou recherche)."""

    def __init__(self, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self.setWindowTitle("Bibliothèque de matériaux")
        self.resize(760, 520)
        self.selected_material: Materiau | None = None
        self.categories = charger_bibliotheque_par_categorie()
        self.tous_les_materiaux = [
            (categorie, materiau)
            for categorie, materiaux in self.categories.items()
            for materiau in materiaux
        ]

        layout = QVBoxLayout(self)
        layout.setSpacing(10)

        entete = QHBoxLayout()
        entete.setSpacing(10)
        icone_titre = QLabel()
        icone_titre.setPixmap(fa_icon("fa5s.book-open", "#0f766e").pixmap(QSize(24, 24)))
        entete.addWidget(icone_titre)
        titres = QVBoxLayout()
        titres.setSpacing(0)
        titre = QLabel("Bibliothèque de matériaux")
        titre.setObjectName("dialogTitle")
        sous_titre = QLabel("Choisissez un matériau de référence à appliquer à la couche.")
        sous_titre.setObjectName("dialogSubtitle")
        titres.addWidget(titre)
        titres.addWidget(sous_titre)
        entete.addLayout(titres, 1)
        layout.addLayout(entete)

        self.search = QLineEdit()
        self.search.setPlaceholderText("Rechercher un matériau (ex. béton, laine de verre…)")
        self.search.setClearButtonEnabled(True)
        self.search.addAction(fa_icon("fa5s.search", "#64748b"), QLineEdit.LeadingPosition)
        self.search.textChanged.connect(self._filtrer)
        layout.addWidget(self.search)

        body = QHBoxLayout()
        body.setSpacing(10)
        self.category_list = QListWidget()
        self.category_list.setObjectName("categoryList")
        self.material_list = QListWidget()
        self.material_list.setObjectName("materialList")
        self.material_list.setSpacing(2)
        self.material_list.setUniformItemSizes(False)
        body.addWidget(self.category_list, 1)
        body.addWidget(self.material_list, 2)
        layout.addLayout(body, 1)

        self.banner = MessageBanner()
        layout.addWidget(self.banner)

        buttons = QDialogButtonBox(QDialogButtonBox.Ok | QDialogButtonBox.Cancel)
        buttons.button(QDialogButtonBox.Ok).setText("Choisir ce matériau")
        buttons.button(QDialogButtonBox.Ok).setIcon(fa_icon("fa5s.check"))
        buttons.button(QDialogButtonBox.Cancel).setText("Annuler")
        buttons.accepted.connect(self.accept)
        buttons.rejected.connect(self.reject)
        layout.addWidget(buttons)

        # Connecter ce signal avant la sélection initiale met à jour sa surbrillance.
        self.material_list.currentRowChanged.connect(self._mettre_a_jour_selection)
        self.material_list.itemClicked.connect(lambda _item: self._mettre_a_jour_selection(self.material_list.currentRow()))
        self.material_list.itemDoubleClicked.connect(lambda _item: self.accept())

        for categorie in self.categories.keys():
            item = QListWidgetItem(fa_icon(ICONES_CATEGORIES.get(categorie, "fa5s.layer-group"), "#0f766e"), categorie)
            self.category_list.addItem(item)
        self.category_list.currentTextChanged.connect(self._load_category)
        if self.category_list.count():
            self.category_list.setCurrentRow(0)

    def _peupler_materiaux(self, materiaux: list[Materiau]) -> None:
        self.material_list.clear()
        for materiau in materiaux:
            item = QListWidgetItem(self.material_list)
            carte = MaterialCard(materiau)
            item.setSizeHint(carte.sizeHint())
            self.material_list.addItem(item)
            self.material_list.setItemWidget(item, carte)
        if self.material_list.count():
            self.material_list.setCurrentRow(0)
        self._mettre_a_jour_selection(self.material_list.currentRow())

    def _load_category(self, category: str) -> None:
        if self.search.text().strip():
            return
        self._peupler_materiaux(self.categories.get(category, []))

    def _filtrer(self, texte: str) -> None:
        texte = texte.strip().lower()
        if not texte:
            self.category_list.setEnabled(True)
            self._load_category(self._categorie_courante())
            return
        self.category_list.setEnabled(False)
        resultats = [
            materiau
            for _categorie, materiau in self.tous_les_materiaux
            if texte in materiau.nom.lower()
        ]
        self._peupler_materiaux(resultats)

    def _categorie_courante(self) -> str:
        item = self.category_list.currentItem()
        return item.text() if item else ""

    def _mettre_a_jour_selection(self, row: int) -> None:
        for index in range(self.material_list.count()):
            carte = self.material_list.itemWidget(self.material_list.item(index))
            if isinstance(carte, MaterialCard):
                carte.set_selected(index == row)

    # Retourne une copie du matériau choisi dans la bibliothèque.
    def accept(self) -> None:
        row = self.material_list.currentRow()
        if row < 0:
            self.banner.show_message("Choisissez un matériau.")
            return
        carte = self.material_list.itemWidget(self.material_list.item(row))
        source = carte.materiau
        self.selected_material = Materiau(
            source.id,
            source.nom,
            source._lambda,
            source.masseVolumique,
            source.chaleurSpecifique,
        )
        super().accept()


class LayerDialog(QDialog):
    """Boite de dialogue de creation/edition d'une couche (materiau, epaisseur, motif, couleur)."""

    def __init__(
        self,
        materiau: Materiau | None = None,
        parent: QWidget | None = None,
        motifs_exclus: set[str] | None = None,
        couleurs_exclues: set[str] | None = None,
        couche_existante: Couche | None = None,
    ) -> None:
        super().__init__(parent)
        self.couche_existante = couche_existante
        self.setWindowTitle("Modifier la couche" if couche_existante is not None else "Couche")
        self.resize(taille_dialogue_adaptee(480, 520))
        self.setMinimumSize(380, 360)
        self.couche: Couche | None = None
        self.motifs_exclus = motifs_exclus or set()
        self.couleurs_exclues = {c.lower() for c in (couleurs_exclues or set())}
        self.color = next(
            (c for c in PALETTE_COULEURS_COUCHES if c.lower() not in self.couleurs_exclues),
            "#9fb7c9",
        )
        if couche_existante is not None:
            self.color = couche_existante.couleur

        layout = construire_dialogue_defilant(self)

        form = QFormLayout()
        self.nom = QLineEdit()
        self.epaisseur = QDoubleSpinBox()
        self.epaisseur.setRange(0.1, 500)
        self.epaisseur.setDecimals(1)
        self.epaisseur.setSingleStep(0.5)
        self.epaisseur.setSuffix(" cm")
        self.epaisseur.setValue(2.0)
        self.lambda_ = QDoubleSpinBox()
        self.lambda_.setRange(0.001, 1000)
        self.lambda_.setDecimals(3)
        self.lambda_.setSingleStep(0.01)
        self.lambda_.setValue(1.000)
        self.masse_volumique = QDoubleSpinBox()
        self.masse_volumique.setRange(0, 10000)
        self.masse_volumique.setDecimals(0)
        self.masse_volumique.setSingleStep(10)
        self.masse_volumique.setSuffix(" kg/m³")
        self.masse_volumique.setValue(1000)
        self.chaleur = QDoubleSpinBox()
        self.chaleur.setRange(0, 10000)
        self.chaleur.setDecimals(0)
        self.chaleur.setSingleStep(10)
        self.chaleur.setSuffix(" J/(kg·K)")
        self.chaleur.setValue(1000)

        self.pattern = QComboBox()
        motifs_disponibles = [m for m in MOTIFS_DISPONIBLES if m not in self.motifs_exclus]
        self.pattern.addItems(motifs_disponibles or MOTIFS_DISPONIBLES)
        
        note_motif = None

        self.color_button = QPushButton(fa_icon("fa5s.palette"), "Choisir une couleur")
        self.color_button.clicked.connect(self.pick_color)

        if couche_existante is not None:
            self.nom.setText(couche_existante.materiau.nom)
            self.epaisseur.setValue(couche_existante.epaisseur * 100)
            self.lambda_.setValue(couche_existante.materiau._lambda)
            self.masse_volumique.setValue(couche_existante.materiau.masseVolumique)
            self.chaleur.setValue(couche_existante.materiau.chaleurSpecifique)
            index_motif = self.pattern.findText(couche_existante.motif)
            if index_motif < 0:
                self.pattern.addItem(couche_existante.motif)
                index_motif = self.pattern.count() - 1
            self.pattern.setCurrentIndex(index_motif)
        elif materiau is not None:
            self.nom.setText(materiau.nom)
            self.nom.setReadOnly(True)
            self.lambda_.setValue(materiau._lambda)
            self.lambda_.setReadOnly(True)
            self.masse_volumique.setValue(materiau.masseVolumique)
            self.masse_volumique.setReadOnly(True)
            self.chaleur.setValue(materiau.chaleurSpecifique)
            self.chaleur.setReadOnly(True)

        form.addRow("Référence *", self.nom)
        form.addRow("Épaisseur *", self.epaisseur)
        form.addRow("Conductivité (λ) *", self.lambda_)
        form.addRow("Masse volumique (ρ) *", self.masse_volumique)
        form.addRow("Chaleur spécifique *", self.chaleur)
        form.addRow("Motif", self.pattern)
        if note_motif is not None:
            form.addRow("", note_motif)
        form.addRow("Couleur", self.color_button)
        layout.addLayout(form)

        self.banner = MessageBanner()
        layout.addWidget(self.banner)
        layout.addStretch()

        buttons = QDialogButtonBox(QDialogButtonBox.Ok | QDialogButtonBox.Cancel)
        buttons.button(QDialogButtonBox.Ok).setText("Valider")
        buttons.button(QDialogButtonBox.Cancel).setText("Annuler")
        buttons.accepted.connect(self.accept)
        buttons.rejected.connect(self.reject)
        ajouter_boutons_dialogue(self, buttons)

        self._appliquer_couleur_bouton()

    def _appliquer_couleur_bouton(self) -> None:
        texte = couleur_texte_lisible(self.color)
        bordure = "#0f172a" if texte == "#111827" else "transparent"
        self.color_button.setStyleSheet(
            f"background:{self.color}; color:{texte}; border:1px solid {bordure}; "
            f"border-radius:6px; padding:8px 14px; font-weight:600;"
        )
        self.color_button.setIcon(fa_icon("fa5s.palette", texte))

    # Choisit une couleur libre pour distinguer les couches du schéma.
    def pick_color(self) -> None:
        color = QColorDialog.getColor(QColor(self.color), self)
        if not color.isValid():
            return
        est_couleur_actuelle = (
            self.couche_existante is not None and color.name().lower() == self.couche_existante.couleur.lower()
        )
        if color.name().lower() in self.couleurs_exclues and not est_couleur_actuelle:
            self.banner.show_message(
                "Cette couleur est déjà utilisée par une autre couche de cet élément. "
                "Choisissez une couleur différente."
            )
            return
        self.color = color.name()
        self.banner.clear()
        self._appliquer_couleur_bouton()

    # Valide les propriétés de la couche avant de la renvoyer.
    def accept(self) -> None:
        if not self.nom.text().strip():
            self.banner.show_message("La référence du matériau est obligatoire.")
            return
        est_couleur_actuelle = (
            self.couche_existante is not None and self.color.lower() == self.couche_existante.couleur.lower()
        )
        if self.color.lower() in self.couleurs_exclues and not est_couleur_actuelle:
            self.banner.show_message(
                "Cette couleur est déjà utilisée par une autre couche de cet élément. "
                "Choisissez une couleur différente."
            )
            return
        materiau = Materiau(
            None,
            self.nom.text().strip(),
            self.lambda_.value(),
            self.masse_volumique.value(),
            self.chaleur.value(),
        )
        if self.couche_existante is not None:
            self.couche_existante.materiau = materiau
            self.couche_existante.epaisseur = self.epaisseur.value() / 100
            self.couche_existante.couleur = self.color
            self.couche_existante.motif = self.pattern.currentText()
            self.couche = self.couche_existante
        else:
            self.couche = Couche(None, 0, self.epaisseur.value() / 100, materiau, self.color, self.pattern.currentText())
        super().accept()

