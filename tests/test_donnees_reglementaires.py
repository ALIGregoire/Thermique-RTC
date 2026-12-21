import json
import unittest
from pathlib import Path

from service.reglementation_togo import SEUILS_ENVELOPPE


class TestDonneesReglementaires(unittest.TestCase):
    def test_fichiers_json_valides(self):
        for chemin in (
            Path("data/reglementation_togo.json"),
            Path("data/rtc.json"),
            Path("data/materiaux.json"),
        ):
            with self.subTest(fichier=str(chemin)):
                self.assertTrue(chemin.exists())
                with chemin.open(encoding="utf-8") as fichier:
                    json.load(fichier)

    def test_seuils_json_identiques_au_moteur(self):
        with Path("data/reglementation_togo.json").open(encoding="utf-8") as fichier:
            donnees = json.load(fichier)
        seuils = donnees["prescriptive_envelope"]["values"]
        self.assertEqual(set(seuils), set(SEUILS_ENVELOPPE))
        for zone, valeurs in SEUILS_ENVELOPPE.items():
            self.assertEqual(seuils[zone]["roof_u_max"], valeurs["u_toiture_max"])
            self.assertEqual(seuils[zone]["external_wall_u_max"], valeurs["u_mur_max"])
            self.assertEqual(seuils[zone]["solar_factor_max"], valeurs["fs_max"])
            self.assertEqual(seuils[zone]["rom_average_max"], valeurs["rom_moyen_max"])

    def test_catalogue_sans_materiau_amiante(self):
        with Path("data/materiaux.json").open(encoding="utf-8") as fichier:
            donnees = json.load(fichier)
        noms = [
            element.get("nom", "")
            for categorie in donnees["materiaux"]
            for element in categorie["items"]
        ]
        self.assertFalse(any("amiante" in nom.lower() or "asbestos" in nom.lower() for nom in noms))

    def test_ancien_fichier_rtc_sans_seuils_marocains(self):
        with Path("data/rtc.json").open(encoding="utf-8") as fichier:
            donnees = json.load(fichier)
        self.assertNotIn("seuils", donnees)
        self.assertIn("ANCIEN_FICHIER", donnees["_statut_referentiel"])


if __name__ == "__main__":
    unittest.main()
