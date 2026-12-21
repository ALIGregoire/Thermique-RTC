
from PySide6.QtCore import Signal
from PySide6.QtCore import Qt
from PySide6.QtGui import QAction
from PySide6.QtWidgets import (
    QCheckBox,
    QDialog,
    QDialogButtonBox,
    QDoubleSpinBox,
    QFormLayout,
    QGroupBox,
    QHBoxLayout,
    QHeaderView,
    QLabel,
    QLineEdit,
    QMenu,
    QMessageBox,
    QPushButton,
    QSlider,
    QTabWidget,
    QTableWidget,
    QTableWidgetItem,
    QVBoxLayout,
    QWidget,
)

from database.db import ProjetThermique
from models.couche import Couche
from service.calculs import coefficients_echange_par_defaut
from service.projet_service import (
    ajouter_element,
    collection_ouvrage,
    libelle_valeur,
    nouvelle_paroi,
    supprimer_element,
    valeur_projet,
    verifier_element,
)
from ui.constants import COLOR_NEUTRAL
from ui.helpers import ajouter_boutons_dialogue, construire_dialogue_defilant, ensure_ouvrage, fa_icon, question_confirmation, readonly_line, status_item, taille_dialogue_adaptee
from ui.materials import LayerDialog, MaterialLibraryDialog
from ui.view3d import LayerStack3DView
from ui.widgets import CrossSectionWidget, MessageBanner, RegulatoryInfoBox, SectionPage

class ElementDialog(QDialog):
    """Boite de dialogue de creation/edition d'une paroi opaque (mur, toiture, plancher) :
    gere la liste de ses couches et, pour mur/toiture, les resistances superficielles."""

    TYPES_AVEC_RESISTANCES_SUPERFICIELLES = {"toiture", "mur"}

    def __init__(self, type_element: str, parent: QWidget | None = None, element=None) -> None:
        super().__init__(parent)
        self.type_element = type_element
        self.element_existant = element
        self.setWindowTitle("Modifier l'élément" if element is not None else "Créer un élément")
        self.resize(taille_dialogue_adaptee(1020, 640))
        self.setMinimumSize(640, 480)
        self.element = None
        self.couches: list[Couche] = list(element.couches) if element is not None else []
        self.horizontal = type_element == "toiture"

        layout = construire_dialogue_defilant(self)


        form = QFormLayout()
        self.reference = QLineEdit(element.reference if element is not None else "")
        form.addRow("Référence *", self.reference)
        layout.addLayout(form)

        tools = QHBoxLayout()
        self.add_button = QPushButton(fa_icon("fa5s.plus"), "Ajouter une couche")
        self.delete_button = QPushButton(fa_icon("fa5s.trash"), "Supprimer")
        self.up_button = QPushButton(fa_icon("fa5s.arrow-up"), "")
        self.up_button.setToolTip("Déplacer la couche vers le haut")
        self.down_button = QPushButton(fa_icon("fa5s.arrow-down"), "")
        self.down_button.setToolTip("Déplacer la couche vers le bas")
        tools.addWidget(self.add_button)
        tools.addWidget(self.delete_button)
        tools.addWidget(self.up_button)
        tools.addWidget(self.down_button)
        tools.addStretch()
        layout.addLayout(tools)


        self.table = QTableWidget(0, 6)
        self.table.setHorizontalHeaderLabels(
            ["Couche", "Épaisseur (cm)", "Conductivité λ", "Résistance R", "Masse volumique ρ", "Chaleur spécifique c"]
        )
        self.table.setToolTip("Double-cliquez sur une couche pour la modifier")
        self.table.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeToContents)
        self.table.horizontalHeader().setStretchLastSection(True)
        self.table.horizontalHeader().setMinimumSectionSize(90)
        self.table.setMinimumHeight(150)
        self.table.cellDoubleClicked.connect(self.edit_layer)
        layout.addWidget(self.table, 1)

        bottom_row = QHBoxLayout()
        bottom_row.setSpacing(14)

        preview_col = QVBoxLayout()
        preview_title = QLabel("Aperçu de la coupe")
        preview_title.setObjectName("dialogSubtitle")
        preview_col.addWidget(preview_title)

        self.preview_tabs = QTabWidget()
        self.preview_tabs.setMinimumHeight(220)
        self.preview_tabs.setMaximumHeight(300)

        self.preview = CrossSectionWidget()
        self.preview_tabs.addTab(self.preview, fa_icon("fa5s.layer-group", COLOR_NEUTRAL), "Coupe 2D")

        self.preview_3d = LayerStack3DView()
        tab_3d = QWidget()
        tab_3d_layout = QVBoxLayout(tab_3d)
        tab_3d_layout.setContentsMargins(0, 4, 0, 0)
        tab_3d_layout.setSpacing(4)
        tab_3d_layout.addWidget(self.preview_3d, 1)

        controls_3d = QHBoxLayout()
        controls_3d.setSpacing(10)
        controls_3d.addWidget(QLabel("Vue éclatée"))
        self.explode_slider = QSlider(Qt.Horizontal)
        self.explode_slider.setRange(0, 100)
        self.explode_slider.setValue(0)
        self.explode_slider.setFixedWidth(110)
        self.explode_slider.setToolTip("Ecarte les couches pour mieux les distinguer")
        controls_3d.addWidget(self.explode_slider)
        self.heat_checkbox = QCheckBox("Simuler l'échange de chaleur")
        controls_3d.addWidget(self.heat_checkbox)
        self.sun_checkbox = QCheckBox("Soleil")
        self.sun_checkbox.setChecked(True)
        controls_3d.addWidget(self.sun_checkbox)
        reset_view_button = QPushButton(fa_icon("fa5s.sync", COLOR_NEUTRAL), "")
        reset_view_button.setToolTip("Réinitialiser la vue")
        reset_view_button.setFixedWidth(32)
        controls_3d.addWidget(reset_view_button)
        controls_3d.addStretch()
        tab_3d_layout.addLayout(controls_3d)

        self.preview_tabs.addTab(tab_3d, fa_icon("fa5s.cube", COLOR_NEUTRAL), "Vue 3D")
        preview_col.addWidget(self.preview_tabs)
        bottom_row.addLayout(preview_col, 3)

        self.explode_slider.valueChanged.connect(lambda v: self.preview_3d.set_explode(v / 100.0))
        self.heat_checkbox.toggled.connect(self.preview_3d.set_show_heat)
        self.sun_checkbox.toggled.connect(self.preview_3d.set_show_sun)
        reset_view_button.clicked.connect(self.preview_3d.reset_view)

        if type_element in self.TYPES_AVEC_RESISTANCES_SUPERFICIELLES:
            self.rsi_box = self._construire_boite_resistances_superficielles(element)
            bottom_row.addWidget(self.rsi_box, 2)
        else:
            self.coef_interieur = None
            self.coef_exterieur = None

        layout.addLayout(bottom_row)

        self.total = QLabel("Coefficient final : -")
        self.total.setObjectName("metricLabel")
        self.error = QLabel("")
        self.error.setObjectName("errorText")
        layout.addWidget(self.total)
        layout.addWidget(self.error)

        buttons = QDialogButtonBox(QDialogButtonBox.Ok | QDialogButtonBox.Cancel)
        self.ok_button = buttons.button(QDialogButtonBox.Ok)
        self.ok_button.setText("Enregistrer" if element is not None else "Accepter")
        self.ok_button.setEnabled(False)
        buttons.button(QDialogButtonBox.Cancel).setText("Annuler")
        buttons.rejected.connect(self.reject)
        buttons.accepted.connect(self.accept)
        ajouter_boutons_dialogue(self, buttons)

        menu = QMenu(self)
        from_lib = QAction(fa_icon("fa5s.book", COLOR_NEUTRAL), "Depuis la bibliothèque de matériaux", self)
        custom = QAction(fa_icon("fa5s.edit", COLOR_NEUTRAL), "Matériau personnalisé", self)
        from_lib.triggered.connect(self.add_from_library)
        custom.triggered.connect(self.add_custom)
        menu.addAction(from_lib)
        menu.addAction(custom)
        self.add_button.setMenu(menu)
        self.delete_button.clicked.connect(self.delete_selected)
        self.up_button.clicked.connect(lambda: self.move_selected(-1))
        self.down_button.clicked.connect(lambda: self.move_selected(1))
        self.reference.textChanged.connect(self.update_state)
        self.refresh_layers()

    def _construire_boite_resistances_superficielles(self, element) -> QGroupBox:
        h_i_defaut, h_e_defaut = coefficients_echange_par_defaut(self.horizontal)
        h_i_initial = (getattr(element, "coefficientEchangeInterieur", None) or h_i_defaut) if element else h_i_defaut
        h_e_initial = (getattr(element, "coefficientEchangeExterieur", None) or h_e_defaut) if element else h_e_defaut

        box = QGroupBox("Résistances superficielles (intérieure / extérieure)")
        form = QFormLayout(box)
        form.setRowWrapPolicy(QFormLayout.WrapLongRows)
        form.setHorizontalSpacing(10)
        form.setVerticalSpacing(6)


        self.coef_interieur = QDoubleSpinBox()
        self.coef_interieur.setRange(0.1, 100)
        self.coef_interieur.setDecimals(2)
        self.coef_interieur.setSingleStep(0.1)
        self.coef_interieur.setSuffix(" W/(m²·K)")
        self.coef_interieur.setValue(h_i_initial)

        self.coef_exterieur = QDoubleSpinBox()
        self.coef_exterieur.setRange(0.1, 100)
        self.coef_exterieur.setDecimals(2)
        self.coef_exterieur.setSingleStep(0.1)
        self.coef_exterieur.setSuffix(" W/(m²·K)")
        self.coef_exterieur.setValue(h_e_initial)

        self.rsi_label = readonly_line()
        self.rse_label = readonly_line()

        form.addRow("Coefficient d'échange intérieur (hi) *", self.coef_interieur)
        form.addRow("Résistance superficielle intérieure (Rsi)", self.rsi_label)
        form.addRow("Coefficient d'échange extérieur (he) *", self.coef_exterieur)
        form.addRow("Résistance superficielle extérieure (Rse)", self.rse_label)

        self.coef_interieur.valueChanged.connect(self._rafraichir_resistances_superficielles)
        self.coef_exterieur.valueChanged.connect(self._rafraichir_resistances_superficielles)
        self._rafraichir_resistances_superficielles()
        return box

    def _rafraichir_resistances_superficielles(self) -> None:
        if self.coef_interieur is None:
            return
        rsi = 1 / self.coef_interieur.value() if self.coef_interieur.value() else 0.0
        rse = 1 / self.coef_exterieur.value() if self.coef_exterieur.value() else 0.0
        self.rsi_label.setText(f"{rsi:.3f} m².K/W")
        self.rse_label.setText(f"{rse:.3f} m².K/W")
        self.update_state()

    def _motifs_utilises(self) -> set[str]:
        return {couche.motif for couche in self.couches}

    def _couleurs_utilisees(self) -> set[str]:
        return {couche.couleur for couche in self.couches}

    def add_from_library(self) -> None:
        library = MaterialLibraryDialog(self)
        if library.exec() == QDialog.Accepted and library.selected_material is not None:
            dialog = LayerDialog(
                library.selected_material,
                self,
                motifs_exclus=self._motifs_utilises(),
                couleurs_exclues=self._couleurs_utilisees(),
            )
            if dialog.exec() == QDialog.Accepted and dialog.couche is not None:
                self.add_layer(dialog.couche)

    def add_custom(self) -> None:
        dialog = LayerDialog(
            parent=self,
            motifs_exclus=self._motifs_utilises(),
            couleurs_exclues=self._couleurs_utilisees(),
        )
        if dialog.exec() == QDialog.Accepted and dialog.couche is not None:
            self.add_layer(dialog.couche)

    def edit_layer(self, row: int, _column: int) -> None:
        if row < 0 or row >= len(self.couches):
            return
        couche = self.couches[row]
        motifs_autres = {c.motif for i, c in enumerate(self.couches) if i != row}
        couleurs_autres = {c.couleur for i, c in enumerate(self.couches) if i != row}
        dialog = LayerDialog(
            parent=self,
            motifs_exclus=motifs_autres,
            couleurs_exclues=couleurs_autres,
            couche_existante=couche,
        )
        if dialog.exec() == QDialog.Accepted and dialog.couche is not None:
            self.refresh_layers()

    def add_layer(self, couche: Couche) -> None:
        couche.ordre = len(self.couches) + 1
        self.couches.append(couche)
        self.refresh_layers()

    # Retire la couche sélectionnée de la composition.
    def delete_selected(self) -> None:
        row = self.table.currentRow()
        if row >= 0:
            self.couches.pop(row)
            self.refresh_layers()

    def move_selected(self, direction: int) -> None:
        row = self.table.currentRow()
        new_row = row + direction
        if row < 0 or new_row < 0 or new_row >= len(self.couches):
            return
        self.couches[row], self.couches[new_row] = self.couches[new_row], self.couches[row]
        self.refresh_layers()
        self.table.selectRow(new_row)

    # Met à jour le tableau des couches et leur aperçu.
    def refresh_layers(self) -> None:
        self.table.setRowCount(len(self.couches))
        for index, couche in enumerate(self.couches):
            couche.ordre = index + 1
            values = [
                f"{index + 1}. {couche.materiau.nom}",
                f"{couche.epaisseur * 100:.1f}",
                f"{couche.materiau._lambda:.3f}",
                f"{couche.resistance:.3f}",
                f"{couche.materiau.masseVolumique:.0f}",
                f"{couche.materiau.chaleurSpecifique:.0f}",
            ]
            for column, value in enumerate(values):
                item = QTableWidgetItem(value)
                item.setFlags(item.flags() & ~Qt.ItemIsEditable)
                self.table.setItem(index, column, item)
        self.preview.set_couches(self.couches)
        self.preview_3d.set_couches(self.couches)
        self.update_state()

    def _paroi_apercu(self):
        tmp = nouvelle_paroi(self.type_element, self.reference.text().strip() or "aperçu", self.couches)
        if self.coef_interieur is not None:
            tmp.coefficientEchangeInterieur = self.coef_interieur.value()
            tmp.coefficientEchangeExterieur = self.coef_exterieur.value()
        return tmp

    # Met ' jour la validation et la valeur thermique affich'e.
    def update_state(self) -> None:
        if not hasattr(self, "ok_button"):
            return
        has_reference = bool(self.reference.text().strip())
        has_layers = bool(self.couches)
        self.ok_button.setEnabled(has_reference and has_layers)
        if not has_layers:
            self.error.setText("Ajoutez au moins une couche pour créer l'élément.")
            self.total.setText("Coefficient final : -")
            return
        self.error.setText("" if has_reference else "La référence est obligatoire.")
        tmp = self._paroi_apercu()
        if self.type_element in {"sol", "pilotis"}:
            self.total.setText(f"R final : {tmp.resistance_totale:.3f} m2.K/W")
        else:
            self.total.setText(f"U final : {valeur_projet(tmp, self.type_element):.3f} W/m2.K")

    # Valide les couches puis crée ou met à jour la paroi.
    def accept(self) -> None:
        if not self.reference.text().strip() or not self.couches:
            self.update_state()
            return
        for index, couche in enumerate(self.couches, start=1):
            couche.ordre = index
        if self.element_existant is not None:
            self.element_existant.reference = self.reference.text().strip()
            self.element_existant.couches = self.couches
            if self.coef_interieur is not None:
                self.element_existant.coefficientEchangeInterieur = self.coef_interieur.value()
                self.element_existant.coefficientEchangeExterieur = self.coef_exterieur.value()
            self.element = self.element_existant
        else:
            self.element = nouvelle_paroi(self.type_element, self.reference.text().strip(), self.couches)
            if self.coef_interieur is not None:
                self.element.coefficientEchangeInterieur = self.coef_interieur.value()
                self.element.coefficientEchangeExterieur = self.coef_exterieur.value()
        super().accept()


class ElementListPage(SectionPage):
    """Page listant les elements d'un type donne (toitures, murs, planchers...) avec
    ajout/edition/suppression et affichage des exigences reglementaires."""

    data_changed = Signal()

    def __init__(self, title: str, type_element: str, projet: ProjetThermique) -> None:
        super().__init__(title)
        self.type_element = type_element
        self.projet = projet
        self.table = QTableWidget(0, 3)
        self.table.setHorizontalHeaderLabels(
            ["Référence", "Résistance" if type_element in {"sol", "pilotis"} else "Coefficient", "Conforme"]
        )
        self.table.horizontalHeader().setSectionResizeMode(QHeaderView.Stretch)
        self.table.setEditTriggers(QTableWidget.NoEditTriggers)
        self.table.setSelectionBehavior(QTableWidget.SelectRows)
        self.table.cellDoubleClicked.connect(self.edit_selected)
        self.regulatory_box = RegulatoryInfoBox()
        self.banner = MessageBanner()
        self.add_button = QPushButton(fa_icon("fa5s.plus"), "Ajouter un nouvel élément")
        self.add_button.clicked.connect(self.add_element)
        self.edit_button = QPushButton(fa_icon("fa5s.edit"), "Modifier l'élément sélectionné")
        self.edit_button.setEnabled(False)
        self.edit_button.clicked.connect(self.edit_current_selection)
        self.delete_button = QPushButton(fa_icon("fa5s.trash"), "Supprimer l'élément sélectionné")
        self.delete_button.setEnabled(False)
        self.delete_button.clicked.connect(self.delete_selected)
        self.table.itemSelectionChanged.connect(self._update_edit_button_state)
        buttons_row = QHBoxLayout()
        buttons_row.addWidget(self.add_button)
        buttons_row.addWidget(self.edit_button)
        buttons_row.addWidget(self.delete_button)
        buttons_row.addStretch()
        self.content_layout.addWidget(self.regulatory_box)
        self.content_layout.addWidget(self.table)
        self.content_layout.addWidget(self.banner)
        self.content_layout.addLayout(buttons_row)
        self.content_layout.addStretch()
        self.refresh()

    def _update_edit_button_state(self) -> None:
        has_selection = self.table.currentRow() >= 0
        self.edit_button.setEnabled(has_selection)
        self.delete_button.setEnabled(has_selection)

    # Recharge la liste des parois et leur conformité.
    def refresh(self) -> None:
        self.banner.clear()
        ouvrage = ensure_ouvrage(self.projet)
        elements = collection_ouvrage(ouvrage, self.type_element)
        self.table.setRowCount(len(elements))
        for row, element in enumerate(elements):
            try:
                resultat = verifier_element(element, self.type_element, ouvrage)
                value = valeur_projet(element, self.type_element)
                conform = resultat.conforme
            except Exception:
                value = 0
                conform = False
            self.table.setItem(row, 0, QTableWidgetItem(element.reference))
            self.table.setItem(row, 1, QTableWidgetItem(f"{value:.3f} {libelle_valeur(self.type_element)}"))
            self.table.setItem(row, 2, status_item(conform))
        self.regulatory_box.refresh(ouvrage, self.type_element)
        self._update_edit_button_state()

    # Ajoute une paroi après validation de sa composition.
    def add_element(self) -> None:
        ouvrage = ensure_ouvrage(self.projet)
        if not ouvrage.zoneClimatique or not ouvrage.usageBatiment:
            self.banner.show_message("Validez les données générales avant d'ajouter un élément.")
            return
        self.banner.clear()
        dialog = ElementDialog(self.type_element, self)
        if dialog.exec() == QDialog.Accepted and dialog.element is not None:
            ajouter_element(ouvrage, self.type_element, dialog.element)
            self.refresh()
            self.data_changed.emit()

    def edit_current_selection(self) -> None:
        self.edit_selected(self.table.currentRow(), 0)

    def edit_selected(self, row: int, _column: int) -> None:
        ouvrage = ensure_ouvrage(self.projet)
        elements = collection_ouvrage(ouvrage, self.type_element)
        if row < 0 or row >= len(elements):
            self.banner.show_message("Sélectionnez d'abord un élément dans la liste.")
            return
        self.banner.clear()
        element = elements[row]
        dialog = ElementDialog(self.type_element, self, element=element)
        if dialog.exec() == QDialog.Accepted and dialog.element is not None:
            verifier_element(dialog.element, self.type_element, ouvrage)
            self.refresh()
            self.data_changed.emit()

    # Supprime la paroi sélectionnée du projet.
    def delete_selected(self) -> None:
        ouvrage = ensure_ouvrage(self.projet)
        elements = collection_ouvrage(ouvrage, self.type_element)
        row = self.table.currentRow()
        if row < 0 or row >= len(elements):
            self.banner.show_message("Sélectionnez d'abord un élément dans la liste.")
            return
        element = elements[row]
        reponse = question_confirmation(
            self,
            "Confirmer la suppression",
            f"Voulez-vous vraiment supprimer « {element.reference} » ? Cette action est irréversible.",
        )
        if reponse != QMessageBox.Yes:
            return
        self.banner.clear()
        supprimer_element(ouvrage, self.type_element, element)
        self.refresh()
        self.data_changed.emit()

