from dataclasses import dataclass

try:
    from .materiau import Materiau
except ImportError:
    from materiau import Materiau


@dataclass
# Décrit une couche de matériau utilisée dans une paroi.
class Couche:
    id: int | None
    ordre: int
    epaisseur: float
    materiau: Materiau
    couleur: str = "#9fb7c9"
    motif: str = "uni"

    @property
    def resistance(self) -> float:
        # R = épaisseur / conductivité thermique.
        if self.materiau._lambda <= 0:
            raise ValueError(f"Lambda n'est pas valide pour le materiau '{self.materiau.nom}'")
        return self.epaisseur / self.materiau._lambda
