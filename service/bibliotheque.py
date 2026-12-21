import json
from pathlib import Path
from models.materiau import Materiau


MATERIAUX_PATH = Path(__file__).parent.parent / "data" / "materiaux.json"
VITRAGES_PATH = Path(__file__).parent.parent / "data" / "vitrages.json"
CADRES_PATH = Path(__file__).parent.parent / "data" / "cadres.json"


# Charge les matériaux de référence utilisés dans les formulaires.
def charger_bibliotheque() -> list[Materiau]:
    with open(MATERIAUX_PATH, encoding="utf-8") as f:
        data = json.load(f)

    materiaux: list[Materiau] = []
    for categorie in data["materiaux"]:
        for item in categorie["items"]:
            materiaux.append(
                Materiau(
                    nom = item["nom"],
                    _lambda = item["lambda"],
                    masse_volumique = item.get("masse_volumique", item.get("densite", 0.0)),
                    chaleur_specifique = item.get("chaleur_specifique", 0.0)

                )
            )
    return materiaux


# Regroupe les matériaux pour faciliter leur choix par catégorie.
def charger_bibliotheque_par_categorie() -> dict[str, list[Materiau]]:
    with open(MATERIAUX_PATH, encoding="utf-8") as f:
        data = json.load(f)

    resultat: dict[str, list[Materiau]] = {}

    for categorie in data["materiaux"]:
        nom_categorie = categorie["categorie"]

        liste_materiaux = []

        for item in categorie["items"]:
            materiau = Materiau(
                nom=item["nom"],
                lambda_=item["lambda"],
                masse_volumique=item.get("masse_volumique", item.get("densite", 0.0)),
                chaleur_specifique=item.get("chaleur_specifique", 0.0)
            )

            liste_materiaux.append(materiau)

        resultat[nom_categorie] = liste_materiaux

    return resultat


def charger_vitrages() -> list[dict]:
    """Charge la bibliothèque des types de vitrage (nom, ug, g, psi)."""
    with open(VITRAGES_PATH, encoding="utf-8") as f:
        data = json.load(f)
    return data["vitrages"]


def charger_cadres() -> list[dict]:
    """Charge la bibliothèque des types de cadre/châssis (nom, uf)."""
    with open(CADRES_PATH, encoding="utf-8") as f:
        data = json.load(f)
    return data["cadres"]
