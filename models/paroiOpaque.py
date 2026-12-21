from dataclasses import dataclass, field

try:
    from .couche import Couche
except ImportError:
    from couche import Couche


@dataclass
# Regroupe les couches d'une paroi et calcule ses valeurs thermiques.
class ParoiOpaque:
    id: int | None
    reference: str
    couches: list[Couche] = field(default_factory = list)
    estConforme: bool = False
    coefficientEchangeInterieur: float | None = None
    coefficientEchangeExterieur: float | None = None

    @property
    def resistance_totale(self) -> float:
        # La résistance totale est la somme des résistances des couches.
        if not self.couches:
            return 0.0
        return sum(c.resistance for c in self.couches)
    
    @property
    def coefficient(self) -> float:
        if self.resistance_totale <= 0:
            raise ValueError(f"Impossible de calculer le coefficientcar ce paroie n'a aps de couche")
        return 1/self.resistance_totale

    def ajouter_couche(self, couche: Couche) -> None:
        self.couches.append(couche)


