"""Petit moteur de rendu 3D « maison », base uniquement sur QPainter.

Pourquoi ne pas utiliser OpenGL/Qt3D ? Ces technologies dependent du pilote
graphique de la machine cliente (souvent absent/degrade sur les postes de
bureau, machines virtuelles ou connexions a distance utilisees en bureau
d'etudes). QPainter, lui, fonctionne partout ou PySide6 fonctionne deja
(c'est la seule dependance du projet) : c'est donc le choix le plus robuste
pour un logiciel qui doit etre installe chez des utilisateurs finaux.

Le moteur fait un rendu 3D classique en « peintre » (painter's algorithm) :
- projection perspective simple (camera en coordonnees spheriques),
- eclairage de type Lambert (soleil directionnel + lumiere d'appoint),
- tri des faces par profondeur et dessin du fond vers l'avant.

Tout est exprime avec des tuples (x, y, z) pour rester tres leger.
"""

from __future__ import annotations

import math
from dataclasses import dataclass, field

from PySide6.QtCore import QPointF, QRectF, Qt
from PySide6.QtGui import QBrush, QColor, QLinearGradient, QPainter, QPainterPath, QPen, QPixmap, QPolygonF, QRadialGradient, QTransform

Vec3 = tuple[float, float, float]


def vsub(a: Vec3, b: Vec3) -> Vec3:
    return (a[0] - b[0], a[1] - b[1], a[2] - b[2])


def vadd(a: Vec3, b: Vec3) -> Vec3:
    return (a[0] + b[0], a[1] + b[1], a[2] + b[2])


def vscale(a: Vec3, s: float) -> Vec3:
    return (a[0] * s, a[1] * s, a[2] * s)


def vdot(a: Vec3, b: Vec3) -> float:
    return a[0] * b[0] + a[1] * b[1] + a[2] * b[2]


def vcross(a: Vec3, b: Vec3) -> Vec3:
    return (
        a[1] * b[2] - a[2] * b[1],
        a[2] * b[0] - a[0] * b[2],
        a[0] * b[1] - a[1] * b[0],
    )


def vlen(a: Vec3) -> float:
    return math.sqrt(vdot(a, a))


def vnorm(a: Vec3) -> Vec3:
    length = vlen(a)
    if length < 1e-9:
        return (0.0, 0.0, 0.0)
    return vscale(a, 1.0 / length)


def vlerp(a: Vec3, b: Vec3, t: float) -> Vec3:
    return vadd(a, vscale(vsub(b, a), t))


def centroid(points: list[Vec3]) -> Vec3:
    n = len(points)
    x = sum(p[0] for p in points) / n
    y = sum(p[1] for p in points) / n
    z = sum(p[2] for p in points) / n
    return (x, y, z)


def sun_vector(azimuth_deg: float, elevation_deg: float) -> Vec3:
    """Vecteur unitaire pointant VERS le soleil, a partir d'un azimut
    (0=Nord, 90=Est, 180=Sud, 270=Ouest, sens horaire vu de dessus) et d'une
    elevation (0=horizon, 90=zenith). Convention coherente avec la boussole
    (Nord=+Z, Est=+X) deja utilisee pour les baies vitrees dans l'application."""
    az = math.radians(azimuth_deg)
    el = math.radians(elevation_deg)
    return vnorm((math.sin(az) * math.cos(el), math.sin(el), math.cos(az) * math.cos(el)))


def compass_angle(direction: str) -> float:
    return COMPASS_ANGLES.get(direction, 180.0)


COMPASS_ANGLES = {
    "Nord": 0.0, "Nord-Est": 45.0, "Est": 90.0, "Sud-Est": 135.0,
    "Sud": 180.0, "Sud-Ouest": 225.0, "Ouest": 270.0, "Nord-Ouest": 315.0,
}


def lerp_color(c1: QColor, c2: QColor, t: float) -> QColor:
    t = max(0.0, min(1.0, t))
    return QColor(
        int(c1.red() + (c2.red() - c1.red()) * t),
        int(c1.green() + (c2.green() - c1.green()) * t),
        int(c1.blue() + (c2.blue() - c1.blue()) * t),
    )


TEMP_FROID = QColor("#2563eb")
TEMP_NEUTRE = QColor("#a3e635")
TEMP_CHAUD = QColor("#f97316")


def couleur_temperature(t_normalisee: float) -> QColor:
    """0 = froid (bleu), 0.5 = neutre (vert), 1 = chaud (orange/rouge)."""
    t_normalisee = max(0.0, min(1.0, t_normalisee))
    if t_normalisee < 0.5:
        return lerp_color(TEMP_FROID, TEMP_NEUTRE, t_normalisee / 0.5)
    return lerp_color(TEMP_NEUTRE, TEMP_CHAUD, (t_normalisee - 0.5) / 0.5)


@dataclass
# D'finit le point de vue et les limites de rotation et de zoom.
class Camera:
    target: Vec3 = (0.0, 0.0, 0.0)
    distance: float = 6.0
    yaw: float = -35.0
    pitch: float = 20.0
    fov: float = 38.0
    min_distance: float = 0.6
    max_distance: float = 80.0
    min_pitch: float = -5.0
    max_pitch: float = 85.0

    def position(self) -> Vec3:
        yaw = math.radians(self.yaw)
        pitch = math.radians(self.pitch)
        cp = math.cos(pitch)
        return (
            self.target[0] + self.distance * cp * math.sin(yaw),
            self.target[1] + self.distance * math.sin(pitch),
            self.target[2] + self.distance * cp * math.cos(yaw),
        )

    def basis(self):
        pos = self.position()
        forward = vnorm(vsub(self.target, pos))
        world_up = (0.0, 1.0, 0.0)
        right = vnorm(vcross(forward, world_up))
        if vlen(right) < 1e-6:
            right = (1.0, 0.0, 0.0)
        up = vcross(right, forward)
        return pos, forward, right, up

    def orbit(self, delta_yaw: float, delta_pitch: float) -> None:
        self.yaw = (self.yaw + delta_yaw) % 360
        self.pitch = max(self.min_pitch, min(self.max_pitch, self.pitch + delta_pitch))

    def zoom(self, factor: float) -> None:
        self.distance = max(self.min_distance, min(self.max_distance, self.distance * factor))


class Projector:
    """Projette des points 3D dans le repere ecran pour une camera/viewport donnes."""

    def __init__(self, camera: Camera, viewport: QRectF) -> None:
        self.cam_pos, self.forward, self.right, self.up = camera.basis()
        self.viewport = viewport
        self.f = (viewport.height() / 2.0) / math.tan(math.radians(camera.fov) / 2.0)
        self.cx = viewport.center().x()
        self.cy = viewport.center().y()

    def project(self, p: Vec3) -> tuple[QPointF, float] | None:
        rel = vsub(p, self.cam_pos)
        cam_x = vdot(rel, self.right)
        cam_y = vdot(rel, self.up)
        cam_z = vdot(rel, self.forward)
        if cam_z < 0.05:
            return None
        sx = self.cx + self.f * cam_x / cam_z
        sy = self.cy - self.f * cam_y / cam_z
        return QPointF(sx, sy), cam_z


@dataclass
class Face3D:
    verts: list[Vec3]
    color: QColor
    alpha: int = 255
    edge: bool = True
    gradient: bool = True
    double_face: bool = True
    glass: bool = False
    tag: str = ""
    texture: "QPixmap | None" = None
    tile_size: tuple[float, float] = (0.5, 0.5)
    tint: "QColor | None" = None
    tint_strength: float = 0.0


@dataclass
class Line3D:
    p0: Vec3
    p1: Vec3
    color: QColor
    width: float = 1.6
    dashed: bool = False
    alpha: int = 255


@dataclass
class Marker3D:
    pos: Vec3
    kind: str = "arrow"
    color: QColor = field(default_factory=lambda: QColor("#f97316"))
    size: float = 8.0
    direction: Vec3 = (0.0, 0.0, 1.0)
    text: str = ""


@dataclass
class Label3D:
    pos: Vec3
    text: str
    color: QColor = field(default_factory=lambda: QColor("#0f172a"))
    align: int = Qt.AlignLeft | Qt.AlignVCenter
    bold: bool = False
    dx: float = 8.0
    dy: float = 0.0


def box_faces(x0, x1, y0, y1, z0, z1, color, sides="all", **kwargs) -> list[Face3D]:
    """Cree les faces d'un pave droit axe. `sides` permet de n'en garder
    qu'une partie ("walls" = les 4 faces verticales, ou une liste explicite
    parmi z0,z1,x0,x1,y0,y1)."""
    p = {
        "lll": (x0, y0, z0), "hll": (x1, y0, z0), "hhl": (x1, y1, z0), "lhl": (x0, y1, z0),
        "llh": (x0, y0, z1), "hlh": (x1, y0, z1), "hhh": (x1, y1, z1), "lhh": (x0, y1, z1),
    }
    # L'ordre des sommets oriente les textures et les normales vers l'extérieur.
    definitions = {
        "z0": [p["hll"], p["lll"], p["lhl"], p["hhl"]],
        "z1": [p["llh"], p["hlh"], p["hhh"], p["lhh"]],
        "x0": [p["lll"], p["llh"], p["lhh"], p["lhl"]],
        "x1": [p["hlh"], p["hll"], p["hhl"], p["hhh"]],
        "y0": [p["lll"], p["hll"], p["hlh"], p["llh"]],
        "y1": [p["lhh"], p["hhh"], p["hhl"], p["lhl"]],
    }
    if sides == "all":
        keys = ["z0", "z1", "x0", "x1", "y0", "y1"]
    elif sides == "walls":
        keys = ["z0", "z1", "x0", "x1"]
    else:
        keys = list(sides)
    return [Face3D(verts=definitions[k], color=color, **kwargs) for k in keys]


def quad(p0: Vec3, p1: Vec3, p2: Vec3, p3: Vec3, color, **kwargs) -> Face3D:
    return Face3D(verts=[p0, p1, p2, p3], color=color, **kwargs)


def render_scene(
    painter: QPainter,
    viewport: QRectF,
    camera: Camera,
    faces: list[Face3D],
    lines: list[Line3D] | None = None,
    markers: list[Marker3D] | None = None,
    labels: list[Label3D] | None = None,
    sun_dir: Vec3 = (0.35, 0.82, 0.28),
    ambient: float = 0.46,
    sun_strength: float = 0.62,
    fill_strength: float = 0.14,
) -> Projector:
    """Dessine la scene 3D fournie dans le painter, a l'interieur de `viewport`.
    Renvoie le projecteur utilise (utile pour placer une legende/etiquette apres coup)."""
    lines = lines or []
    markers = markers or []
    labels = labels or []
    proj = Projector(camera, viewport)
    sun_dir = vnorm(sun_dir)

    items: list[tuple[float, str, object]] = []

    for face in faces:
        verts = face.verts
        if len(verts) < 3:
            continue
        normal = vnorm(vcross(vsub(verts[1], verts[0]), vsub(verts[2], verts[0])))
        face_centroid = centroid(verts)
        view_vector = vnorm(vsub(proj.cam_pos, face_centroid))
        if not face.double_face and vdot(normal, view_vector) < 0:
            continue
        diffuse = max(0.0, vdot(normal, sun_dir))
        fill = max(0.0, vdot(normal, view_vector))
        brightness = ambient + sun_strength * diffuse + fill_strength * fill
        projected: list[QPointF] = []
        depths: list[float] = []
        ok = True
        for v in verts:
            result = proj.project(v)
            if result is None:
                ok = False
                break
            pt, depth = result
            projected.append(pt)
            depths.append(depth)
        if not ok or len(projected) < 3:
            continue
        avg_depth = sum(depths) / len(depths)
        items.append((avg_depth, "face", (projected, brightness, face)))

    for line in lines:
        r0 = proj.project(line.p0)
        r1 = proj.project(line.p1)
        if r0 is None or r1 is None:
            continue
        pt0, d0 = r0
        pt1, d1 = r1
        items.append(((d0 + d1) / 2.0, "line", (pt0, pt1, line)))

    items.sort(key=lambda it: it[0], reverse=True)

    painter.save()
    painter.setRenderHint(QPainter.Antialiasing, True)
    painter.setClipRect(viewport)
    for _depth, kind, payload in items:
        if kind == "face":
            _draw_face(painter, *payload)
        else:
            pt0, pt1, line = payload
            pen = QPen(line.color, line.width)
            if line.dashed:
                pen.setStyle(Qt.DashLine)
            pen.setCapStyle(Qt.RoundCap)
            painter.setPen(pen)
            painter.setOpacity(line.alpha / 255.0)
            painter.drawLine(pt0, pt1)
            painter.setOpacity(1.0)

    for marker in markers:
        result = proj.project(marker.pos)
        if result is None:
            continue
        pt, _ = result
        _draw_marker(painter, pt, marker)

    font = painter.font()
    for label in labels:
        result = proj.project(label.pos)
        if result is None:
            continue
        pt, _ = result
        f = font
        f.setBold(label.bold)
        f.setPointSizeF(9.0 if not label.bold else 9.5)
        painter.setFont(f)
        painter.setPen(QPen(label.color))
        metrics = painter.fontMetrics()
        text_rect = QRectF(pt.x() + label.dx, pt.y() + label.dy - metrics.height() / 2, 220, metrics.height())
        painter.drawText(text_rect, int(label.align), label.text)

    painter.restore()
    return proj


def _draw_face(painter: QPainter, projected_pts: list[QPointF], brightness: float, face: Face3D) -> None:
    poly = QPolygonF(projected_pts)
    base = face.color
    factor = max(0.0, min(1.4, brightness))

    if face.texture is not None and len(face.verts) >= 4 and len(projected_pts) >= 4:
        drawn = _fill_textured_polygon(painter, poly, projected_pts, factor, face)
    else:
        drawn = False

    if not drawn:
        shaded = QColor(
            min(255, int(base.red() * factor)),
            min(255, int(base.green() * factor)),
            min(255, int(base.blue() * factor)),
        )
        alpha = face.alpha
        if face.glass:
            alpha = min(alpha, 150)
        painter.setPen(Qt.NoPen)
        if face.gradient:
            rect = poly.boundingRect()
            top_left = rect.topLeft()
            bottom_left = QPointF(rect.left(), rect.bottom())
            grad = QLinearGradient(top_left, bottom_left)
            top_color = QColor(shaded.lighter(118))
            bottom_color = QColor(shaded.darker(112))
            top_color.setAlpha(alpha)
            bottom_color.setAlpha(alpha)
            grad.setColorAt(0.0, top_color)
            grad.setColorAt(1.0, bottom_color)
            painter.setBrush(QBrush(grad))
        else:
            color = QColor(shaded)
            color.setAlpha(alpha)
            painter.setBrush(QBrush(color))
        painter.drawPolygon(poly)

    if face.tint is not None and face.tint_strength > 0:
        wash = QColor(face.tint)
        wash.setAlphaF(max(0.0, min(1.0, face.tint_strength)))
        painter.setPen(Qt.NoPen)
        painter.setBrush(QBrush(wash))
        painter.drawPolygon(poly)

    if face.edge:
        edge_base = QColor(
            min(255, int(base.red() * min(factor, 1.0))),
            min(255, int(base.green() * min(factor, 1.0))),
            min(255, int(base.blue() * min(factor, 1.0))),
        )
        edge_color = edge_base.darker(150)
        edge_color.setAlpha(min(255, face.alpha + 60))
        painter.setPen(QPen(edge_color, 1.0))
        painter.setBrush(Qt.NoBrush)
        painter.drawPolygon(poly)

    if face.glass and drawn is False:
        rect = poly.boundingRect()
        path = QPainterPath()
        path.addPolygon(poly)
        painter.save()
        painter.setClipPath(path)
        reflet = QLinearGradient(rect.topLeft(), rect.bottomRight())
        reflet.setColorAt(0.15, QColor(255, 255, 255, 70))
        reflet.setColorAt(0.35, QColor(255, 255, 255, 0))
        reflet.setColorAt(0.65, QColor(255, 255, 255, 0))
        reflet.setColorAt(0.85, QColor(255, 255, 255, 35))
        painter.fillRect(rect, reflet)
        painter.restore()


def _fill_textured_polygon(painter: QPainter, poly: QPolygonF, projected_pts: list[QPointF], factor: float, face: Face3D) -> bool:
    """Remplit le polygone avec le motif de `face.texture`, mis a l'echelle
    et oriente selon la taille reelle (en metres) de la face, puis assombri/
    eclairci selon `factor` (multiplication, comme un eclairage classique)."""
    v0, v1, _v2, v3 = face.verts[0], face.verts[1], face.verts[2], face.verts[3]
    edge_u_m = vlen(vsub(v1, v0))
    edge_v_m = vlen(vsub(v3, v0))
    tile_u, tile_v = face.tile_size
    tex_w, tex_h = face.texture.width(), face.texture.height()
    span_u = tex_w * (edge_u_m / max(tile_u, 0.02))
    span_v = tex_h * (edge_v_m / max(tile_v, 0.02))
    if span_u < 1.0 or span_v < 1.0 or len(projected_pts) < 4:
        return False
    p0, p1, p3 = projected_pts[0], projected_pts[1], projected_pts[3]
    transform = QTransform(
        (p1.x() - p0.x()) / span_u, (p1.y() - p0.y()) / span_u,
        (p3.x() - p0.x()) / span_v, (p3.y() - p0.y()) / span_v,
        p0.x(), p0.y(),
    )
    brush = QBrush(face.texture)
    brush.setTransform(transform)
    painter.save()
    painter.setPen(Qt.NoPen)
    painter.setBrush(brush)
    painter.drawPolygon(poly)
    gray = max(0, min(255, int(max(0.3, min(1.05, factor)) * 255)))
    painter.setCompositionMode(QPainter.CompositionMode_Multiply)
    painter.setBrush(QColor(gray, gray, gray))
    painter.drawPolygon(poly)
    painter.setCompositionMode(QPainter.CompositionMode_SourceOver)
    painter.restore()
    return True


def _draw_marker(painter: QPainter, pt: QPointF, marker: Marker3D) -> None:
    painter.save()
    if marker.kind == "sun":
        glow = QRadialGradient(pt, marker.size * 2.6)
        c1 = QColor(marker.color)
        c1.setAlpha(230)
        c2 = QColor(marker.color)
        c2.setAlpha(0)
        glow.setColorAt(0.0, c1)
        glow.setColorAt(1.0, c2)
        painter.setPen(Qt.NoPen)
        painter.setBrush(QBrush(glow))
        painter.drawEllipse(pt, marker.size * 2.6, marker.size * 2.6)
        painter.setBrush(QBrush(marker.color))
        painter.drawEllipse(pt, marker.size, marker.size)
    elif marker.kind == "dot":
        painter.setPen(Qt.NoPen)
        painter.setBrush(QBrush(marker.color))
        painter.drawEllipse(pt, marker.size, marker.size)
    elif marker.kind == "badge":
        painter.setPen(QPen(QColor(255, 255, 255, 230), 1.4))
        painter.setBrush(QBrush(marker.color))
        painter.drawEllipse(pt, marker.size, marker.size)
        font = painter.font()
        font.setBold(True)
        font.setPointSizeF(max(7.0, marker.size * 0.95))
        painter.setFont(font)
        painter.setPen(QColor("#ffffff"))
        rect = QRectF(pt.x() - marker.size, pt.y() - marker.size, marker.size * 2, marker.size * 2)
        painter.drawText(rect, int(Qt.AlignCenter), marker.text)
    else:
        painter.setPen(QPen(marker.color, 2.0))
        painter.setBrush(QBrush(marker.color))
        s = marker.size
        path = QPainterPath()
        path.moveTo(pt.x() - s, pt.y() - s * 0.7)
        path.lineTo(pt.x() + s, pt.y())
        path.lineTo(pt.x() - s, pt.y() + s * 0.7)
        painter.drawPath(path)
    painter.restore()


def ground_grid_faces(half_x: float, half_z: float, color: QColor) -> Face3D:
    """Un simple plan de sol (une seule face tres etendue) pour ancrer la scene."""
    return Face3D(
        verts=[(-half_x, 0.0, -half_z), (half_x, 0.0, -half_z), (half_x, 0.0, half_z), (-half_x, 0.0, half_z)],
        color=color,
        gradient=False,
        edge=False,
        double_face=True,
    )


def soft_shadow_face(cx: float, cz: float, rx: float, rz: float, segments: int = 28) -> Face3D:
    """Approxime une ombre douce au sol par un polygone elliptique semi-transparent."""
    pts = []
    for i in range(segments):
        angle = 2 * math.pi * i / segments
        pts.append((cx + rx * math.cos(angle), 0.004, cz + rz * math.sin(angle)))
    return Face3D(verts=pts, color=QColor(10, 15, 25), alpha=55, gradient=False, edge=False)
