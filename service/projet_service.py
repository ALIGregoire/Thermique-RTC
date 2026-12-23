from dataclasses import asdict
from typing import Any

from models.baieVitree import BaieVitree
from models.mur import Mur
from models.ouvrage import Ouvrage
from models.paroiOpaque import ParoiOpaque
from models.plancher import Plancher
from models.toiture import Toiture
from service.calculs import coefficient_reglementaire
from service.conformite import (
    ResultatConformite,
    seuil_pour,
    verifier_baie_vitree,
    verifier_mur,
    verifier_ouvrage,
    verifier_plancher,
    verifier_plancher_pilotis,
    verifier_toiture,
)


USAGES_BATIMENT = [
    "Résidentiel",
    "Enseignement",
    "Tourisme",
    "Santé",
    "Autre",
]


# Oriente la vérification vers la règle correspondant au type d'élément.
def verifier_element(
    element: ParoiOpaque | BaieVitree,
    type_element: str,
    ouvrage: Ouvrage,
) -> ResultatConformite:
    if type_element == "toiture":
        return verifier_toiture(element, ouvrage.usageBatiment, ouvrage.zoneClimatique, ouvrage.tgbv)
    if type_element == "mur":
        return verifier_mur(element, ouvrage.usageBatiment, ouvrage.zoneClimatique, ouvrage.tgbv)
    if type_element == "pilotis":
        # Le plancher sur pilotis suit le même seuil R que le plancher sur sol.
        return verifier_plancher_pilotis(element, ouvrage.usageBatiment, ouvrage.zoneClimatique, ouvrage.tgbv)
    if type_element == "sol":
        return verifier_plancher(element, ouvrage.usageBatiment, ouvrage.zoneClimatique, ouvrage.tgbv)
    if type_element == "baie":
        return verifier_baie_vitree(element, ouvrage.usageBatiment, ouvrage.zoneClimatique, ouvrage.tgbv)
    raise ValueError(f"Type d'element inconnu : {type_element}")


# Calcule la valeur R ou U à afficher pour un élément.
def valeur_projet(element: ParoiOpaque | BaieVitree, type_element: str) -> float:
    if type_element in {"sol", "pilotis"}:
        return round(element.resistance_totale, 3)
    if type_element in {"toiture", "mur"}:
        horizontal = type_element == "toiture"
        return round(coefficient_reglementaire(element, horizontal=horizontal), 3)
    if type_element == "baie":
        return round(element.coefficient, 3)
    raise ValueError(f"Type d'element inconnu : {type_element}")


def libelle_valeur(type_element: str) -> str:
    return "R (m2.K/W)" if type_element in {"sol", "pilotis"} else "U (W/m2.K)"


# Récupère le seuil du référentiel RTCM de référence applicable à l'élément.
def valeur_limite(type_element: str, ouvrage: Ouvrage) -> float | None:
    seuils = seuil_pour(ouvrage.usageBatiment, ouvrage.zoneClimatique, ouvrage.tgbv)
    if type_element == "toiture":
        return seuils["u_toiture_max"]
    if type_element == "mur":
        return seuils["u_mur_max"]
    if type_element in {"sol", "pilotis"}:
        return seuils["r_plancher_min"]
    if type_element == "baie":
        return seuils["u_vitrage_max"]
    raise ValueError(f"Type d'element inconnu : {type_element}")


def limites_facteur_solaire(ouvrage: Ouvrage) -> tuple[float | None, float | None]:
    """Renvoie les seuils de référence du facteur solaire (FS) applicables
    à une baie vitrée : (limite en orientation nord, limite pour les autres
    orientations)."""
    seuils = seuil_pour(ouvrage.usageBatiment, ouvrage.zoneClimatique, ouvrage.tgbv)
    return seuils.get("fs_nord_max"), seuils.get("fs_autres_max")


def texte_limite_facteur_solaire(ouvrage: Ouvrage) -> str:
    fs_nord, fs_autres = limites_facteur_solaire(ouvrage)
    if fs_nord is None and fs_autres is None:
        return "Aucun seuil de référence défini pour cette configuration."
    partie_nord = f"≤ {fs_nord}" if fs_nord is not None else "sans limite"
    partie_autres = f"≤ {fs_autres}" if fs_autres is not None else "sans limite"
    return f"Nord : {partie_nord}  |  Autres orientations : {partie_autres}"


def texte_limite(type_element: str, ouvrage: Ouvrage) -> str:
    limite = valeur_limite(type_element, ouvrage)
    if limite is None:
        return "Aucune limite reglementaire applicable pour cette configuration."
    operateur = "superieur ou egal a" if type_element == "sol" else "inferieur ou egal a"
    return f"Seuil du référentiel RTCM de référence : {libelle_valeur(type_element)} {operateur} {limite}"


def resultats_ouvrage_dict(ouvrage: Ouvrage) -> list[dict[str, Any]]:
    return [asdict(resultat) for resultat in verifier_ouvrage(ouvrage, ouvrage.zoneClimatique)]


# Prépare une ligne de synthèse pour chaque élément du bâtiment.
def synthese_reglementaire(ouvrage: Ouvrage) -> list[dict[str, Any]]:
    lignes: list[dict[str, Any]] = []
    for enveloppe, type_element, elements in (
        ("Toiture", "toiture", ouvrage.toiture),
        ("Mur", "mur", ouvrage.mur),
        ("Plancher sur sol", "sol", ouvrage.plancher),
        ("Plancher sur pilotis", "pilotis", ouvrage.plancherPilotis),
        ("Baie vitrée", "baie", ouvrage.baie),
    ):
        for element in elements:
            resultat = verifier_element(element, type_element, ouvrage)
            lignes.append(
                {
                    "enveloppe": enveloppe,
                    "element": resultat.element,
                    "critere": resultat.critere,
                    "valeur_projet": resultat.valeur_calcule,
                    "valeur_limite": resultat.valeur_limite,
                    "conforme": resultat.conforme,
                }
            )
    return lignes


# Détermine si tous les éléments respectent les seuils du référentiel de référence.
def statut_global(ouvrage: Ouvrage) -> bool:
    resultats = verifier_ouvrage(ouvrage, ouvrage.zoneClimatique)
    return bool(resultats) and all(resultat.conforme for resultat in resultats)


# Vérifie les données de localisation et les paramètres thermiques.
def erreurs_donnees_generales(ouvrage: Ouvrage) -> list[str]:
    erreurs: list[str] = []
    if not ouvrage.emplacement:
        erreurs.append("Choisissez une région et une localité.")
    if not ouvrage.zoneClimatique:
        erreurs.append("La zone climatique doit être déterminée automatiquement.")
    if ouvrage.usageBatiment not in USAGES_BATIMENT:
        erreurs.append("Choisissez un usage du bâtiment valide.")
    if ouvrage.tgbv < 0 or ouvrage.tgbv > 45:
        erreurs.append("Le TGBV doit être compris entre 0 % et 45 %.")
    return erreurs


# Vérifie les informations administratives du projet.
def erreurs_donnees_projet(ouvrage: Ouvrage) -> list[str]:
    erreurs: list[str] = []
    if not ouvrage.intitule:
        erreurs.append("Renseignez l'intitulé du projet.")
    if not ouvrage.adresse:
        erreurs.append("Renseignez l'adresse de l'ouvrage.")
    if not ouvrage.maitreOuvrage.nomPrenom:
        erreurs.append("Renseignez le nom du maître d'ouvrage.")
    if not ouvrage.maitreOuvrage.adresse:
        erreurs.append("Renseignez l'adresse du maître d'ouvrage.")
    if not ouvrage.maitreOuvrage.telephone:
        erreurs.append("Renseignez le téléphone du maître d'ouvrage.")
    if not ouvrage.maitreOuvrage.email:
        erreurs.append("Renseignez l'email du maître d'ouvrage.")
    if not ouvrage.signataire.nomPrenom:
        erreurs.append("Renseignez le nom du signataire.")
    if not ouvrage.signataire.telephone:
        erreurs.append("Renseignez le téléphone du signataire.")
    if not ouvrage.signataire.email:
        erreurs.append("Renseignez l'email du signataire.")
    return erreurs


# Vérifie les champs requis pour produire la fiche technique.
def erreurs_fiche_technique(ouvrage: Ouvrage) -> list[str]:
    erreurs = erreurs_donnees_generales(ouvrage) + erreurs_donnees_projet(ouvrage)
    if not ouvrage.toiture:
        erreurs.append("Ajoutez au moins une toiture.")
    if not ouvrage.mur:
        erreurs.append("Ajoutez au moins un mur extérieur.")
    if not ouvrage.plancher:
        erreurs.append("Ajoutez au moins un plancher sur sol.")
    if not ouvrage.baie:
        erreurs.append("Ajoutez au moins une baie vitrée.")
    return erreurs


# Retourne la liste d'éléments associée au type demandé.
def collection_ouvrage(ouvrage: Ouvrage, type_element: str) -> list:
    if type_element == "toiture":
        return ouvrage.toiture
    if type_element == "mur":
        return ouvrage.mur
    if type_element == "pilotis":
        return ouvrage.plancherPilotis
    if type_element == "sol":
        return ouvrage.plancher
    if type_element == "baie":
        return ouvrage.baie
    raise ValueError(f"Type d'element inconnu : {type_element}")


# Vérifie puis ajoute un élément à la liste correspondante.
def ajouter_element(ouvrage: Ouvrage, type_element: str, element: ParoiOpaque | BaieVitree) -> None:
    verifier_element(element, type_element, ouvrage)
    collection_ouvrage(ouvrage, type_element).append(element)


# Retire un élément de la liste correspondante, s'il y figure.
def supprimer_element(ouvrage: Ouvrage, type_element: str, element: ParoiOpaque | BaieVitree) -> None:
    collection = collection_ouvrage(ouvrage, type_element)
    if element in collection:
        collection.remove(element)


# Crée le bon type de paroi à partir de sa référence et de ses couches.
def nouvelle_paroi(type_element: str, reference: str, couches: list) -> Mur | Plancher | Toiture:
    if type_element == "toiture":
        return Toiture(None, reference, couches)
    if type_element == "mur":
        return Mur(None, reference, couches)
    if type_element == "pilotis":
        return Plancher(None, reference, couches)
    if type_element == "sol":
        return Plancher(None, reference, couches)
    raise ValueError(f"Type d'element inconnu : {type_element}")
