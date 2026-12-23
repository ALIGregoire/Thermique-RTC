"""Constantes partagées par l'interface : localités/zones climatiques,
libellés des pages, motifs de couches, palette de couleurs, couleurs de
statut, icônes de catégories de matériaux."""

from PySide6.QtCore import Qt

LOCALITES = {
    "Maritime": (
        "Lome", "Aneho", "Tsevie", "Vogan", "Agoè-Nyivé", 
        "Kévé", "Tabligbo", "Afagnagan"
    ),
    "Plateaux": (
        "Atakpame", "Kpalime", "Badou", "Notsè", "Amlamé", 
        "Agou-Gadzépé", "Kougnohou", "Danyi-Apéyémé", "Elavagnon", 
        "Adéta", "Tohoun", "Kpessi"
    ),
    "Centrale": (
        "Sokode", "Tchamba", "Sotouboua", "Blitta", "Djarkpanga"
    ),
    "Kara": (
        "Kara", "Bassar", "Niamtougou", "Pagouda", 
        "Bafilo", "Guérin-Kouka", "Kandé"
    ),
    "Savane": (
        "Dapaong", "Mango", "Cinkasse", "Tandjouare", 
        "Mandouri", "Gando", "Naki-Est"
    ),
}

ZONE_PAR_REGION = {
    "Maritime": "Zone_1",
    "Plateaux": "Zone_2",
    "Centrale": "Zone_3",
    "Kara": "Zone_4",
    "Savane": "Zone_5",
}

PAGE_TITLES = [
    "Introduction",
    "Données générales",
    "Données du projet",
    "Toitures",
    "Murs extérieurs",
    "Planchers sur sol plein",
    "Planchers sur pilotis",
    "Baies vitrées",
    "Vue 3D",
    "Approche performantielle",
    "Fiche technique",
]

MAIN_PAGE_START = 2
REPORT_PAGE_INDEX = len(PAGE_TITLES) - 1
ELEMENT_PAGE_INDICES = {
    PAGE_TITLES.index("Toitures"),
    PAGE_TITLES.index("Murs extérieurs"),
    PAGE_TITLES.index("Planchers sur sol plein"),
    PAGE_TITLES.index("Planchers sur pilotis"),
    PAGE_TITLES.index("Baies vitrées"),
}


MOTIFS_DISPONIBLES = [
    "uni",
    "hachures",
    "hachures inversées",
    "quadrillage",
    "points",
    "briques",
    "cercles",
    "chevrons",
]

REQUIS_SUFFIXE = " *"


MOTIFS_BRUSH_STYLE = {
    "uni": Qt.SolidPattern,
    "hachures": Qt.FDiagPattern,
    "hachures inversées": Qt.BDiagPattern,
    "quadrillage": Qt.CrossPattern,
    "points": Qt.Dense4Pattern,
}


COLOR_SUCCESS = "#15803d"
COLOR_ERROR = "#b91c1c"
COLOR_NEUTRAL = "#334155"
COLOR_WHITE = "#ffffff"

ICONES_CATEGORIES = {
    "Beton et maconnerie": "fa5s.cubes",
    "Isolants thermiques": "fa5s.snowflake",
    "Enduits et finitions": "fa5s.paint-roller",
    "Bois et dérivés": "fa5s.tree",
    "Couvertures légères": "fa5s.home",
    "Autres": "fa5s.layer-group",
}


PALETTE_COULEURS_COUCHES = [
    "#9fb7c9", "#f97316", "#22c55e", "#a855f7", "#ef4444",
    "#0ea5e9", "#eab308", "#14b8a6", "#ec4899", "#84cc16",
    "#6366f1", "#f59e0b",
]

