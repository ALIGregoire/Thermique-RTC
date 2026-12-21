"""Fenêtre principale de ThermoRTC : assemble les écrans (accueil, gestion de
projet) et les pages du parcours de saisie (données générales/projet,
éléments d'enveloppe, baies vitrées, fiche technique) au sein d'un classeur
à onglets (ruban). Point d'entrée de l'application via `run()`.

Le détail de chaque page/dialogue vit dans des modules dédiés du paquet `ui`
(constants, helpers, widgets, pages_general, materials, elements, baies,
report, project_screens) : ce fichier reste volontairement court et se
concentre sur l'assemblage et la navigation."""

import logging
import sys
from pathlib import Path

from PySide6.QtCore import Qt
from PySide6.QtGui import QAction, QColor, QIcon, QPalette
from PySide6.QtWidgets import (
    QApplication,
    QButtonGroup,
    QDialog,
    QFileDialog,
    QFrame,
    QHBoxLayout,
    QMainWindow,
    QMessageBox,
    QStackedWidget,
    QToolButton,
    QVBoxLayout,
    QWidget,
)

from database.db import ProjetThermique, creer_projet, enregistrer_projet, enregistrer_sous, ouvrir_projet
from models.ouvrage import Ouvrage
from service.projet_service import erreurs_fiche_technique, resultats_ouvrage_dict
from ui.baies import BaiePage
from ui.building3d import Building3DPage
from ui.performance import PerformancePage
from ui.constants import COLOR_NEUTRAL, PAGE_TITLES, REPORT_PAGE_INDEX
from ui.elements import ElementListPage
from ui.guide import GuideDialog, PolitiqueConfidentialiteDialog
from ui.helpers import ensure_ouvrage, fa_icon, load_stylesheet, question_confirmation
from ui.pages_general import GeneralDataPage, IntroductionPage, ProjectDataPage
from ui.paths import ICON_PATH, PROJECTS_DIR
from ui.project_screens import HomeScreen, NewProjectDialog, ProjectManagerScreen
from ui.report import ReportPage
from ui.widgets import MessageBanner, SectionPage

logger = logging.getLogger(__name__)

class MainWindow(QMainWindow):
    """Fenetre principale : gere les 3 ecrans (accueil, gestion projet, espace de travail)
    et la navigation entre les pages du parcours de saisie."""

    def __init__(self) -> None:
        super().__init__()
        self.setWindowTitle("ThermoRTC")
        if ICON_PATH.exists():
            self.setWindowIcon(QIcon(str(ICON_PATH)))
        self.setMinimumSize(1000, 650)
        self.resize(1200, 780)
        self.projet: ProjetThermique | None = None
        self.pages: list[SectionPage] = []
        self.ribbon_buttons: list[QToolButton] = []
        self.dirty = False
        self._build_screens()
        self._build_menu()
        self.setStyleSheet(load_stylesheet())

    def _build_screens(self) -> None:
        self.screens = QStackedWidget()
        self.setCentralWidget(self.screens)

        self.home_screen = HomeScreen()
        self.home_screen.continue_requested.connect(self.show_project_manager)
        self.screens.addWidget(self.home_screen)

        self.project_screen = ProjectManagerScreen()
        self.project_screen.project_chosen.connect(self.on_project_chosen)
        self.screens.addWidget(self.project_screen)

        self.workspace = self._build_workspace()
        self.screens.addWidget(self.workspace)

        self.screens.setCurrentWidget(self.home_screen)

    def show_project_manager(self) -> None:
        self.project_screen.refresh_projects()
        self.screens.setCurrentWidget(self.project_screen)

    def on_project_chosen(self, chemin: Path, is_new: bool) -> None:
        try:
            if is_new:
                self.projet = creer_projet(chemin, Ouvrage(), ecraser=True)
            else:
                self.projet = ouvrir_projet(chemin)
                if self.projet.ouvrage is None:
                    self.projet.ouvrage = Ouvrage()
            self.rebuild_for_project()
            self.screens.setCurrentWidget(self.workspace)
        except Exception as erreur:
            logger.exception("Impossible d'ouvrir ou de créer le projet %s", chemin)
            QMessageBox.critical(
                self, "Opération impossible",
                f"Le projet n'a pas pu être ouvert ou créé.\n\n{erreur}"
            )

    def _build_workspace(self) -> QWidget:
        central = QWidget()
        layout = QVBoxLayout(central)
        layout.setContentsMargins(0, 0, 0, 0)
        self.ribbon = QFrame()
        self.ribbon.setObjectName("ribbon")
        ribbon_layout = QHBoxLayout(self.ribbon)
        ribbon_layout.setContentsMargins(10, 8, 10, 8)
        self.button_group = QButtonGroup(self)
        self.button_group.idClicked.connect(self.go_to_page)
        icons = [
            "fa5s.info-circle",
            "fa5s.sliders-h",
            "fa5s.file-alt",
            "fa5s.home",
            "fa5s.building",
            "fa5s.layer-group",
            "fa5s.columns",
            "fa5s.window-maximize",
            "fa5s.cube",
            "fa5s.chart-line",
            "fa5s.file-pdf",
        ]
        for index, title in enumerate(PAGE_TITLES):
            button = QToolButton()
            button.setText(title)
            button.setIcon(fa_icon(icons[index]))
            button.setToolButtonStyle(Qt.ToolButtonTextUnderIcon)
            button.setCheckable(True)
            button.setAutoRaise(True)
            self.button_group.addButton(button, index)
            self.ribbon_buttons.append(button)
            ribbon_layout.addWidget(button)
        ribbon_layout.addStretch()

        self.stack = QStackedWidget()
        self.workspace_banner = MessageBanner()
        layout.addWidget(self.ribbon)
        layout.addWidget(self.workspace_banner)
        layout.addWidget(self.stack, 1)
        return central

    def _create_pages(self) -> None:
        self.pages = [
            IntroductionPage(),
            GeneralDataPage(self.projet),
            ProjectDataPage(self.projet),
            ElementListPage("Toitures", "toiture", self.projet),
            ElementListPage("Murs extérieurs", "mur", self.projet),
            ElementListPage("Planchers sur sol plein", "sol", self.projet),
            ElementListPage("Planchers sur pilotis", "pilotis", self.projet),
            BaiePage(self.projet),
            Building3DPage(),
            PerformancePage(self.projet),
            ReportPage(self.projet),
        ]
        self.pages[0].start_requested.connect(lambda: self.go_to_page(1))
        for page in self.pages:
            page.previous_requested.connect(self.previous_page)
            page.next_requested.connect(self.next_page)
            if hasattr(page, "data_changed"):
                page.data_changed.connect(self.mark_changed)
            self.stack.addWidget(page)

    def _build_menu(self) -> None:
        menu = self.menuBar().addMenu("Projet")
        new_action = QAction(fa_icon("fa5s.file", COLOR_NEUTRAL), "Nouveau", self)
        open_action = QAction(fa_icon("fa5s.folder-open", COLOR_NEUTRAL), "Ouvrir", self)
        save_action = QAction(fa_icon("fa5s.save", COLOR_NEUTRAL), "Enregistrer", self)
        save_as_action = QAction(fa_icon("fa5s.save", COLOR_NEUTRAL), "Enregistrer sous", self)
        new_action.triggered.connect(self.new_project)
        open_action.triggered.connect(self.open_project)
        save_action.triggered.connect(self.save_project)
        save_as_action.triggered.connect(self.save_project_as)
        menu.addActions([new_action, open_action, save_action, save_as_action])

        aide_menu = self.menuBar().addMenu("Aide")
        guide_action = QAction(fa_icon("fa5s.book-open", COLOR_NEUTRAL), "Guide d'utilisation", self)
        guide_action.triggered.connect(self.afficher_guide)
        confidentialite_action = QAction(
            fa_icon("fa5s.user-shield", COLOR_NEUTRAL), "Politique de confidentialité", self
        )
        confidentialite_action.triggered.connect(self.afficher_confidentialite)
        a_propos_action = QAction(fa_icon("fa5s.question-circle", COLOR_NEUTRAL), "À propos", self)
        a_propos_action.triggered.connect(self.afficher_aide)
        aide_menu.addAction(guide_action)
        aide_menu.addAction(confidentialite_action)
        aide_menu.addSeparator()
        aide_menu.addAction(a_propos_action)

    def afficher_guide(self) -> None:
        GuideDialog(self).exec()

    def afficher_confidentialite(self) -> None:
        PolitiqueConfidentialiteDialog(self).exec()

    def afficher_aide(self) -> None:
        QMessageBox.information(
            self,
            "Aide - ThermoRTC",
            "ThermoRTC vous accompagne dans la vérification de la conformité thermique "
            "de vos ouvrages au Togo.\n\n"
            "Utilisez le menu Projet pour créer, ouvrir ou enregistrer un projet, "
            "puis renseignez successivement les données générales, les données du projet "
            "et les différents éléments d'enveloppe avant de consulter la fiche technique.",
        )

    # Contrôle les prérequis avant d'ouvrir une section du parcours.
    def go_to_page(self, index: int) -> None:
        if index == REPORT_PAGE_INDEX and index != self.stack.currentIndex():
            manquants = erreurs_fiche_technique(ensure_ouvrage(self.projet))
            if manquants:
                self.workspace_banner.show_message(
                    "Il n'est pas possible d'obtenir la fiche technique. Vous devez corriger ou "
                    "compléter : " + " ; ".join(manquants)
                )
                for button_index, button in enumerate(self.ribbon_buttons):
                    button.setChecked(button_index == self.stack.currentIndex())
                return
        self.workspace_banner.clear()
        self.refresh_pages()
        self.stack.setCurrentIndex(index)
        for button_index, button in enumerate(self.ribbon_buttons):
            button.setChecked(button_index == index)
        self.pages[index].set_nav(index > 0, index < len(self.pages) - 1)

    def previous_page(self) -> None:
        self.go_to_page(max(0, self.stack.currentIndex() - 1))

    def next_page(self) -> None:
        current = self.stack.currentWidget()
        if isinstance(current, (GeneralDataPage, ProjectDataPage)) and not current.validate():
            return
        self.go_to_page(min(len(self.pages) - 1, self.stack.currentIndex() + 1))

    def refresh_pages(self) -> None:
        for page in self.pages:
            if hasattr(page, "load"):
                page.load()
            if hasattr(page, "refresh"):
                page.refresh()

    def mark_changed(self) -> None:
        if self.projet is None:
            return
        try:
            self.projet.resultats_conformite = resultats_ouvrage_dict(ensure_ouvrage(self.projet))
        except Exception:
            logger.exception("Impossible de recalculer les résultats du projet")
        self.dirty = True

    # Propose d'enregistrer le projet avant de quitter ou de le remplacer.
    def confirmer_modifications_non_enregistrees(self) -> bool:
        if self.projet is None or not self.dirty:
            return True
        reponse = question_confirmation(
            self,
            "Modifications non enregistrées",
            "Le projet actuel contient des modifications non enregistrées. "
            "Voulez-vous les enregistrer avant de continuer ?",
            avec_annuler=True,
        )
        if reponse == QMessageBox.Cancel:
            return False
        if reponse == QMessageBox.No:
            # L'abandon effectif est validé seulement si l'action suivante aboutit.
            return True
        return self.save_project()

    # Lance la création d'un projet après traitement des modifications en cours.
    def new_project(self) -> None:
        if not self.confirmer_modifications_non_enregistrees():
            return
        dialog = NewProjectDialog(self)
        if dialog.exec() == QDialog.Accepted and dialog.result_path is not None:
            self.dirty = False
            self.on_project_chosen(dialog.result_path, True)

    # Ouvre un fichier projet après traitement des modifications en cours.
    def open_project(self) -> None:
        if not self.confirmer_modifications_non_enregistrees():
            return
        path, _ = QFileDialog.getOpenFileName(self, "Ouvrir un projet", str(PROJECTS_DIR), "Projet ThermoRTC (*.trm)")
        if not path:
            return
        self.dirty = False
        self.on_project_chosen(Path(path), False)

    # Enregistre le projet courant et met à jour son état de modification.
    def save_project(self) -> bool:
        if self.projet is None:
            return False
        try:
            self.mark_changed()
            enregistrer_projet(self.projet)
        except Exception as erreur:
            QMessageBox.critical(
                self, "Enregistrement impossible",
                f"Le projet n'a pas pu être enregistré.\n\n{erreur}"
            )
            return False
        self.dirty = False
        self.workspace_banner.show_message(f"Projet enregistré : {self.projet.chemin}", kind="success")
        return True

    # Enregistre une copie du projet vers l'emplacement choisi.
    def save_project_as(self) -> None:
        if self.projet is None:
            return
        path, _ = QFileDialog.getSaveFileName(self, "Enregistrer sous", str(self.projet.chemin), "Projet ThermoRTC (*.trm)")
        if not path:
            return
        try:
            self.mark_changed()
            self.projet = enregistrer_sous(self.projet, path)
        except Exception as erreur:
            logger.exception("Impossible d'enregistrer le projet sous %s", path)
            QMessageBox.critical(
                self, "Enregistrement impossible",
                f"La copie du projet n'a pas pu être enregistrée.\n\n{erreur}"
            )
            return
        self.dirty = False
        self.workspace_banner.show_message(f"Projet enregistré : {self.projet.chemin}", kind="success")

    def rebuild_for_project(self) -> None:
        while self.stack.count():
            widget = self.stack.widget(0)
            self.stack.removeWidget(widget)
            widget.deleteLater()
        self._create_pages()
        self.dirty = False
        self.go_to_page(0)

    def closeEvent(self, event) -> None:
        if not self.confirmer_modifications_non_enregistrees():
            event.ignore()
            return
        event.accept()


def run() -> int:
    app = QApplication.instance() or QApplication(sys.argv)
    app.setApplicationName("ThermoRTC")
    app.setOrganizationName("ThermoRTC")

    # Ce style et cette palette gardent l'interface lisible quel que soit le thème du système.
    app.setStyle("Fusion")
    palette = QPalette()
    palette.setColor(QPalette.Window, QColor("#f8fafc"))
    palette.setColor(QPalette.WindowText, QColor("#0f172a"))
    palette.setColor(QPalette.Base, QColor("#ffffff"))
    palette.setColor(QPalette.AlternateBase, QColor("#f1f5f9"))
    palette.setColor(QPalette.ToolTipBase, QColor("#0f172a"))
    palette.setColor(QPalette.ToolTipText, QColor("#ffffff"))
    palette.setColor(QPalette.Text, QColor("#0f172a"))
    palette.setColor(QPalette.Button, QColor("#ffffff"))
    palette.setColor(QPalette.ButtonText, QColor("#0f172a"))
    palette.setColor(QPalette.BrightText, QColor("#dc2626"))
    palette.setColor(QPalette.Link, QColor("#0f766e"))
    palette.setColor(QPalette.Highlight, QColor("#0f766e"))
    palette.setColor(QPalette.HighlightedText, QColor("#ffffff"))
    palette.setColor(QPalette.Disabled, QPalette.WindowText, QColor("#94a3b8"))
    palette.setColor(QPalette.Disabled, QPalette.Text, QColor("#94a3b8"))
    palette.setColor(QPalette.Disabled, QPalette.ButtonText, QColor("#94a3b8"))
    app.setPalette(palette)

    if ICON_PATH.exists():
        app.setWindowIcon(QIcon(str(ICON_PATH)))
    window = MainWindow()
    window.showMaximized()
    return app.exec()
