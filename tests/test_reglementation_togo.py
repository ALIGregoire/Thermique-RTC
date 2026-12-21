import unittest

from service.reglementation_togo import (
    SEUILS_ENVELOPPE,
    SEUILS_COMPROMIS,
    coefficient_masque_architectural,
    coefficient_u_paroi,
    calculer_dpe,
    calculer_eer,
    calculer_fp,
    calculer_rom,
    calculer_rom_equivalent,
    calculer_u_equivalent,
    calculer_u_fenetre_avec_cadre,
    calculer_u_fenetre_avec_occultations,
    seuil_eer,
    seuil_vitrage_nu,
    seuils_zone,
    verifier_domaine_application,
    verifier_dpe,
    verifier_renouvelable,
    verifier_materiau_autorise,
)


class TestReferentielTogo(unittest.TestCase):
    def test_sept_zones_climatiques_presentes(self):
        self.assertEqual(set(SEUILS_ENVELOPPE), {"0A", "1A", "2A", "3A", "0B", "1B", "2B"})

    def test_seuils_zone_0a(self):
        s = seuils_zone("0A")
        self.assertEqual(s["u_toiture_max"], 1.1)
        self.assertEqual(s["u_mur_max"], 1.1)
        self.assertEqual(s["rom_moyen_max"], 19.0)
        self.assertEqual(s["rom_sud_est_ouest_max"], 25.0)

    def test_seuils_zone_1a(self):
        s = seuils_zone("1A")
        self.assertEqual(s["u_toiture_max"], 1.1)
        self.assertEqual(s["u_mur_max"], 1.8)

    def test_seuils_zone_b(self):
        self.assertEqual(seuils_zone("0B")["u_toiture_max"], 0.8)
        self.assertEqual(seuils_zone("1B")["u_mur_max"], 1.1)
        self.assertEqual(seuils_zone("2B")["u_vitrage_double_max"], 6.2)

    def test_zone_inconnue_refusee(self):
        with self.assertRaises(ValueError):
            seuils_zone("Zone_1")

    def test_coefficient_u_selon_formule_guide(self):
        self.assertAlmostEqual(coefficient_u_paroi([0.5, 1.0, 0.5]), 0.5)

    def test_coefficient_u_refuse_resistance_nulle(self):
        with self.assertRaises(ValueError):
            coefficient_u_paroi([0, 0])

    def test_rom_facade(self):
        self.assertAlmostEqual(calculer_rom(20, 100), 20.0)

    def test_rom_surface_ouverture_superieure_refusee(self):
        with self.assertRaises(ValueError):
            calculer_rom(101, 100)

    def test_u_equivalent_pondere(self):
        valeur = calculer_u_equivalent([
            {"aire": 10, "u": 1.0},
            {"aire": 30, "u": 2.0},
        ])
        self.assertAlmostEqual(valeur, 1.75)

    def test_fp_porte_a_faux(self):
        self.assertAlmostEqual(calculer_fp(0.5, 2.0, 0.0, 0.0), 0.25)

    def test_fma_porte_a_faux_orientation(self):
        self.assertEqual(coefficient_masque_architectural(0.1, "Nord"), 0.70)
        self.assertEqual(coefficient_masque_architectural(0.1, "Est"), 0.95)
        self.assertEqual(coefficient_masque_architectural(0.1, "Sud"), 0.90)

    def test_fma_store(self):
        self.assertEqual(coefficient_masque_architectural(0.0, "Ouest", "store"), 0.85)

    def test_fma_orientations_composees(self):
        self.assertEqual(coefficient_masque_architectural(0.1, "Nord-Est"), 0.70)
        self.assertEqual(coefficient_masque_architectural(0.1, "Sud-Ouest"), 0.90)

    def test_correction_u_fenetre_tableau_8(self):
        valeur = calculer_u_fenetre_avec_cadre(
            2.0, "double", "Aluminium avec rupture de pont thermique"
        )
        self.assertAlmostEqual(valeur, 2.376)

    def test_correction_u_fenetre_inconnue_refusee(self):
        with self.assertRaises(ValueError):
            calculer_u_fenetre_avec_cadre(2.0, "double", "Bois")

    def test_resistance_voilage_et_rideau(self):
        valeur = calculer_u_fenetre_avec_occultations(2.0, voilage=True, rideau=True)
        self.assertAlmostEqual(valeur, 1 / (0.5 + 0.025 + 0.030))

    def test_fma_intervalle_ambigu_refuse(self):
        with self.assertRaises(ValueError):
            coefficient_masque_architectural(0.5, "Sud")

    def test_rom_equivalent_fenetre(self):
        valeur = calculer_rom_equivalent(
            [{"aire": 10, "fs": 0.5, "fma": 0.8}],
            aire_facades_verticales=100,
        )
        self.assertAlmostEqual(valeur, 4.0)

    def test_rom_equivalent_lucarne(self):
        valeur = calculer_rom_equivalent(
            [{"aire": 10, "fs": 0.5, "fma": 1.0}],
            aire_facades_verticales=100,
            lucarnes=[{"aire": 2, "fs": 0.5}],
            aire_toiture=50,
        )
        self.assertAlmostEqual(valeur, 9.0)

    def test_eer_calcul(self):
        self.assertAlmostEqual(calculer_eer(7.1, 2.0), 3.55)

    def test_eer_seuils_split_frontieres(self):
        self.assertEqual(seuil_eer("split", 4.49), 2.7)
        self.assertEqual(seuil_eer("split", 4.5), 2.8)
        self.assertEqual(seuil_eer("split", 7.1), 2.9)

    def test_eer_autres_systemes(self):
        self.assertEqual(seuil_eer("fenetre"), 2.7)
        self.assertEqual(seuil_eer("armoire"), 2.8)
        self.assertEqual(seuil_eer("centrale"), 2.7)

    def test_dpe(self):
        self.assertAlmostEqual(calculer_dpe(900, 100), 9.0)
        self.assertEqual(verifier_dpe("chambres", 6.0), (6.0, True))
        self.assertEqual(verifier_dpe("chambres", 6.1), (6.0, False))

    def test_dpe_categories_a_nombre(self):
        self.assertEqual(verifier_dpe("hebergement_plus_3_personnes", 7.1, 4), (7.1, True))
        self.assertEqual(verifier_dpe("wc_plusieurs_unites", 6.0, 2), (6.0, True))

    def test_renouvelables_eau_chaude(self):
        self.assertEqual(verifier_renouvelable(10, "eau_chaude_sanitaire"), (10.0, True))
        self.assertEqual(verifier_renouvelable(9.9, "eau_chaude_sanitaire"), (10.0, False))

    def test_renouvelables_electricite_batiments_cibles(self):
        self.assertEqual(verifier_renouvelable(5, "electricite", "universites"), (5.0, True))
        with self.assertRaises(ValueError):
            verifier_renouvelable(10, "electricite", "residentiel")

    def test_tableau_4_vitrage_nu(self):
        self.assertEqual(seuil_vitrage_nu("simple", "bois", None, "verticale"), 5.0)
        self.assertEqual(seuil_vitrage_nu("double", "metal", 8, "verticale"), 3.9)
        self.assertEqual(seuil_vitrage_nu("double_fenetre", "bois", 35, "horizontale"), 2.7)

    def test_scope_residentiel(self):
        self.assertEqual(verifier_domaine_application(100, "residentiel", "neuf")[0], True)
        self.assertEqual(verifier_domaine_application(99.9, "residentiel", "neuf")[0], False)

    def test_scope_non_residentiel(self):
        self.assertEqual(verifier_domaine_application(500, "commercial", "renovation_majeure", modification_thermique_pct=10)[0], True)
        self.assertEqual(verifier_domaine_application(499.9, "public", "neuf")[0], False)

    def test_scope_exemption(self):
        inclus, message = verifier_domaine_application(800, "public", "neuf", "patrimoine")
        self.assertFalse(inclus)
        self.assertIn("Exception", message)

    def test_materiau_amiante_interdit(self):
        with self.assertRaises(ValueError):
            verifier_materiau_autorise("Tôle ondulée en amiante-ciment")

    def test_materiau_sans_amiante_accepte(self):
        verifier_materiau_autorise("Brique de terre cuite")

    def test_scope_renovation_majeure_moins_de_dix_pourcent(self):
        inclus, message = verifier_domaine_application(
            800, "public", "renovation_majeure", modification_thermique_pct=9.9
        )
        self.assertFalse(inclus)
        self.assertIn("10 %", message)

    def test_scope_renovation_majeure_pourcentage_manquant(self):
        inclus, message = verifier_domaine_application(800, "public", "renovation_majeure")
        self.assertFalse(inclus)
        self.assertIn("Précisez", message)


if __name__ == "__main__":
    unittest.main()
