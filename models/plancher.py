from dataclasses import dataclass

try:
    from .paroiOpaque import ParoiOpaque
except ImportError:
    from paroiOpaque import ParoiOpaque

@dataclass
class Plancher(ParoiOpaque):
    """Element horizontal de l'enveloppe : plancher sur sol plein ou plancher
    sur pilotis (paroi horizontale)."""
    HORIZONTAL = True

    @property
    def resistance(self) -> float:
        return self.resistance_totale
