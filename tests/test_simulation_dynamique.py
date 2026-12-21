import tempfile
import unittest
from pathlib import Path

from service.simulation_dynamique import (
    DonneeMeteoHoraire,
    ModeleThermique,
    charger_meteo_csv,
    comparer_au_batiment_reference,
    simuler_zone_horaire,
)


def modele(**overrides):
    valeurs = dict(
        aire_plancher_m2=100,
        volume_m3=300,
        transmission_w_k=120,
        renouvellement_air_vol_h=0.5,
        capacite_thermique_kwh_k=20,
        apports_internes_kw=0.5,
        aire_solaire_equivalente_m2=5,
        consigne_chauffage_c=20,
        consigne_refroidissement_c=26,
        cop_chauffage=1,
        cop_refroidissement=2.5,
    )
    valeurs.update(overrides)
    return ModeleThermique(**valeurs)


class TestSimulationDynamique(unittest.TestCase):
    def test_modele_refuse_capacite_nulle(self):
        with self.assertRaises(ValueError):
            simuler_zone_horaire(modele(capacite_thermique_kwh_k=0), [DonneeMeteoHoraire(30)])

    def test_modele_refuse_consigne_incoherente(self):
        with self.assertRaises(ValueError):
            simuler_zone_horaire(modele(consigne_chauffage_c=27), [DonneeMeteoHoraire(30)])

    def test_chauffage_est_comptabilise(self):
        result = simuler_zone_horaire(
            modele(apports_internes_kw=0, aire_solaire_equivalente_m2=0),
            [DonneeMeteoHoraire(-5)] * 24,
            temperature_initiale_c=20,
        )
        self.assertGreater(result.energie_chauffage_thermique_kwh, 0)

    def test_refroidissement_est_comptabilise(self):
        result = simuler_zone_horaire(
            modele(apports_internes_kw=2, aire_solaire_equivalente_m2=0),
            [DonneeMeteoHoraire(40)] * 24,
            temperature_initiale_c=26,
        )
        self.assertGreater(result.energie_refroidissement_thermique_kwh, 0)

    def test_meteo_csv_exige_une_annee_complete(self):
        with tempfile.TemporaryDirectory() as dossier:
            path = Path(dossier) / "meteo.csv"
            path.write_text("outdoor_temp_c,solar_w_m2\n" + "30,100\n" * 24, encoding="utf-8")
            with self.assertRaises(ValueError):
                charger_meteo_csv(path)

    def test_comparaison_annuelle_avec_meme_meteo(self):
        meteo = [DonneeMeteoHoraire(30, 100)] * 8760
        performant = modele(transmission_w_k=80, renouvellement_air_vol_h=0.3)
        reference = modele(transmission_w_k=180, renouvellement_air_vol_h=0.8)
        result = comparer_au_batiment_reference(performant, reference, meteo)
        self.assertEqual(result.resultat_propose.heures_simulees, 8760)
        self.assertTrue(result.scenario_propose_meilleur)


if __name__ == "__main__":
    unittest.main()
