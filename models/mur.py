from dataclasses import dataclass

try:
    from .paroiOpaque import ParoiOpaque
except ImportError:
    from paroiOpaque import ParoiOpaque

@dataclass
class Mur(ParoiOpaque):
    """Element vertical de l'enveloppe (paroi verticale)."""
    HORIZONTAL = False
