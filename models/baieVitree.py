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
        """Uw estimé selon le tableau 8 UEMOA à partir du Ug et du cadre."""
        from service.reglementation_togo import calculer_u_fenetre_avec_cadre

        try:
            return calculer_u_fenetre_avec_cadre(
                self.coefficientVitrage, self.typeVitrage, self.typeCadre
            )
        except ValueError:
            # Pour les cadres non couverts par le tableau 8, Uw doit venir du fabricant.
            return None

    @property
    def facteurProjection(self) -> float | None:
        """Facteur FP officiel pour un porte-à-faux horizontal."""
        if not self.protection or self.hauteur <= 0:
            return None
        if self.protection.get("type") not in {"Débord horizontal", "Débord et côtés"}:
            return None
        from service.reglementation_togo import calculer_fp
        return calculer_fp(
            self.protection.get("profondeur", 0.0),
            self.hauteur,
            self.protection.get("distance", 0.0),
            self.protection.get("retrait", 0.0),
        )

    @property
    def facteurReductionProtection(self) -> float:
        """Fma du tableau 10 UEMOA; aucune réduction fictive n'est appliquée."""
        if not self.protection:
            return 1.0
        type_protection = self.protection.get("type", "")
        from service.reglementation_togo import coefficient_masque_architectural
        if type_protection == "Store":
            return coefficient_masque_architectural(0.0, self.orientation, "store")
        if type_protection in {"Débord horizontal", "Débord et côtés"}:
            fp = self.facteurProjection
            if fp is None:
                return 1.0
            return coefficient_masque_architectural(fp, self.orientation, "porte_a_faux")
        # Le guide ne fournit pas de Fma distinct pour les seuls retours latéraux.
        return 1.0

    @property
    def protectionQuantifiable(self) -> bool:
        """Indique si le type de protection est couvert par le tableau 10."""
        if not self.protection:
            return True
        return self.protection.get("type") in {"Store", "Débord horizontal"}
    @property
    def facteurMasqueArchitectural(self) -> float:
        """Coefficient Fma du tableau 10, utilisé pour le ROM-eq."""
        return self.facteurReductionProtection

    @property
    def facteurSolaire(self) -> float:
        """Facteur solaire g du vitrage, sans réduction par le masque architectural."""
        return round(self.facteurSolaireVitrage, 3)
