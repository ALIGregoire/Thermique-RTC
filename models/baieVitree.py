from dataclasses import dataclass


@dataclass
# Regroupe les dimensions, les composants thermiques et la protection solaire d'une baie.
class BaieVitree:
    id: int | None
    reference: str                
    orientation: str                

    largeur: float = 0.0
    hauteur: float = 0.0
    largeurCadre: float = 0.0

    typeVitrage: str = ""
    coefficientVitrage: float = 0.0
    facteurSolaireVitrage: float = 0.0
    psiVitrage: float = 0.0


    typeCadre: str = ""
    coefficientCadre: float = 0.0


    coefficient: float = 0.0


    protection: dict | None = None

    estConforme: bool = False


    @property
    def surface(self) -> float:
        """Surface totale de la baie."""
        return max(self.largeur, 0.0) * max(self.hauteur, 0.0)

    @property
    def surfaceVitrage(self) -> float:
        """Surface vitrée Ag (m2) : surface totale diminuée du cadre présent
        sur tout le pourtour de la baie."""
        largeur_vitree = max(self.largeur - 2 * self.largeurCadre, 0.0)
        hauteur_vitree = max(self.hauteur - 2 * self.largeurCadre, 0.0)
        return largeur_vitree * hauteur_vitree

    @property
    def surfaceCadre(self) -> float:
        """Surface de cadre Af (m2)."""
        return max(self.surface - self.surfaceVitrage, 0.0)

    @property
    def perimetreVitrage(self) -> float:
        """Périmètre du vitrage lg (m), utilisé avec psi pour le calcul
        du Uw."""
        largeur_vitree = max(self.largeur - 2 * self.largeurCadre, 0.0)
        hauteur_vitree = max(self.hauteur - 2 * self.largeurCadre, 0.0)
        return 2 * (largeur_vitree + hauteur_vitree)

    @property
    def uwCalcule(self) -> float | None:
        """Coefficient thermique de la baie (Uw), calculé automatiquement
        après saisie : c'est cette valeur qui est affichée et utilisée pour
        la vérification de conformité, jamais une valeur théorique saisie."""
        # Uw combine les surfaces vitrées et le pont thermique du cadre.
        surface_totale = self.surfaceVitrage + self.surfaceCadre
        if surface_totale <= 0:
            return None
        return (
            self.surfaceVitrage * self.coefficientVitrage
            + self.surfaceCadre * self.coefficientCadre
            + self.perimetreVitrage * self.psiVitrage
        ) / surface_totale

    @property
    def facteurReductionProtection(self) -> float:
        """Estimation géométrique indicative (0 à 1) de la réduction solaire.
        Cette heuristique n’est pas un coefficient réglementaire certifié."""
        if not self.protection or self.hauteur <= 0:
            return 1.0
        profondeur = float(self.protection.get("profondeur", 0.0) or 0.0)
        if profondeur <= 0:
            return 1.0
        type_protection = self.protection.get("type", "")
        poids = {"Débord horizontal": 1.0, "Côtés latéraux": 0.6, "Débord et côtés": 1.3}.get(type_protection, 1.0)
        reduction = min(0.75, poids * (profondeur / self.hauteur))
        return round(max(0.25, 1 - reduction), 3)

    @property
    def facteurSolaire(self) -> float:
        """Facteur solaire final (g) de la baie : c'est directement le
        facteur solaire du vitrage (aucun recalcul géométrique), réduit
        uniquement si une protection solaire est présente."""
        return round(self.facteurSolaireVitrage * self.facteurReductionProtection, 3)
