import json
import unittest
from pathlib import Path

from service.calculs import tranche_tgbv


class TestDonneesRTCMDOrigine(unittest.TestCase):
    def setUp(self):
        self.path = Path("data/rtc.json")
        with self.path.open(encoding="utf-8") as fichier:
            self.data = json.load(fichier)

    def test_fichier_json_valide_et_source_documentee(self):
        self.assertIn("RTCM", self.data["_avertissement"])
        self.assertIn("ADEREE", self.data["_avertissement"])
        self.assertIn("coefficients_echange_superficiel", self.data)

    def test_zones_et_usages_attendus(self):
        self.assertEqual(
            set(self.data["seuils"]["residentiel"]),
            {"Zone_1", "Zone_2", "Zone_3", "Zone_4", "Zone_5"},
        )
        self.assertEqual(
            set(self.data["seuils"]["tertiaire"]),
            {"Zone_1", "Zone_2", "Zone_3", "Zone_4", "Zone_5"},
        )

    def test_toutes_les_tranches_tgbv_sont_presentes(self):
        tranches = {"<=15", "16-25", "26-35", "36-45"}
        criteres = {
            "u_toiture_max", "u_mur_max", "u_vitrage_max",
            "r_plancher_min", "fs_nord_max", "fs_autres_max",
        }
        for usage, zones in self.data["seuils"].items():
            for zone, valeurs in zones.items():
                with self.subTest(usage=usage, zone=zone):
                    self.assertEqual(set(valeurs), tranches)
                    for tranche, seuils in valeurs.items():
                        self.assertTrue(criteres.issubset(seuils))
                        self.assertTrue(
                            all(v is None or isinstance(v, (int, float)) for v in seuils.values())
                        )

    def test_coefficients_superficiels_positifs(self):
        coeffs = self.data["coefficients_echange_superficiel"]
        for orientation in ("paroi_verticale", "paroi_horizontale"):
            self.assertGreater(coeffs[orientation]["h_interieur"], 0)
            self.assertGreater(coeffs[orientation]["h_exterieur"], 0)

    def test_tranches_tgbv_et_limite(self):
        self.assertEqual(tranche_tgbv(15), "<=15")
        self.assertEqual(tranche_tgbv(15.1), "16-25")
        self.assertEqual(tranche_tgbv(25), "16-25")
        self.assertEqual(tranche_tgbv(35), "26-35")
        self.assertEqual(tranche_tgbv(45), "36-45")
        with self.assertRaises(ValueError):
            tranche_tgbv(45.1)


if __name__ == "__main__":
    unittest.main()
