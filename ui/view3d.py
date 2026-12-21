"""Widgets de visualisation 3D de ThermoRTC.

`LayerStack3DView` : vue 3D d'une paroi opaque (mur/toiture/plancher), qui
montre l'empilement reel de ses couches de materiaux avec un rendu
realiste (motifs de brique, enduit, bois...), vue eclatee et simulation
d'echange de chaleur a travers l'epaisseur.

Se pilote a la souris : glisser pour tourner autour de la scene, molette
pour zoomer.
"""

from __future__ import annotations

from PySide6.QtCore import QRectF, Qt, QTimer
from PySide6.QtGui import QColor, QLinearGradient, QPainter, QPen
from PySide6.QtWidgets import QWidget

from models.couche import Couche
from ui.engine3d import (
    Camera,
    Face3D,
    Label3D,
    Line3D,
    Marker3D,
    box_faces,
    couleur_temperature,
    render_scene,
    sun_vector,
    vscale,
)
from ui.textures3d import texture_for_material


class Orbit3DWidget(QWidget):
    """Widget generique affichant une scene 3D pilotee a la souris."""

    def __init__(self) -> None:
        super().__init__()
        self.camera = Camera()
        self._default_camera = Camera()
        self._last_pos = None
        self.setMinimumSize(260, 200)
        self.setCursor(Qt.OpenHandCursor)

    def _configure_default_camera(self, **kwargs) -> None:
        self.camera = Camera(**kwargs)
        self._default_camera = Camera(**kwargs)

    def reset_view(self) -> None:
        self.camera = Camera(**vars(self._default_camera))
        self.update()

    def mousePressEvent(self, event) -> None:
        self._last_pos = event.position()
        self.setCursor(Qt.ClosedHandCursor)

    def mouseMoveEvent(self, event) -> None:
        if self._last_pos is None:
            return
        pos = event.position()
        delta_x = pos.x() - self._last_pos.x()
        delta_y = pos.y() - self._last_pos.y()
        self._last_pos = pos
        self.camera.orbit(-delta_x * 0.4, -delta_y * 0.3)
        self.update()

    def mouseReleaseEvent(self, event) -> None:
        self._last_pos = None
        self.setCursor(Qt.OpenHandCursor)

    def wheelEvent(self, event) -> None:
        factor = 0.88 if event.angleDelta().y() > 0 else 1.14
        self.camera.zoom(factor)
        self.update()

    def leaveEvent(self, event) -> None:
        self._last_pos = None
        self.setCursor(Qt.OpenHandCursor)


def _temp_at_fraction(interfaces: list[float], temps: list[float], total: float, t: float) -> float:
    if total <= 0:
        return temps[0] if temps else 20.0
    target = max(0.0, min(1.0, t)) * total
    for i in range(len(interfaces) - 1):
        if target <= interfaces[i + 1] or i == len(interfaces) - 2:
            span = (interfaces[i + 1] - interfaces[i]) or 1e-6
            local_t = (target - interfaces[i]) / span
            return temps[i] + (temps[i + 1] - temps[i]) * local_t
    return temps[-1]


def build_layer_scene(
    couches: list[Couche],
    explode: float = 0.0,
    width: float = 1.0,
    height: float = 0.78,
    target_depth: float = 0.5,
    show_heat: bool = False,
    t_ext: float = 32.0,
    t_int: float = 24.0,
    time_phase: float = 0.0,
    origin: tuple[float, float, float] = (0.0, 0.0, 0.0),
    scale_mult: float = 1.0,
    labels_on: bool = True,
) -> dict:
    """Construit la geometrie 3D d'une paroi (panneau representatif) a
    partir de ses couches reelles, dans l'ordre de saisie (couche 1 =
    face exterieure). Renvoie faces/lignes/etiquettes/marqueurs prets a
    etre passes a `render_scene`, ainsi que quelques metadonnees utiles
    (hauteur, profondeur totale...)."""
    result = dict(faces=[], lines=[], markers=[], labels=[], width=width, height=height, depth=target_depth, temps=[])
    if not couches:
        return result

    def place(local: tuple[float, float, float]) -> tuple[float, float, float]:
        return (
            origin[0] + local[0] * scale_mult,
            origin[1] + local[1] * scale_mult,
            origin[2] + local[2] * scale_mult,
        )

    total_epaisseur = sum(max(c.epaisseur, 0.002) for c in couches) or 0.1
    scale = target_depth / total_epaisseur
    x0, x1 = -width / 2, width / 2
    y0, y1 = 0.0, height
    gap = 0.2 * target_depth

    slabs = []
    z_cursor = 0.0
    interfaces = [0.0]
    for couche in couches:
        thickness = max(couche.epaisseur, 0.002) * scale
        slabs.append((z_cursor, z_cursor + thickness, couche))
        z_cursor += thickness
        interfaces.append(z_cursor)
    total_scaled = z_cursor

    total_r = sum(max(c.resistance, 1e-6) for c in couches) or 1.0
    temps = [t_ext]
    cumulative_r = 0.0
    for couche in couches:
        cumulative_r += max(couche.resistance, 1e-6)
        temps.append(t_ext + (t_int - t_ext) * (cumulative_r / total_r))

    faces: list[Face3D] = []
    lines: list[Line3D] = []
    labels: list[Label3D] = []
    badges: list[Marker3D] = []

    for index, (zs, ze, couche) in enumerate(slabs):
        shift = index * gap * explode
        lz0, lz1 = zs + shift, ze + shift
        color = QColor(couche.couleur)
        texture, tile_size = texture_for_material(couche.materiau.nom, color)
        for f in box_faces(x0, x1, y0, y1, lz0, lz1, color, gradient=True, edge=True, texture=texture, tile_size=tile_size):
            f.verts = [place(v) for v in f.verts]
            faces.append(f)
        lines.append(
            Line3D(place((x0, y1, lz0)), place((x1, y1, lz0)), QColor("#94a3b8"), width=1.0, dashed=True, alpha=150)
        )
        if labels_on:
            mid_z = (lz0 + lz1) / 2
            badge_color = QColor(couche.couleur).darker(130)
            badges.append(
                Marker3D(pos=place((0.0, y1 + 0.05, mid_z)), kind="badge", color=badge_color, size=9.5 * scale_mult, text=str(index + 1))
            )

    total_shift = max(0, len(slabs) - 1) * gap * explode
    last_z = total_scaled + total_shift
    lines.append(Line3D(place((x0, y1, last_z)), place((x1, y1, last_z)), QColor("#94a3b8"), width=1.0, dashed=True, alpha=150))
    if labels_on:
        labels.append(Label3D(pos=place((0.0, y1 + 0.06, -0.07)), text="EXTÉRIEUR", bold=True, align=Qt.AlignHCenter, color=QColor("#0f766e"), dx=-110.0))
        labels.append(Label3D(pos=place((0.0, y1 + 0.06, last_z + 0.07)), text="INTÉRIEUR", bold=True, align=Qt.AlignHCenter, color=QColor("#b45309"), dx=-110.0))

    markers: list[Marker3D] = list(badges)
    if show_heat:
        n_arrows = 6
        speed = 0.22
        for k in range(n_arrows):
            t = ((k / n_arrows) + time_phase * speed) % 1.0
            pos_z = t * last_z
            temp = _temp_at_fraction(interfaces, temps, total_scaled, t)
            temp_norm = 0.5
            if temps:
                lo, hi = min(t_ext, t_int), max(t_ext, t_int)
                if hi > lo:
                    temp_norm = (temp - lo) / (hi - lo)
                    if t_ext < t_int:
                        temp_norm = 1.0 - temp_norm
            color = couleur_temperature(temp_norm if t_ext >= t_int else 1.0 - temp_norm)
            markers.append(Marker3D(pos=place((0.0, y1 + 0.025, pos_z)), kind="arrow", color=color, size=5.5 * scale_mult))

    result.update(faces=faces, lines=lines, markers=markers, labels=labels, depth=last_z, temps=temps, interfaces=interfaces)
    return result


class LayerStack3DView(Orbit3DWidget):
    """Vue 3D de la coupe d'une paroi (mur, toiture ou plancher)."""

    def __init__(self) -> None:
        super().__init__()
        self.couches: list[Couche] = []
        self.explode = 0.0
        self.show_heat = False
        self.show_sun = True
        self.t_ext = 32.0
        self.t_int = 24.0
        self._phase = 0.0
        self._configure_default_camera(target=(0.0, 0.4, 0.35), distance=2.5, yaw=-42.0, pitch=20.0, fov=30.0)
        self._timer = QTimer(self)
        self._timer.timeout.connect(self._tick)
        self._timer.start(55)

    def _tick(self) -> None:
        if self.show_heat and self.couches:
            self._phase += 0.02
            self.update()

    def set_couches(self, couches: list[Couche]) -> None:
        self.couches = couches
        self.update()

    def set_explode(self, value: float) -> None:
        self.explode = max(0.0, min(1.0, value))
        self.update()

    def set_show_heat(self, value: bool) -> None:
        self.show_heat = value
        self.update()

    def set_show_sun(self, value: bool) -> None:
        self.show_sun = value
        self.update()

    def set_temperatures(self, t_ext: float, t_int: float) -> None:
        self.t_ext = t_ext
        self.t_int = t_int
        self.update()

    def paintEvent(self, event) -> None:
        painter = QPainter(self)
        painter.setRenderHint(QPainter.Antialiasing)
        gradient = QLinearGradient(0, 0, 0, self.height())
        gradient.setColorAt(0.0, QColor("#f8fafc"))
        gradient.setColorAt(1.0, QColor("#e7edf3"))
        painter.fillRect(self.rect(), gradient)
        if not self.couches:
            painter.setPen(QColor("#94a3b8"))
            painter.drawText(self.rect(), Qt.AlignCenter, "Ajoutez au moins une couche pour voir l'aperçu 3D")
            painter.end()
            return

        data = build_layer_scene(
            self.couches,
            explode=self.explode,
            show_heat=self.show_heat,
            t_ext=self.t_ext,
            t_int=self.t_int,
            time_phase=self._phase,
        )
        markers = list(data["markers"])
        sun_azimuth, sun_elevation = 205.0, 46.0
        if self.show_sun:
            markers.append(Marker3D(pos=(0.0, data["height"] + 0.5, -0.55), kind="sun", color=QColor("#fbbf24"), size=11))
        sun_dir = sun_vector(sun_azimuth, sun_elevation)

        legend_width = 190.0
        viewport = QRectF(self.rect()).adjusted(0, 0, -legend_width, 0)
        render_scene(
            painter,
            viewport,
            self.camera,
            data["faces"],
            data["lines"],
            markers,
            data["labels"],
            sun_dir=sun_dir,
            ambient=0.5,
            sun_strength=0.6,
            fill_strength=0.2,
        )
        self._draw_legend(painter, legend_width)
        if self.show_heat:
            self._draw_heat_legend(painter, legend_width)
        painter.end()

    def _draw_legend(self, painter: QPainter, legend_width: float) -> None:
        x = self.width() - legend_width + 10
        y = 14.0
        painter.setPen(QColor("#0f172a"))
        font = painter.font()
        font.setBold(True)
        font.setPointSizeF(9.5)
        painter.setFont(font)
        painter.drawText(QRectF(x, y, legend_width - 20, 18), Qt.AlignLeft, "Composition (ext. → int.)")
        y += 22
        font.setBold(False)
        font.setPointSizeF(8.8)
        for index, couche in enumerate(self.couches, start=1):
            badge_rect = QRectF(x, y + 2, 15, 15)
            painter.setBrush(QColor(couche.couleur).darker(130))
            painter.setPen(QColor(255, 255, 255))
            painter.drawEllipse(badge_rect)
            painter.setPen(QColor("#0f172a"))
            painter.setFont(font)
            painter.drawText(badge_rect, Qt.AlignCenter, str(index))
            texte = f"{couche.materiau.nom}\n{couche.epaisseur * 100:.1f} cm — λ={couche.materiau._lambda:.3f}"
            painter.drawText(QRectF(x + 20, y - 1, legend_width - 40, 34), Qt.TextWordWrap, texte)
            y += 40

    def _draw_heat_legend(self, painter: QPainter, legend_width: float) -> None:
        x = self.width() - legend_width + 10
        y = self.height() - 40
        rect = QRectF(x, y, legend_width - 26, 16)
        gradient = QLinearGradient(rect.left(), 0, rect.right(), 0)
        gradient.setColorAt(0.0, QColor("#2563eb"))
        gradient.setColorAt(0.5, QColor("#a3e635"))
        gradient.setColorAt(1.0, QColor("#f97316"))
        painter.setPen(Qt.NoPen)
        painter.setBrush(gradient)
        painter.drawRoundedRect(rect, 4, 4)
        painter.setPen(QColor("#334155"))
        font = painter.font()
        font.setBold(False)
        font.setPointSizeF(8.2)
        painter.setFont(font)
        painter.drawText(QRectF(rect.left(), rect.top() - 15, 220, 14), Qt.AlignLeft, "Flux thermique")
        painter.drawText(QRectF(rect.left() - 2, rect.bottom() + 1, 70, 14), Qt.AlignLeft, f"{min(self.t_ext, self.t_int):.0f}°C")
        painter.drawText(QRectF(rect.right() - 68, rect.bottom() + 1, 70, 14), Qt.AlignRight, f"{max(self.t_ext, self.t_int):.0f}°C")


