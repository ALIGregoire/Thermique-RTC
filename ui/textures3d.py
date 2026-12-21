"""Motifs (textures) proceduraux utilises par le moteur 3D pour donner un
aspect matiere realiste aux parois (brique, enduit/beton, bois, tole,
isolant, carrelage...) sans avoir besoin d'images externes.

Chaque generateur dessine un petit QPixmap tuilable avec QPainter. Le moteur
3D (`engine3d.py`) applique ensuite ce motif sur les faces avec une mise a
l'echelle reelle (en metres), puis une teinte d'eclairage par-dessus.
"""

from __future__ import annotations

import random

from PySide6.QtCore import QPointF, QRectF, Qt
from PySide6.QtGui import QColor, QLinearGradient, QPainter, QPixmap


def _clamp(v: int) -> int:
    return max(0, min(255, v))


def _varied(color: QColor, delta: int, rnd: random.Random) -> QColor:
    d = rnd.randint(-delta, delta)
    return QColor(_clamp(color.red() + d), _clamp(color.green() + d), _clamp(color.blue() + d))


def _brick_pixmap(base: QColor) -> QPixmap:
    brick_w, brick_h, gap = 34, 15, 4
    cols, rows = 4, 4
    w = cols * (brick_w + gap)
    h = rows * (brick_h + gap)
    pm = QPixmap(w, h)
    mortar = QColor(min(255, base.red() + 55), min(255, base.green() + 45), min(255, base.blue() + 35)).lighter(150)
    pm.fill(mortar)
    painter = QPainter(pm)
    painter.setRenderHint(QPainter.Antialiasing, False)
    rnd = random.Random(1234)
    painter.setPen(Qt.NoPen)
    for row in range(-1, rows + 1):
        y = row * (brick_h + gap)
        offset = (brick_w + gap) // 2 if row % 2 else 0
        for col in range(-1, cols + 1):
            x = col * (brick_w + gap) - offset
            brick_color = _varied(base, 16, rnd)
            painter.setBrush(brick_color)
            painter.drawRect(x, y, brick_w, brick_h)
            painter.setBrush(brick_color.lighter(128))
            painter.drawRect(x, y, brick_w, 2)
            painter.setBrush(brick_color.lighter(114))
            painter.drawRect(x, y, 2, brick_h)
            painter.setBrush(brick_color.darker(122))
            painter.drawRect(x, y + brick_h - 2, brick_w, 2)
            painter.setBrush(brick_color.darker(112))
            painter.drawRect(x + brick_w - 2, y, 2, brick_h)
    painter.end()
    return pm


def _stucco_pixmap(base: QColor) -> QPixmap:
    w = h = 96
    pm = QPixmap(w, h)
    pm.fill(base)
    painter = QPainter(pm)
    painter.setRenderHint(QPainter.Antialiasing, True)
    rnd = random.Random(77)
    painter.setPen(Qt.NoPen)
    for _ in range(420):
        x = rnd.uniform(0, w)
        y = rnd.uniform(0, h)
        r = rnd.uniform(0.5, 1.7)
        shade = rnd.randint(-20, 16)
        c = QColor(_clamp(base.red() + shade), _clamp(base.green() + shade), _clamp(base.blue() + shade))
        c.setAlpha(rnd.randint(45, 120))
        painter.setBrush(c)
        painter.drawEllipse(QPointF(x, y), r, r)
    pen_color = QColor(255, 255, 255, 18)
    painter.setPen(pen_color)
    for i in range(6):
        y = i * (h / 6) + rnd.uniform(-4, 4)
        painter.drawLine(QPointF(0, y), QPointF(w, y + rnd.uniform(-6, 6)))
    painter.end()
    return pm


def _concrete_pixmap(base: QColor) -> QPixmap:
    w = h = 100
    pm = QPixmap(w, h)
    pm.fill(base)
    painter = QPainter(pm)
    painter.setRenderHint(QPainter.Antialiasing, True)
    rnd = random.Random(99)
    painter.setPen(Qt.NoPen)
    for _ in range(240):
        x = rnd.uniform(0, w)
        y = rnd.uniform(0, h)
        r = rnd.uniform(0.6, 2.4)
        shade = rnd.randint(-24, 18)
        c = QColor(_clamp(base.red() + shade), _clamp(base.green() + shade), _clamp(base.blue() + shade))
        c.setAlpha(rnd.randint(35, 100))
        painter.setBrush(c)
        painter.drawEllipse(QPointF(x, y), r, r)
    dark = base.darker(118)
    painter.setPen(QColor(dark.red(), dark.green(), dark.blue(), 90))
    for gx in (0, 50, 100):
        painter.drawLine(gx, 0, gx, h)
    for gy in (0, 33, 66, 100):
        painter.drawLine(0, gy, w, gy)
    painter.end()
    return pm


def _wood_pixmap(base: QColor) -> QPixmap:
    w, h = 120, 120
    plank_w = 24
    pm = QPixmap(w, h)
    pm.fill(base)
    painter = QPainter(pm)
    painter.setRenderHint(QPainter.Antialiasing, True)
    rnd = random.Random(55)
    for px in range(0, w, plank_w):
        plank_tint = _varied(base, 10, rnd)
        painter.fillRect(QRectF(px, 0, plank_w, h), plank_tint)
        for _ in range(5):
            y0 = rnd.uniform(0, h)
            amp = rnd.uniform(2, 5)
            grain = QColor(plank_tint.darker(114))
            grain.setAlpha(70)
            painter.setPen(grain)
            prev = QPointF(px, y0)
            for step in range(1, 7):
                x = px + step * (plank_w / 6)
                y = y0 + amp * (0.5 - rnd.random())
                painter.drawLine(prev, QPointF(x, y))
                prev = QPointF(x, y)
        seam = QColor(0, 0, 0, 60)
        painter.setPen(seam)
        painter.drawLine(px, 0, px, h)
    painter.end()
    return pm


def _metal_pixmap(base: QColor) -> QPixmap:
    w, h = 84, 48
    pm = QPixmap(w, h)
    painter = QPainter(pm)
    painter.setRenderHint(QPainter.Antialiasing, False)
    band = 14
    for x in range(0, w, band):
        grad = QLinearGradient(x, 0, x + band, 0)
        grad.setColorAt(0.0, base.darker(165))
        grad.setColorAt(0.42, base.lighter(112))
        grad.setColorAt(0.55, base.lighter(185))
        grad.setColorAt(0.7, base.lighter(112))
        grad.setColorAt(1.0, base.darker(165))
        painter.fillRect(QRectF(x, 0, band, h), grad)
    painter.setPen(QColor(0, 0, 0, 35))
    for y in range(6, h, 9):
        painter.drawLine(0, y, w, y)
    painter.end()
    return pm


def _insulation_pixmap(base: QColor) -> QPixmap:
    w = h = 88
    pm = QPixmap(w, h)
    pm.fill(base)
    painter = QPainter(pm)
    painter.setRenderHint(QPainter.Antialiasing, True)
    rnd = random.Random(21)
    for _ in range(90):
        x = rnd.uniform(0, w)
        y = rnd.uniform(0, h)
        length = rnd.uniform(6, 16)
        angle = rnd.choice([0.5, -0.5]) + rnd.uniform(-0.15, 0.15)
        dx, dy = length * angle, length
        c = _varied(base, 22, rnd)
        c.setAlpha(rnd.randint(60, 140))
        painter.setPen(c)
        painter.drawLine(QPointF(x, y), QPointF(x + dx, y + dy))
    painter.end()
    return pm


def _tile_pixmap(base: QColor) -> QPixmap:
    w = h = 80
    tile = 38
    pm = QPixmap(w, h)
    grout = QColor(220, 220, 218)
    pm.fill(grout)
    painter = QPainter(pm)
    painter.setRenderHint(QPainter.Antialiasing, False)
    rnd = random.Random(3)
    for y in range(0, h, tile + 2):
        for x in range(0, w, tile + 2):
            c = _varied(base, 8, rnd)
            grad = QLinearGradient(x, y, x + tile, y + tile)
            grad.setColorAt(0.0, c.lighter(112))
            grad.setColorAt(1.0, c.darker(106))
            painter.fillRect(QRectF(x, y, tile, tile), grad)
    painter.end()
    return pm


_GENERATORS = {
    "brick": _brick_pixmap,
    "stucco": _stucco_pixmap,
    "concrete": _concrete_pixmap,
    "wood": _wood_pixmap,
    "metal": _metal_pixmap,
    "insulation": _insulation_pixmap,
    "tile": _tile_pixmap,
}

TILE_SIZE_M = {
    "brick": (0.45, 0.28),
    "stucco": (0.5, 0.5),
    "concrete": (0.6, 0.6),
    "wood": (0.55, 0.55),
    "metal": (0.75, 0.75),
    "insulation": (0.4, 0.4),
    "tile": (0.35, 0.35),
}

_CACHE: dict[tuple[str, str], QPixmap] = {}


def texture_kind_for_material(nom: str) -> str:
    n = (nom or "").lower()
    if any(k in n for k in ("brique", "brick")):
        return "brick"
    if any(k in n for k in ("béton", "beton", "parpaing", "agglo", "dalle")):
        return "concrete"
    if any(k in n for k in ("bois", "wood", "parquet", "bambou")):
        return "wood"
    if any(k in n for k in ("isolant", "laine", "polystyrene", "polystyrène", "pse", "mousse", "fibre")):
        return "insulation"
    if any(k in n for k in ("tôle", "tole", "acier", "zinc", "métal", "metal", "aluminium", "bac")):
        return "metal"
    if any(k in n for k in ("carrelage", "céramique", "ceramique", "faience", "faïence")):
        return "tile"
    if any(k in n for k in ("enduit", "plâtre", "platre", "placo", "crépi", "crepi", "peinture", "mortier", "ciment")):
        return "stucco"
    return "default"


def get_texture(kind: str, color: QColor) -> QPixmap | None:
    if kind == "default" or kind not in _GENERATORS:
        return None
    key = (kind, color.name())
    cached = _CACHE.get(key)
    if cached is None:
        cached = _GENERATORS[kind](color)
        _CACHE[key] = cached
    return cached


def texture_for_material(nom: str, color: QColor):
    """Renvoie (pixmap|None, tile_size_m) pour un materiau donne par son nom."""
    kind = texture_kind_for_material(nom)
    pixmap = get_texture(kind, color)
    return pixmap, TILE_SIZE_M.get(kind, (0.45, 0.45))
