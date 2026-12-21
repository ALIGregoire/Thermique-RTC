
from datetime import datetime
from pathlib import Path

from PySide6.QtCore import Qt, Signal
from PySide6.QtGui import QPixmap
from PySide6.QtWidgets import (
    QDialog,
    QDialogButtonBox,
    QFileDialog,
    QFormLayout,
    QFrame,
    QHBoxLayout,
    QHeaderView,
    QLabel,
    QLineEdit,
    QPushButton,
    QScrollArea,
    QTableWidget,
    QTableWidgetItem,
    QVBoxLayout,
    QWidget,
)

from ui.helpers import fa_icon, readonly_line
from ui.paths import LOGO_PATH, PROJECTS_DIR
from ui.widgets import ConfirmBanner

class HomeScreen(QWidget):
    """Page d'accueil """

    continue_requested = Signal()

    def __init__(self) -> None:
        super().__init__()
        layout = QVBoxLayout(self)
        layout.setContentsMargins(24, 24, 24, 24)

        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.setFrameShape(QFrame.NoFrame)

        hero = QFrame()
        hero.setObjectName("hero")
        hero_layout = QVBoxLayout(hero)
        hero_layout.setAlignment(Qt.AlignCenter)

        logo_plate = QFrame()
        logo_plate.setObjectName("logoPlate")
        logo_plate_layout = QVBoxLayout(logo_plate)
        logo_plate_layout.setContentsMargins(32, 22, 32, 22)
        title = QLabel()
        title.setAlignment(Qt.AlignCenter)
        logo_pixmap = QPixmap(str(LOGO_PATH))
        if not logo_pixmap.isNull():
            title.setPixmap(logo_pixmap.scaledToWidth(360, Qt.SmoothTransformation))
        else:
            title.setText("ThermoRTC")
            title.setObjectName("heroTitle")
        logo_plate_layout.addWidget(title)

        hero_layout.addStretch()
        hero_layout.addWidget(logo_plate, alignment=Qt.AlignCenter)
        hero_layout.addStretch()

        scroll.setWidget(hero)
        layout.addWidget(scroll, 1)

        button_row = QHBoxLayout()
        button_row.addStretch()
        continue_button = QPushButton(fa_icon("fa5s.arrow-right", "#0f766e"), "Continuer")
        continue_button.setObjectName("primaryButton")
        continue_button.clicked.connect(self.continue_requested.emit)
        button_row.addWidget(continue_button)
        button_row.addStretch()
        layout.addLayout(button_row)


class NewProjectDialog(QDialog):
    """Boîte de dialogue de création d'un nouveau projet"""

    def __init__(self, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self.setWindowTitle("Nouveau projet")
        self.resize(520, 240)
        self.result_path: Path | None = None
        self._remplacement_confirme = False

        PROJECTS_DIR.mkdir(exist_ok=True)

        layout = QVBoxLayout(self)
        form = QFormLayout()
        self.nom = QLineEdit("nouveau")
        self.emplacement = readonly_line(str(PROJECTS_DIR))
        browse = QPushButton(fa_icon("fa5s.folder-open"), "Parcourir…")
        browse.clicked.connect(self.choisir_emplacement)
        emplacement_row = QHBoxLayout()
        emplacement_row.addWidget(self.emplacement)
        emplacement_row.addWidget(browse)
        form.addRow("Nom du projet", self.nom)
        form.addRow("Emplacement", emplacement_row)
        layout.addLayout(form)

        self.banner = ConfirmBanner(confirm_label="Remplacer", cancel_label="Annuler")
        self.banner.confirmed.connect(self._remplacer_et_valider)
        self.banner.cancelled.connect(lambda: None)
        layout.addWidget(self.banner)

        self.nom.textChanged.connect(self._reset_confirmation)

        buttons = QDialogButtonBox(QDialogButtonBox.Ok | QDialogButtonBox.Cancel)
        buttons.button(QDialogButtonBox.Ok).setText("Créer")
        buttons.button(QDialogButtonBox.Cancel).setText("Annuler")
        buttons.accepted.connect(self.accept)
        buttons.rejected.connect(self.reject)
        layout.addWidget(buttons)

    def _reset_confirmation(self) -> None:
        self._remplacement_confirme = False
        self.banner.clear()

    def choisir_emplacement(self) -> None:
        dossier = QFileDialog.getExistingDirectory(self, "Choisir un emplacement", self.emplacement.text())
        if dossier:
            self.emplacement.setText(dossier)
            self._reset_confirmation()

    # Valide le nom et l'emplacement du nouveau fichier projet.
    def accept(self) -> None:
        nom = self.nom.text().strip() or "nouveau"
        caracteres_interdits = '<>:"/\\\\|?*'
        noms_reserves_windows = {"CON", "PRN", "AUX", "NUL"}
        noms_reserves_windows.update(f"COM{i}" for i in range(1, 10))
        noms_reserves_windows.update(f"LPT{i}" for i in range(1, 10))
        if (
            any(caractere in nom for caractere in caracteres_interdits)
            or any(ord(caractere) < 32 for caractere in nom)
            or nom in {".", ".."}
            or ".." in nom
            or nom.endswith((" ", "."))
            or nom.split(".")[0].upper() in noms_reserves_windows
        ):
            from PySide6.QtWidgets import QMessageBox
            QMessageBox.warning(
                self, "Nom de projet invalide",
                "Utilisez un nom simple, sans chemin, sans '..' ni caractère interdit."
            )
            return
        dossier = Path(self.emplacement.text() or str(PROJECTS_DIR)).expanduser().resolve()
        chemin = dossier / f"{nom}.trm"
        if chemin.exists() and not self._remplacement_confirme:
            self.banner.show_confirm(
                f"Un fichier nommé « {chemin.name} » existe déjà à cet emplacement. Voulez-vous le remplacer ?"
            )
            return
        self.result_path = chemin
        super().accept()

    def _remplacer_et_valider(self) -> None:
        self._remplacement_confirme = True
        self.accept()


class ProjectManagerScreen(QWidget):
    """Deuxième fenêtre : ouverture et gestion des projets existants."""

    project_chosen = Signal(object, bool)

    def __init__(self) -> None:
        super().__init__()
        layout = QVBoxLayout(self)
        layout.setContentsMargins(24, 20, 24, 16)
        layout.setSpacing(14)

        title = QLabel("Ouvrir")
        title.setObjectName("pageTitle")
        layout.addWidget(title)

        actions = QHBoxLayout()
        self.new_button = QPushButton(fa_icon("fa5s.plus"), "Nouveau")
        self.manage_button = QPushButton(fa_icon("fa5s.folder-open"), "Gestion des fichiers")
        self.new_button.clicked.connect(self.creer_nouveau)
        self.manage_button.clicked.connect(self.gerer_fichiers)
        actions.addWidget(self.new_button)
        actions.addWidget(self.manage_button)
        actions.addStretch()
        layout.addLayout(actions)

        self.table = QTableWidget(0, 3)
        self.table.setHorizontalHeaderLabels(["Nom du projet", "Chemin d'accès", "Dernière modification"])
        self.table.horizontalHeader().setSectionResizeMode(QHeaderView.Stretch)
        self.table.setEditTriggers(QTableWidget.NoEditTriggers)
        self.table.setSelectionBehavior(QTableWidget.SelectRows)
        self.table.cellDoubleClicked.connect(self.ouvrir_selection)
        layout.addWidget(self.table, 1)

        self.refresh_projects()

    # Actualise la liste des projets disponibles.
    def refresh_projects(self) -> None:
        PROJECTS_DIR.mkdir(exist_ok=True)
        fichiers = sorted(
            PROJECTS_DIR.glob("*.trm"),
            key=lambda chemin: chemin.stat().st_mtime,
            reverse=True,
        )
        self.table.setRowCount(len(fichiers))
        for row, chemin in enumerate(fichiers):
            date_modif = datetime.fromtimestamp(chemin.stat().st_mtime).strftime("%d/%m/%Y %H:%M")
            self.table.setItem(row, 0, QTableWidgetItem(chemin.stem))
            self.table.setItem(row, 1, QTableWidgetItem(str(chemin)))
            self.table.setItem(row, 2, QTableWidgetItem(date_modif))
            self.table.item(row, 0).setData(Qt.UserRole, str(chemin))

    # Ouvre le projet choisi dans la liste.
    def ouvrir_selection(self, row: int, _column: int) -> None:
        item = self.table.item(row, 0)
        if item is None:
            return
        chemin = Path(item.data(Qt.UserRole))
        self.project_chosen.emit(chemin, False)

    # Affiche le formulaire de création d'un projet.
    def creer_nouveau(self) -> None:
        dialog = NewProjectDialog(self)
        if dialog.exec() == QDialog.Accepted and dialog.result_path is not None:
            self.project_chosen.emit(dialog.result_path, True)

    # Permet de parcourir les fichiers projet existants.
    def gerer_fichiers(self) -> None:
        path, _ = QFileDialog.getOpenFileName(
            self, "Gestion des fichiers", str(PROJECTS_DIR), "Projet ThermoRTC (*.trm)"
        )
        if path:
            self.project_chosen.emit(Path(path), False)
