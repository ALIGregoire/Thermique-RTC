
from PySide6.QtCore import Signal
from PySide6.QtWidgets import (
    QComboBox,
    QDialog,
    QDialogButtonBox,
    QDoubleSpinBox,
    QFormLayout,
    QGroupBox,
    QHBoxLayout,
    QHeaderView,
    QLabel,
    QLineEdit,
    QMessageBox,
    QPushButton,
    QTableWidget,
    QTableWidgetItem,
    QVBoxLayout,
    QWidget,
)

from database.db import ProjetThermique
from models.baieVitree import BaieVitree
from service.bibliotheque import charger_cadres, charger_vitrages
from service.projet_service import ajouter_element, verifier_element
from ui.helpers import ajouter_boutons_dialogue, construire_dialogue_defilant, ensure_ouvrage, fa_icon, question_confirmation, readonly_line, status_item, taille_dialogue_adaptee
from ui.widgets import CompassWidget, MessageBanner, RegulatoryInfoBox, SectionPage

class ProtectionDialog(QDialog):
    """Petite boite de dialogue pour saisir une protection solaire (type + profondeur)."""

    def __init__(self, parent: QWidget | None = None, donnees: dict | None = None) -> None:
        super().__init__(parent)
        self.setWindowTitle("Protection solaire")
        self.resize(taille_dialogue_adaptee(420, 280))
        self.data: dict | None = None
        layout = construire_dialogue_defilant(self)

        note = QLabel(
            "Pour un débord horizontal, renseignez A, d et r afin de calculer FP = (A + r) / (H + d). "
            "Les retours latéraux seuls ne disposent pas d'un coefficient Fma dans le tableau 10."
        )
        note.setWordWrap(True)
        note.setObjectName("dialogSubtitle")
        layout.addWidget(note)

        form = QFormLayout()
        self.type_protection = QComboBox()
        self.type_protection.addItems(["Débord horizontal", "Store", "Côtés latéraux", "Débord et côtés"])
        self.profondeur = QDoubleSpinBox()
        self.profondeur.setRange(0, 10)
        self.profondeur.setDecimals(2)
        self.profondeur.setSingleStep(0.05)
        self.profondeur.setSuffix(" m")
        self.profondeur.setValue(0.3)
        self.distance = QDoubleSpinBox()
        self.distance.setRange(0, 10)
        self.distance.setDecimals(2)
        self.distance.setSingleStep(0.05)
        self.distance.setSuffix(" m")
        self.retrait = QDoubleSpinBox()
        self.retrait.setRange(0, 10)
        self.retrait.setDecimals(2)
        self.retrait.setSingleStep(0.05)
        self.retrait.setSuffix(" m")
        form.addRow("Type de protection *", self.type_protection)
        form.addRow("Avancée de l'auvent A", self.profondeur)
        form.addRow("Distance fenêtre-auvent d", self.distance)
        form.addRow("Retrait du vitrage r", self.retrait)
        layout.addLayout(form)
        layout.addStretch()

        if donnees:
            index = self.type_protection.findText(donnees.get("type", ""))
            if index >= 0:
                self.type_protection.setCurrentIndex(index)
            self.profondeur.setValue(donnees.get("profondeur", 0.3))
            self.distance.setValue(donnees.get("distance", 0.0))
            self.retrait.setValue(donnees.get("retrait", 0.0))

        buttons = QDialogButtonBox(QDialogButtonBox.Ok | QDialogButtonBox.Cancel)
        buttons.button(QDialogButtonBox.Ok).setText("Valider")
        buttons.button(QDialogButtonBox.Cancel).setText("Annuler")
        buttons.accepted.connect(self.accept)
        buttons.rejected.connect(self.reject)
        ajouter_boutons_dialogue(self, buttons)

    def accept(self) -> None:
        self.data = {
            "type": self.type_protection.currentText(),
            "profondeur": self.profondeur.value(),
            "distance": self.distance.value(),
            "retrait": self.retrait.value(),
        }
        super().accept()


class BaieDialog(QDialog):
    """Boite de dialogue de creation/edition d'une baie vitree : identification,
    dimensions, vitrage, cadre, protection solaire et apercu des grandeurs calculees."""

    def __init__(self, parent: QWidget | None = None, baie: BaieVitree | None = None) -> None:
        super().__init__(parent)
        self.baie_existante = baie
        self.setWindowTitle("Modifier la baie vitrée" if baie is not None else "Créer une baie vitrée")
        self.resize(taille_dialogue_adaptee(880, 620))
        self.setMinimumSize(560, 460)
        self.baie: BaieVitree | None = None
        self.protection_data: dict | None = dict(baie.protection) if (baie and baie.protection) else None
        self.vitrages = charger_vitrages()
        self.cadres = charger_cadres()

        layout = construire_dialogue_defilant(self)


        columns = QHBoxLayout()
        columns.setSpacing(14)
        left_col = QVBoxLayout()
        left_col.setSpacing(10)
        right_col = QVBoxLayout()
        right_col.setSpacing(10)
        columns.addLayout(left_col, 1)
        columns.addLayout(right_col, 1)
        layout.addLayout(columns, 1)

        identif_box = QGroupBox("Identification")
        identif_form = QFormLayout(identif_box)
        identif_form.setRowWrapPolicy(QFormLayout.WrapLongRows)
        self.reference = QLineEdit(baie.reference if baie is not None else "")
        identif_form.addRow("Référence *", self.reference)
        self.orientation_combo = QComboBox()
        self.orientation_combo.addItems(CompassWidget.DIRECTIONS)
        identif_form.addRow("Orientation *", self.orientation_combo)
        left_col.addWidget(identif_box)
        if baie is not None and baie.orientation:
            index_o = self.orientation_combo.findText(baie.orientation)
            if index_o >= 0:
                self.orientation_combo.setCurrentIndex(index_o)

        dim_box = QGroupBox("Dimensions")
        dim_form = QFormLayout(dim_box)
        self.largeur = QDoubleSpinBox()
        self.largeur.setRange(0.1, 20)
        self.largeur.setDecimals(2)
        self.largeur.setSingleStep(0.05)
        self.largeur.setSuffix(" m")
        self.hauteur = QDoubleSpinBox()
        self.hauteur.setRange(0.1, 20)
        self.hauteur.setDecimals(2)
        self.hauteur.setSingleStep(0.05)
        self.hauteur.setSuffix(" m")
        self.largeur_cadre = QDoubleSpinBox()
        self.largeur_cadre.setRange(0.01, 1)
        self.largeur_cadre.setDecimals(2)
        self.largeur_cadre.setSingleStep(0.01)
        self.largeur_cadre.setSuffix(" m")
        dim_form.addRow("Largeur de la baie *", self.largeur)
        dim_form.addRow("Hauteur de la baie *", self.hauteur)
        dim_form.addRow("Largeur du cadre *", self.largeur_cadre)
        left_col.addWidget(dim_box)

        vitrage_box = QGroupBox("Vitrage")
        vitrage_form = QFormLayout(vitrage_box)
        vitrage_form.setRowWrapPolicy(QFormLayout.WrapLongRows)
        self.vitrage_combo = QComboBox()
        self.vitrage_combo.addItems([v["nom"] for v in self.vitrages])
        self.vitrage_ug = readonly_line()
        self.vitrage_g = readonly_line()
        vitrage_form.addRow("Type de vitrage *", self.vitrage_combo)
        vitrage_form.addRow("Coefficient thermique du vitrage (Ug)", self.vitrage_ug)
        vitrage_form.addRow("Facteur solaire du vitrage seul (g)", self.vitrage_g)
        left_col.addWidget(vitrage_box)

        cadre_box = QGroupBox("Cadre / châssis")
        cadre_form = QFormLayout(cadre_box)
        cadre_form.setRowWrapPolicy(QFormLayout.WrapLongRows)
        self.cadre_combo = QComboBox()
        self.cadre_combo.addItems([c["nom"] for c in self.cadres])
        self.cadre_uf = readonly_line()
        cadre_form.addRow("Type de cadre/châssis *", self.cadre_combo)
        cadre_form.addRow("Coefficient thermique du cadre (Uf)", self.cadre_uf)
        left_col.addWidget(cadre_box)
        left_col.addStretch()

        uw_box = QGroupBox("Coefficient thermique de la baie vitrée (Uw)")
        uw_form = QFormLayout(uw_box)
        uw_form.setRowWrapPolicy(QFormLayout.WrapLongRows)
        self.uw_label = readonly_line()
        self.uw_label.setObjectName("metricLabel")
        uw_form.addRow("Uw calculé (Ug, Uf, dimensions, ψ) *", self.uw_label)
        right_col.addWidget(uw_box)

        protection_box = QGroupBox("Protection solaire")
        protection_layout = QVBoxLayout(protection_box)
        protection_row = QHBoxLayout()
        self.protection_button = QPushButton(fa_icon("fa5s.sun"), "Avec protection")
        self.protection_button.setCheckable(True)
        protection_row.addWidget(self.protection_button)
        protection_row.addStretch()
        protection_layout.addLayout(protection_row)
        self.protection_summary = QLabel("Aucune protection solaire")
        self.protection_summary.setWordWrap(True)
        self.protection_summary.setObjectName("dialogSubtitle")
        protection_layout.addWidget(self.protection_summary)
        right_col.addWidget(protection_box)

        apercu_box = QGroupBox("Aperçu calculé")
        apercu_form = QFormLayout(apercu_box)
        apercu_form.setRowWrapPolicy(QFormLayout.WrapLongRows)
        self.surface_totale_label = readonly_line()
        self.surface_vitree_label = readonly_line()
        self.surface_cadre_label = readonly_line()
        self.perimetre_label = readonly_line()
        self.facteur_solaire_label = readonly_line()
        self.fma_label = readonly_line()
        apercu_form.addRow("Surface totale", self.surface_totale_label)
        apercu_form.addRow("Surface vitrée (Ag)", self.surface_vitree_label)
        apercu_form.addRow("Surface de cadre (Af)", self.surface_cadre_label)
        apercu_form.addRow("Périmètre vitré (lg)", self.perimetre_label)
        apercu_form.addRow("Facteur solaire g (vitrage)", self.facteur_solaire_label)
        apercu_form.addRow("Coefficient de masque architectural Fma", self.fma_label)
        right_col.addWidget(apercu_box)
        right_col.addStretch()

        self.error = QLabel("")
        self.error.setObjectName("errorText")
        layout.addWidget(self.error)

        buttons = QDialogButtonBox(QDialogButtonBox.Ok | QDialogButtonBox.Cancel)
        self.ok_button = buttons.button(QDialogButtonBox.Ok)
        self.ok_button.setText("Enregistrer" if baie is not None else "Accepter")
        buttons.button(QDialogButtonBox.Cancel).setText("Annuler")
        buttons.accepted.connect(self.accept)
        buttons.rejected.connect(self.reject)
        ajouter_boutons_dialogue(self, buttons)


        if baie is not None:
            self.largeur.setValue(baie.largeur or 1.2)
            self.hauteur.setValue(baie.hauteur or 1.2)
            self.largeur_cadre.setValue(baie.largeurCadre or 0.05)
            index_v = self.vitrage_combo.findText(baie.typeVitrage)
            if index_v >= 0:
                self.vitrage_combo.setCurrentIndex(index_v)
            index_c = self.cadre_combo.findText(baie.typeCadre)
            if index_c >= 0:
                self.cadre_combo.setCurrentIndex(index_c)
        else:
            self.largeur.setValue(1.2)
            self.hauteur.setValue(1.2)
            self.largeur_cadre.setValue(0.05)

        self._maj_protection_summary()
        self.protection_button.setChecked(self.protection_data is not None)
        self.protection_button.toggled.connect(self._edit_protection)

        self.reference.textChanged.connect(self._rafraichir)
        self.orientation_combo.currentIndexChanged.connect(self._rafraichir)
        self.largeur.valueChanged.connect(self._rafraichir)
        self.hauteur.valueChanged.connect(self._rafraichir)
        self.largeur_cadre.valueChanged.connect(self._rafraichir)
        self.vitrage_combo.currentIndexChanged.connect(self._rafraichir)
        self.cadre_combo.currentIndexChanged.connect(self._rafraichir)
        self._rafraichir()

    def _edit_protection(self, checked: bool) -> None:
        if not checked:
            self.protection_data = None
            self._maj_protection_summary()
            self._rafraichir()
            return
        dialog = ProtectionDialog(self, self.protection_data)
        if dialog.exec() == QDialog.Accepted and dialog.data is not None:
            self.protection_data = dialog.data
        else:
            self.protection_button.setChecked(False)
            return
        self._maj_protection_summary()
        self._rafraichir()

    def _maj_protection_summary(self) -> None:
        if self.protection_data:
            self.protection_summary.setText(
                f"{self.protection_data['type']} — saillie {self.protection_data['profondeur']:.2f} m"
            )
        else:
            self.protection_summary.setText("Aucune protection solaire")

    def _vitrage_selectionne(self) -> dict:
        return self.vitrages[self.vitrage_combo.currentIndex()]

    def _cadre_selectionne(self) -> dict:
        return self.cadres[self.cadre_combo.currentIndex()]

    # Calcule les valeurs d'une baie temporaire pour actualiser l'aperçu.
    def _construire_apercu(self) -> BaieVitree:
        vitrage = self._vitrage_selectionne()
        cadre = self._cadre_selectionne()
        apercu = BaieVitree(
            id=None,
            reference=self.reference.text().strip() or "aperçu",
            orientation=self.orientation_combo.currentText(),
            largeur=self.largeur.value(),
            hauteur=self.hauteur.value(),
            largeurCadre=self.largeur_cadre.value(),
            typeVitrage=vitrage["nom"],
            coefficientVitrage=vitrage["ug"],
            facteurSolaireVitrage=vitrage["g"],
            psiVitrage=vitrage["psi"],
            typeCadre=cadre["nom"],
            coefficientCadre=cadre["uf"],
            protection=self.protection_data,
        )
        apercu.coefficient = apercu.uwCalcule or 0.0
        return apercu

    # Actualise les valeurs thermiques et l''tat du formulaire.
    def _rafraichir(self) -> None:
        vitrage = self._vitrage_selectionne()
        cadre = self._cadre_selectionne()
        self.vitrage_ug.setText(f"{vitrage['ug']:.2f} W/(m²·K)")
        self.vitrage_g.setText(f"{vitrage['g']:.2f}")
        self.cadre_uf.setText(f"{cadre['uf']:.2f} W/(m²·K)")

        apercu = self._construire_apercu()
        self.surface_totale_label.setText(f"{apercu.surface:.2f} m²")
        self.surface_vitree_label.setText(f"{apercu.surfaceVitrage:.2f} m²")
        self.surface_cadre_label.setText(f"{apercu.surfaceCadre:.2f} m²")
        self.perimetre_label.setText(f"{apercu.perimetreVitrage:.2f} m  (ψ={vitrage['psi']:.2f})")
        self.facteur_solaire_label.setText(f"{apercu.facteurSolaire:.3f}")
        self.fma_label.setText(f"{apercu.facteurMasqueArchitectural:.3f}")
        uw = apercu.uwCalcule
        self.uw_label.setText(
            f"{uw:.2f} W/(m²·K)" if uw is not None else "Valeur Uw fabricant requise"
        )

        has_reference = bool(self.reference.text().strip())
        self.error.setText("" if has_reference else "La référence est obligatoire.")
        self.ok_button.setEnabled(has_reference)

    # Valide le formulaire puis crée ou met à jour la baie.
    def accept(self) -> None:
        if not self.reference.text().strip():
            self._rafraichir()
            return
        vitrage = self._vitrage_selectionne()
        cadre = self._cadre_selectionne()
        if self.baie_existante is not None:
            baie = self.baie_existante
            baie.reference = self.reference.text().strip()
        else:
            baie = BaieVitree(id=None, reference=self.reference.text().strip(), orientation="Nord")
        baie.orientation = self.orientation_combo.currentText()
        baie.largeur = self.largeur.value()
        baie.hauteur = self.hauteur.value()
        baie.largeurCadre = self.largeur_cadre.value()
        baie.typeVitrage = vitrage["nom"]
        baie.coefficientVitrage = vitrage["ug"]
        baie.facteurSolaireVitrage = vitrage["g"]
        baie.psiVitrage = vitrage["psi"]
        baie.typeCadre = cadre["nom"]
        baie.coefficientCadre = cadre["uf"]
        # Uw est calculé à partir de Ug, Uf, ψ et des surfaces.
        baie.coefficient = baie.uwCalcule or 0.0
        baie.protection = self.protection_data
        self.baie = baie
        super().accept()


class BaiePage(SectionPage):
    """Page listant les baies vitrees, avec detail de la baie selectionnee et
    ajout/edition/suppression."""

    data_changed = Signal()

    ENTETES = ["Référence", "Orientation", "Type de vitrage", "Type de cadre", "Uw", "Facteur solaire (g)", "Conforme"]

    def __init__(self, projet: ProjetThermique) -> None:
        super().__init__("Baies vitrées")
        self.projet = projet

        self.regulatory_box = RegulatoryInfoBox()
        self.content_layout.addWidget(self.regulatory_box)

        self.table = QTableWidget(0, len(self.ENTETES))
        self.table.setHorizontalHeaderLabels(self.ENTETES)
        self.table.horizontalHeader().setSectionResizeMode(QHeaderView.Stretch)
        self.table.setEditTriggers(QTableWidget.NoEditTriggers)
        self.table.setSelectionBehavior(QTableWidget.SelectRows)
        self.table.cellDoubleClicked.connect(self.edit_selected)
        self.table.itemSelectionChanged.connect(self._on_selection_changed)
        self.content_layout.addWidget(self.table)

        self.banner = MessageBanner()
        self.add_button = QPushButton(fa_icon("fa5s.plus"), "Ajouter une baie vitrée")
        self.add_button.clicked.connect(self.add_baie)
        self.edit_button = QPushButton(fa_icon("fa5s.edit"), "Modifier la baie sélectionnée")
        self.edit_button.setEnabled(False)
        self.edit_button.clicked.connect(self.edit_current_selection)
        self.delete_button = QPushButton(fa_icon("fa5s.trash"), "Supprimer la baie sélectionnée")
        self.delete_button.setEnabled(False)
        self.delete_button.clicked.connect(self.delete_selected)
        buttons_row = QHBoxLayout()
        buttons_row.addWidget(self.add_button)
        buttons_row.addWidget(self.edit_button)
        buttons_row.addWidget(self.delete_button)
        buttons_row.addStretch()
        self.content_layout.addLayout(buttons_row)
        self.content_layout.addWidget(self.banner)


        self.detail_box = QGroupBox("Détails de la baie sélectionnée")
        detail_form = QFormLayout(self.detail_box)
        self.detail_labels: dict[str, QLineEdit] = {}
        for cle, libelle in (
            ("orientation", "Orientation"),
            ("largeur", "Largeur de la baie"),
            ("hauteur", "Hauteur de la baie"),
            ("largeur_cadre", "Largeur du cadre"),
            ("type_vitrage", "Type de vitrage"),
            ("ug", "Coefficient thermique du vitrage (Ug)"),
            ("type_cadre", "Type de cadre/châssis"),
            ("uf", "Coefficient thermique du cadre (Uf)"),
            ("uw", "Coefficient thermique de la baie (Uw), calculé"),
            ("protection", "Protection solaire"),
            ("facteur_solaire", "Facteur solaire (g)"),
        ):
            champ = readonly_line()
            detail_form.addRow(libelle, champ)
            self.detail_labels[cle] = champ
        self.content_layout.addWidget(self.detail_box)
        self.content_layout.addStretch()

        self._effacer_detail()
        self.refresh()

    def _on_selection_changed(self) -> None:
        has_selection = self.table.currentRow() >= 0
        self.edit_button.setEnabled(has_selection)
        self.delete_button.setEnabled(has_selection)
        self._afficher_detail(self.table.currentRow())

    def _effacer_detail(self) -> None:
        for champ in self.detail_labels.values():
            champ.setText("-")

    def _afficher_detail(self, row: int) -> None:
        ouvrage = ensure_ouvrage(self.projet)
        if row < 0 or row >= len(ouvrage.baie):
            self._effacer_detail()
            return
        baie = ouvrage.baie[row]
        self.detail_labels["orientation"].setText(baie.orientation)
        self.detail_labels["largeur"].setText(f"{baie.largeur:.2f} m")
        self.detail_labels["hauteur"].setText(f"{baie.hauteur:.2f} m")
        self.detail_labels["largeur_cadre"].setText(f"{baie.largeurCadre:.2f} m")
        self.detail_labels["type_vitrage"].setText(baie.typeVitrage)
        self.detail_labels["ug"].setText(f"{baie.coefficientVitrage:.2f} W/(m²·K)")
        self.detail_labels["type_cadre"].setText(baie.typeCadre)
        self.detail_labels["uf"].setText(f"{baie.coefficientCadre:.2f} W/(m²·K)")
        self.detail_labels["uw"].setText(f"{baie.coefficient:.2f} W/(m²·K)")
        if baie.protection:
            self.detail_labels["protection"].setText(
                f"{baie.protection['type']} — saillie {baie.protection.get('profondeur', 0):.2f} m"
            )
        else:
            self.detail_labels["protection"].setText("Aucune")
        self.detail_labels["facteur_solaire"].setText(f"{baie.facteurSolaire:.3f}")

    # Recharge les baies et leur statut de conformité dans le tableau.
    def refresh(self) -> None:
        self.banner.clear()
        ouvrage = ensure_ouvrage(self.projet)
        self.table.setRowCount(len(ouvrage.baie))
        for row, baie in enumerate(ouvrage.baie):
            try:
                resultat = verifier_element(baie, "baie", ouvrage)
                conform = resultat.conforme
            except Exception:
                conform = False
            values = [
                baie.reference,
                baie.orientation,
                baie.typeVitrage,
                baie.typeCadre,
                f"{baie.coefficient:.2f}",
                f"{baie.facteurSolaire:.3f}",
            ]
            for column, value in enumerate(values):
                self.table.setItem(row, column, QTableWidgetItem(value))
            self.table.setItem(row, len(values), status_item(conform))
        self.regulatory_box.refresh(ouvrage, "baie")
        self._on_selection_changed()

    # Ajoute une baie après validation du formulaire.
    def add_baie(self) -> None:
        ouvrage = ensure_ouvrage(self.projet)
        if not ouvrage.zoneClimatique or not ouvrage.usageBatiment:
            self.banner.show_message("Validez les données générales avant d'ajouter une baie vitrée.")
            return
        self.banner.clear()
        dialog = BaieDialog(self)
        if dialog.exec() == QDialog.Accepted and dialog.baie is not None:
            ajouter_element(ouvrage, "baie", dialog.baie)
            self.refresh()
            self.data_changed.emit()

    def edit_current_selection(self) -> None:
        self.edit_selected(self.table.currentRow(), 0)

    def edit_selected(self, row: int, _column: int) -> None:
        ouvrage = ensure_ouvrage(self.projet)
        if row < 0 or row >= len(ouvrage.baie):
            self.banner.show_message("Sélectionnez d'abord une baie dans la liste.")
            return
        self.banner.clear()
        baie = ouvrage.baie[row]
        dialog = BaieDialog(self, baie=baie)
        if dialog.exec() == QDialog.Accepted and dialog.baie is not None:
            verifier_element(dialog.baie, "baie", ouvrage)
            self.refresh()
            self.data_changed.emit()

    # Supprime la baie sélectionnée après confirmation.
    def delete_selected(self) -> None:
        ouvrage = ensure_ouvrage(self.projet)
        row = self.table.currentRow()
        if row < 0 or row >= len(ouvrage.baie):
            self.banner.show_message("Sélectionnez d'abord une baie dans la liste.")
            return
        baie = ouvrage.baie[row]
        reponse = question_confirmation(
            self,
            "Confirmer la suppression",
            f"Voulez-vous vraiment supprimer la baie « {baie.reference} » ? Cette action est irréversible.",
        )
        if reponse != QMessageBox.Yes:
            return
        self.banner.clear()
        ouvrage.baie.remove(baie)
        self.refresh()
        self.data_changed.emit()

