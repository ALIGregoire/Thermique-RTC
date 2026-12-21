from dataclasses import dataclass


@dataclass(init=False)
# Conserve les propriétés thermiques d'un matériau de construction.
class Materiau:
    id: int | None = None
    nom: str = ""
    _lambda: float = 0.0
    masseVolumique: float = 0.0
    chaleurSpecifique: float = 0.0

    def __init__(
        self,
        id: int | None = None,
        nom: str = "",
        _lambda: float | None = None,
        masseVolumique: float = 0.0,
        chaleurSpecifique: float | None = None,
        lambda_: float | None = None,
        chaleur_specifique: float | None = None,
        masse_volumique: float | None = None,
        densite: float | None = None,
    ) -> None:
        # Accepte aussi les anciens noms de champs pour garder la compatibilité.
        self.id = id
        self.nom = nom
        self._lambda = _lambda if _lambda is not None else (lambda_ or 0.0)
    
        if masseVolumique:
            self.masseVolumique = masseVolumique
        elif masse_volumique is not None:
            self.masseVolumique = masse_volumique
        elif densite is not None:
            self.masseVolumique = densite
        else:
            self.masseVolumique = 0.0
        self.chaleurSpecifique = (
            chaleurSpecifique
            if chaleurSpecifique is not None
            else (chaleur_specifique or 0.0)
        )

    @property
    def densite(self) -> float:
        return self.masseVolumique

    @densite.setter
    def densite(self, valeur: float) -> None:
        self.masseVolumique = valeur

