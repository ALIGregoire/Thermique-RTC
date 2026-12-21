import unittest

from models.baieVitree import BaieVitree


class TestBaieVitreeTogo(unittest.TestCase):
    def test_uw_tableau_8_et_g_sans_fma(self):
        baie = BaieVitree(
            id=None,
            reference="B1",
            orientation="Est",
            largeur=1.2,
            hauteur=2.0,
            typeVitrage="Double vitrage",
            coefficientVitrage=2.5,
            facteurSolaireVitrage=0.70,
            typeCadre="Aluminium avec rupture de pont thermique",
            protection={"type": "Débord horizontal", "profondeur": 0.5, "distance": 0.0, "retrait": 0.0},
        )
        self.assertAlmostEqual(baie.uwCalcule, 2.5 * 1.188)
        self.assertAlmostEqual(baie.facteurProjection, 0.25)
        self.assertAlmostEqual(baie.facteurMasqueArchitectural, 0.90)
        # Le Fma ne doit pas être multiplié dans le facteur solaire prescriptif.
        self.assertAlmostEqual(baie.facteurSolaire, 0.70)

    def test_store_utilise_tableau_10(self):
        baie = BaieVitree(
            id=None, reference="B2", orientation="Est",
            facteurSolaireVitrage=0.65,
            protection={"type": "Store"},
        )
        self.assertAlmostEqual(baie.facteurMasqueArchitectural, 0.85)
        self.assertAlmostEqual(baie.facteurSolaire, 0.65)

    def test_cadre_non_couvert_exige_uw_fabricant(self):
        baie = BaieVitree(
            id=None, reference="B3", orientation="Nord",
            typeVitrage="Double vitrage",
            coefficientVitrage=2.5,
            typeCadre="Bois",
        )
        self.assertIsNone(baie.uwCalcule)

    def test_retour_lateral_non_quantifiable(self):
        baie = BaieVitree(
            id=None, reference="B4", orientation="Sud",
            protection={"type": "Côtés latéraux", "profondeur": 0.3},
        )
        self.assertFalse(baie.protectionQuantifiable)
        self.assertEqual(baie.facteurMasqueArchitectural, 1.0)


if __name__ == "__main__":
    unittest.main()
