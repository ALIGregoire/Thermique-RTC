import unittest

from models.baieVitree import BaieVitree


class TestBaieVitreeRTCMReference(unittest.TestCase):
    def test_uw_combine_vitrage_cadre_et_pont_thermique(self):
        baie = BaieVitree(
            id=1,
            reference="F-01",
            orientation="Sud",
            largeur=2.0,
            hauteur=1.5,
            largeurCadre=0.05,
            coefficientVitrage=2.5,
            facteurSolaireVitrage=0.70,
            psiVitrage=0.04,
            coefficientCadre=1.8,
        )
        attendu = (
            baie.surfaceVitrage * baie.coefficientVitrage
            + baie.surfaceCadre * baie.coefficientCadre
            + baie.perimetreVitrage * baie.psiVitrage
        ) / baie.surface
        self.assertAlmostEqual(baie.uwCalcule, attendu, places=6)

    def test_protection_solaire_estimee_sans_modifier_le_g_vitrage(self):
        baie = BaieVitree(
            id=1,
            reference="F-02",
            orientation="Sud",
            largeur=1.2,
            hauteur=1.5,
            facteurSolaireVitrage=0.70,
            protection={"type": "Débord horizontal", "profondeur": 0.30},
        )
        self.assertAlmostEqual(baie.facteurReductionProtection, 0.80)
        self.assertAlmostEqual(baie.facteurSolaire, 0.56)
        self.assertAlmostEqual(baie.facteurSolaireVitrage, 0.70)

    def test_absence_de_protection(self):
        baie = BaieVitree(
            id=1,
            reference="F-03",
            orientation="Nord",
            facteurSolaireVitrage=0.65,
        )
        self.assertEqual(baie.facteurReductionProtection, 1.0)
        self.assertAlmostEqual(baie.facteurSolaire, 0.65)

    def test_reduction_bornee(self):
        baie = BaieVitree(
            id=1,
            reference="F-04",
            orientation="Ouest",
            hauteur=1.0,
            facteurSolaireVitrage=0.80,
            protection={"type": "Débord et côtés", "profondeur": 2.0},
        )
        self.assertEqual(baie.facteurReductionProtection, 0.25)
        self.assertAlmostEqual(baie.facteurSolaire, 0.20)


if __name__ == "__main__":
    unittest.main()
