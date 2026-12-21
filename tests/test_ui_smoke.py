import unittest
from pathlib import Path

from PySide6.QtGui import QImage
from PySide6.QtWidgets import QApplication

from database.db import ProjetThermique
from models.ouvrage import Ouvrage
from ui.constants import PAGE_TITLES
from ui.main_window import MainWindow
from ui.building3d import Building3DPage, BuildingMass3DView
from ui.performance import PerformancePage


class TestUiSmoke(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.app = QApplication.instance() or QApplication([])

    def test_building_3d_view_renders(self):
        view = BuildingMass3DView()
        view.resize(640, 480)
        image = QImage(640, 480, QImage.Format_ARGB32)
        image.fill(0)
        view.render(image)
        self.assertFalse(image.isNull())

    def test_new_pages_can_be_constructed(self):
        project = ProjetThermique(chemin=Path("smoke-test.trm"), ouvrage=Ouvrage())
        building_page = Building3DPage()
        performance_page = PerformancePage(project)
        self.assertIsNotNone(building_page.view)
        self.assertIsNotNone(performance_page.result)

    def test_main_window_integrates_both_pages(self):
        window = MainWindow()
        window.projet = ProjetThermique(chemin=Path("navigation-smoke.trm"), ouvrage=Ouvrage())
        window._create_pages()
        self.assertEqual(len(window.pages), len(PAGE_TITLES))
        self.assertEqual(window.pages[8].title_label.text(), "Vue 3D du bâtiment")
        self.assertEqual(window.pages[9].title_label.text(), "Approche performantielle")
        window.close()


if __name__ == "__main__":
    unittest.main()
