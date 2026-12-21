"""Pré-évaluation dynamique horaire d'une zone thermique (modèle 1R1C).

Ce modèle simplifié sert à comparer deux scénarios avec le même climat et les
mêmes usages. Il ne remplace ni un moteur de simulation approuvé, ni le modèle
de bâtiment de référence réglementaire, ni une certification officielle.
"""
from __future__ import annotations

import csv
import math
from dataclasses import asdict, dataclass
from pathlib import Path
from typing import Iterable


@dataclass(frozen=True)
class DonneeMeteoHoraire:
    temperature_exterieure_c: float
    rayonnement_solaire_w_m2: float = 0.0


@dataclass(frozen=True)
class ModeleThermique:
    aire_plancher_m2: float
    volume_m3: float
    transmission_w_k: float
    renouvellement_air_vol_h: float
    capacite_thermique_kwh_k: float
    apports_internes_kw: float
    aire_solaire_equivalente_m2: float
    consigne_chauffage_c: float = 20.0
    consigne_refroidissement_c: float = 26.0
    cop_chauffage: float = 1.0
    cop_refroidissement: float = 2.5


@dataclass(frozen=True)
class ResultatDynamique:
    heures_simulees: int
    energie_chauffage_thermique_kwh: float
    energie_refroidissement_thermique_kwh: float
    energie_chauffage_electrique_kwh: float
    energie_refroidissement_electrique_kwh: float
    energie_hvac_electrique_kwh: float
    energie_hvac_electrique_kwh_m2: float
    temperature_min_interieure_c: float
    temperature_max_interieure_c: float


@dataclass(frozen=True)
class ComparaisonPerformantielle:
    resultat_propose: ResultatDynamique
    resultat_reference: ResultatDynamique
    ecart_kwh_m2: float
    reduction_pct: float
    scenario_propose_meilleur: bool


def _nombre(valeur: float, nom: str, minimum: float = 0.0, strict: bool = False) -> float:
    try:
        n = float(valeur)
    except (TypeError, ValueError) as exc:
        raise ValueError(f"{nom} doit être un nombre.") from exc
    if not math.isfinite(n) or (n <= minimum if strict else n < minimum):
        operateur = "strictement supérieur" if strict else "supérieur ou égal"
        raise ValueError(f"{nom} doit être {operateur} à {minimum}.")
    return n


def valider_modele(modele: ModeleThermique) -> None:
    _nombre(modele.aire_plancher_m2, "L'aire de plancher", strict=True)
    _nombre(modele.volume_m3, "Le volume", strict=True)
    _nombre(modele.transmission_w_k, "La conductance de transmission")
    _nombre(modele.renouvellement_air_vol_h, "Le taux de renouvellement d'air")
    _nombre(modele.capacite_thermique_kwh_k, "La capacité thermique", strict=True)
    _nombre(modele.apports_internes_kw, "Les apports internes")
    _nombre(modele.aire_solaire_equivalente_m2, "L'aire solaire équivalente")
    _nombre(modele.cop_chauffage, "Le COP chauffage", strict=True)
    _nombre(modele.cop_refroidissement, "Le COP refroidissement", strict=True)
    if not all(math.isfinite(float(v)) for v in (modele.consigne_chauffage_c, modele.consigne_refroidissement_c)):
        raise ValueError("Les consignes de température doivent être finies.")
    if modele.consigne_chauffage_c >= modele.consigne_refroidissement_c:
        raise ValueError("La consigne de chauffage doit être inférieure à celle de refroidissement.")


def charger_meteo_csv(chemin: str | Path) -> list[DonneeMeteoHoraire]:
    """Lit un CSV UTF-8 avec outdoor_temp_c et solar_w_m2 (facultatif)."""
    path = Path(chemin)
    if not path.is_file():
        raise ValueError("Le fichier météo sélectionné est introuvable.")
    with path.open("r", encoding="utf-8-sig", newline="") as fichier:
        sample = fichier.read(4096)
        fichier.seek(0)
        try:
            dialect = csv.Sniffer().sniff(sample, delimiters=",;\t")
        except csv.Error:
            dialect = csv.excel
        lecteur = csv.DictReader(fichier, dialect=dialect)
        if not lecteur.fieldnames:
            raise ValueError("Le fichier météo est vide ou ne contient pas d'en-tête.")
        colonnes = {c.strip().lower() for c in lecteur.fieldnames if c}
        if "outdoor_temp_c" not in colonnes:
            raise ValueError("Colonne obligatoire absente : outdoor_temp_c.")
        lignes: list[DonneeMeteoHoraire] = []
        for numero, ligne in enumerate(lecteur, start=2):
            try:
                temperature = float(ligne.get("outdoor_temp_c", ""))
                solaire_brut = ligne.get("solar_w_m2")
                solaire = float(solaire_brut) if solaire_brut not in (None, "") else 0.0
            except (TypeError, ValueError) as exc:
                raise ValueError(f"Valeur météo invalide à la ligne {numero}.") from exc
            if not math.isfinite(temperature) or not math.isfinite(solaire) or solaire < 0:
                raise ValueError(f"Valeur météo non valide à la ligne {numero}.")
            lignes.append(DonneeMeteoHoraire(temperature, solaire))
    if not lignes:
        raise ValueError("Le fichier météo ne contient aucune heure exploitable.")
    if len(lignes) not in (8760, 8784):
        raise ValueError(f"Une année météo complète est requise (8760 ou 8784 heures); {len(lignes)} lignes trouvées.")
    return lignes


def simuler_zone_horaire(
    modele: ModeleThermique,
    meteo: Iterable[DonneeMeteoHoraire],
    temperature_initiale_c: float = 24.0,
) -> ResultatDynamique:
    """Simule un modèle capacitif mono-zone avec un pas fixe d'une heure.

    Les apports solaires sont approchés par aire solaire équivalente ×
    rayonnement horizontal. Les besoins thermiques sont convertis en énergie
    électrique avec les COP saisis.
    """
    valider_modele(modele)
    heures = list(meteo)
    if not heures:
        raise ValueError("Aucune donnée météo à simuler.")
    if not math.isfinite(float(temperature_initiale_c)):
        raise ValueError("La température initiale doit être finie.")

    h_ventilation_w_k = 0.33 * modele.renouvellement_air_vol_h * modele.volume_m3
    conductance_kw_k = (modele.transmission_w_k + h_ventilation_w_k) / 1000.0
    temperature = float(temperature_initiale_c)
    temperatures = [temperature]
    chauffage = refroidissement = 0.0
    chauffage_elec = refroidissement_elec = 0.0

    for index, heure in enumerate(heures):
        tout = float(heure.temperature_exterieure_c)
        if not math.isfinite(tout):
            raise ValueError(f"Température extérieure non finie à l'heure {index + 1}.")
        solaire = _nombre(heure.rayonnement_solaire_w_m2, f"Rayonnement solaire heure {index + 1}")
        gains_solaires_kw = modele.aire_solaire_equivalente_m2 * solaire / 1000.0
        gains_kw = conductance_kw_k * (tout - temperature) + modele.apports_internes_kw + gains_solaires_kw
        temperature_libre = temperature + gains_kw / modele.capacite_thermique_kwh_k

        if temperature_libre < modele.consigne_chauffage_c:
            besoin = (modele.consigne_chauffage_c - temperature_libre) * modele.capacite_thermique_kwh_k
            chauffage += besoin
            chauffage_elec += besoin / modele.cop_chauffage
            temperature = modele.consigne_chauffage_c
        elif temperature_libre > modele.consigne_refroidissement_c:
            besoin = (temperature_libre - modele.consigne_refroidissement_c) * modele.capacite_thermique_kwh_k
            refroidissement += besoin
            refroidissement_elec += besoin / modele.cop_refroidissement
            temperature = modele.consigne_refroidissement_c
        else:
            temperature = temperature_libre
        temperatures.append(temperature)

    energie = chauffage_elec + refroidissement_elec
    return ResultatDynamique(
        heures_simulees=len(heures),
        energie_chauffage_thermique_kwh=chauffage,
        energie_refroidissement_thermique_kwh=refroidissement,
        energie_chauffage_electrique_kwh=chauffage_elec,
        energie_refroidissement_electrique_kwh=refroidissement_elec,
        energie_hvac_electrique_kwh=energie,
        energie_hvac_electrique_kwh_m2=energie / modele.aire_plancher_m2,
        temperature_min_interieure_c=min(temperatures),
        temperature_max_interieure_c=max(temperatures),
    )


def comparer_au_batiment_reference(
    propose: ModeleThermique,
    reference: ModeleThermique,
    meteo: Iterable[DonneeMeteoHoraire],
) -> ComparaisonPerformantielle:
    """Compare deux modèles soumis aux mêmes conditions météo et d'usage."""
    heures = list(meteo)
    if len(heures) not in (8760, 8784):
        raise ValueError("La comparaison annuelle exige 8760 ou 8784 heures météo.")
    resultat_propose = simuler_zone_horaire(propose, heures)
    resultat_reference = simuler_zone_horaire(reference, heures)
    ecart = resultat_propose.energie_hvac_electrique_kwh_m2 - resultat_reference.energie_hvac_electrique_kwh_m2
    reduction = (
        100.0 * (resultat_reference.energie_hvac_electrique_kwh_m2 - resultat_propose.energie_hvac_electrique_kwh_m2)
        / resultat_reference.energie_hvac_electrique_kwh_m2
        if resultat_reference.energie_hvac_electrique_kwh_m2 > 0 else 0.0
    )
    return ComparaisonPerformantielle(
        resultat_propose=resultat_propose,
        resultat_reference=resultat_reference,
        ecart_kwh_m2=ecart,
        reduction_pct=reduction,
        scenario_propose_meilleur=resultat_propose.energie_hvac_electrique_kwh_m2 <= resultat_reference.energie_hvac_electrique_kwh_m2,
    )


def resultat_vers_dict(resultat: ComparaisonPerformantielle) -> dict:
    """Retourne une représentation JSON-compatible pour l'enregistrement du projet."""
    return {
        "propose": asdict(resultat.resultat_propose),
        "reference": asdict(resultat.resultat_reference),
        "ecart_kwh_m2": resultat.ecart_kwh_m2,
        "reduction_pct": resultat.reduction_pct,
        "scenario_propose_meilleur": resultat.scenario_propose_meilleur,
        "methode": "Modèle horaire mono-zone 1R1C — pré-évaluation non officielle",
    }
