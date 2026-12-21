from dataclasses import dataclass

try:
    from .paroiOpaque import ParoiOpaque
except ImportError:
    from paroiOpaque import ParoiOpaque

@dataclass
class Toiture(ParoiOpaque):
    """Element horizontal de l'enveloppe (paroi horizontale)."""
    HORIZONTAL = True
