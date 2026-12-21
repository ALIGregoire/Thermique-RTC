"""Maquette volumétrique 3D paramétrique du bâtiment."""
from __future__ import annotations

from PySide6.QtCore import QRectF, Qt
from PySide6.QtGui import QColor, QLinearGradient, QPainter
from PySide6.QtWidgets import QDoubleSpinBox, QFormLayout, QGroupBox, QHBoxLayout, QLabel, QVBoxLayout

from ui.engine3d import Camera, Face3D, Line3D, box_faces, ground_grid_faces, quad, render_scene, soft_shadow_face, sun_vector
from ui.view3d import Orbit3DWidget
from ui.widgets import SectionPage


class BuildingMass3DView(Orbit3DWidget):
    """Vue 3D interactive d'un volume simple, indépendante du calcul réglementaire."""

    def __init__(self) -> None:
        super().__init__()
        self.building_length = 12.0
        self.building_width = 8.0
        self.building_height = 3.2
        self.window_count = 4
        self._set_camera()

    def set_dimensions(self, length: float, width: float, height: float, window_count: int) -> None:
        self.building_length, self.building_width, self.building_height = length, width, height
        self.window_count = window_count
        self._set_camera()
        self.update()

    def _set_camera(self) -> None:
        scale = max(self.building_length, self.building_width, self.building_height, 1.0)
        self._configure_default_camera(
            target=(0.0, self.building_height * 0.48, 0.0),
            distance=scale * 3.2,
            yaw=-38.0,
            pitch=24.0,
            fov=38.0,
            min_distance=scale * 0.9,
            max_distance=scale * 12.0,
        )

    def paintEvent(self, event) -> None:
        painter = QPainter(self)
        painter.setRenderHint(QPainter.Antialiasing)
        bg = QLinearGradient(0, 0, 0, self.height())
        bg.setColorAt(0, QColor("#f8fafc"))
        bg.setColorAt(1, QColor("#e2e8f0"))
        painter.fillRect(self.rect(), bg)

        lx, wz, hy = self.building_length, self.building_width, self.building_height
        x0, x1 = -lx / 2, lx / 2
        z0, z1 = -wz / 2, wz / 2
        wall = QColor("#d7dce2")
        faces = [ground_grid_faces(lx * 1.2, wz * 1.4, QColor("#e8edf2"))]
        faces.extend(box_faces(x0, x1, 0, hy, z0, z1, wall, sides=["z0", "z1", "x0", "x1"], gradient=True))
        faces.extend(box_faces(x0, x1, hy, hy + 0.12, z0, z1, QColor("#64748b"), sides=["y1", "z0", "z1", "x0", "x1"], gradient=True))
        faces.append(soft_shadow_face(0, 0, lx * 0.62, wz * 0.62))

        front_z = z0 - 0.025
        n = max(1, self.window_count)
        window_w = min(lx * 0.13, 1.8)
        window_h = min(hy * 0.42, 1.35)
        bottom = hy * 0.34
        for i in range(n):
            center_x = x0 + lx * (i + 1) / (n + 1)
            xa, xb = center_x - window_w / 2, center_x + window_w / 2
            ya, yb = bottom, bottom + window_h
            faces.append(quad((xa, ya, front_z), (xb, ya, front_z), (xb, yb, front_z), (xa, yb, front_z), QColor("#6fb7d5"), alpha=190, glass=True, gradient=False))
            faces.append(quad((xa - .04, ya - .04, front_z - .01), (xb + .04, ya - .04, front_z - .01), (xb + .04, ya, front_z - .01), (xa - .04, ya, front_z - .01), QColor("#475569"), gradient=False))
            faces.append(quad((xa - .04, yb, front_z - .01), (xb + .04, yb, front_z - .01), (xb + .04, yb + .04, front_z - .01), (xa - .04, yb + .04, front_z - .01), QColor("#475569"), gradient=False))
        door_w, door_h = min(1.0, lx * .1), min(2.1, hy * .78)
        dx = x0 + lx * .13
        faces.append(quad((dx, .02, front_z - .03), (dx + door_w, .02, front_z - .03), (dx + door_w, door_h, front_z - .03), (dx, door_h, front_z - .03), QColor("#8b5e3c"), gradient=False))
        lines = [
            Line3D((x0, .01, z0), (x1, .01, z0), QColor("#475569"), 1.2),
            Line3D((x1, .01, z0), (x1, .01, z1), QColor("#475569"), 1.2),
            Line3D((x1, .01, z1), (x0, .01, z1), QColor("#475569"), 1.2),
            Line3D((x0, .01, z1), (x0, .01, z0), QColor("#475569"), 1.2),
        ]
        render_scene(
            painter, QRectF(self.rect()), self.camera, faces, lines=lines,
            sun_dir=sun_vector(205, 48), ambient=.58, sun_strength=.48, fill_strength=.18,
        )
        painter.end()


class Building3DPage(SectionPage):
    """Page de visualisation volumétrique 3D avec dimensions paramétriques."""

    def __init__(self) -> None:
        super().__init__("Vue 3D du bâtiment")
        controls = QGroupBox("Dimensions de la maquette")
        form = QFormLayout(controls)
        self.length = self._spin(2, 100, 12)
        self.width_m = self._spin(2, 100, 8)
        self.height_m = self._spin(2, 30, 3.2)
        self.windows = self._spin(0, 30, 4, integer=True)
        form.addRow("Longueur (m)", self.length)
        form.addRow("Largeur (m)", self.width_m)
        form.addRow("Hauteur des murs (m)", self.height_m)
        form.addRow("Nombre d'ouvertures en façade", self.windows)
        self.view = BuildingMass3DView()
        self.view.setMinimumHeight(360)
        hint = QLabel(
            "Glissez la souris pour faire pivoter le modèle et utilisez la molette pour zoomer. "
            "Cette maquette est une représentation volumétrique indicative : ses dimensions et "
            "ouvertures ne sont pas encore extraites automatiquement du dossier architectural."
        )
        hint.setWordWrap(True)
        hint.setObjectName("limitBox")
        row = QHBoxLayout()
        row.addWidget(controls)
        row.addWidget(hint, 1)
        self.content_layout.addLayout(row)
        self.content_layout.addWidget(self.view, 1)
        for field in (self.length, self.width_m, self.height_m, self.windows):
            field.valueChanged.connect(self._refresh)

    @staticmethod
    def _spin(minimum: float, maximum: float, value: float, integer: bool = False) -> QDoubleSpinBox:
        field = QDoubleSpinBox()
        field.setRange(minimum, maximum)
        field.setDecimals(0 if integer else 2)
        field.setSingleStep(1 if integer else .1)
        field.setValue(value)
        return field

    def _refresh(self) -> None:
        self.view.set_dimensions(
            self.length.value(), self.width_m.value(), self.height_m.value(), int(self.windows.value())
        )
