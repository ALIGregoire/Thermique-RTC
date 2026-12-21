from dataclasses import dataclass, field

try:
    from .maitreOuvrage import MaitreOuvrage
    from .signataire import Signataire
    from .baieVitree import BaieVitree
    from .mur import Mur
    from .plancher import Plancher
    from .toiture import Toiture
except ImportError:
    from maitreOuvrage import MaitreOuvrage
    from signataire import Signataire
    from baieVitree import BaieVitree
    from mur import Mur
    from plancher import Plancher
    from toiture import Toiture


@dataclass
# Rassemble les informations du projet et les éléments de son enveloppe.
class Ouvrage:
    id: int | None = None
    intitule: str = ""
    adresse: str = ""
    emplacement: str = ""
    zoneClimatique: str = ""
    usageBatiment: str = ""
    tgbv: float = 0.0  # Champ historique conservé pour lire les anciens projets; non utilisé par le référentiel togolais.
    maitreOuvrage: MaitreOuvrage = field(default_factory=lambda: MaitreOuvrage(None, "", "", "", "", ""))
    signataire: Signataire = field(default_factory=lambda: Signataire(None, "", "", "", "", ""))
    mur: list[Mur] = field(default_factory=list)
    plancherPilotis: list[Plancher] = field(default_factory=list)
    plancher: list[Plancher] = field(default_factory=list)
    toiture: list[Toiture] = field(default_factory=list)
    baie: list[BaieVitree] = field(default_factory=list)
