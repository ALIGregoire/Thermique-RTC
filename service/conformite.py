"""Contrôles de l'approche prescriptive selon l'arrêté togolais 731/2024.

Les planchers ne disposent pas d'un seuil U/R prescriptif dans le tableau 3 :
ils restent calculables mais ne sont pas déclarés conformes/non conformes.
"""
from dataclasses import dataclass, field

from models.ouvrage import Ouvrage
from models.mur import Mur
from models.plancher import Plancher
from models.toiture import Toiture
from models.baieVitree import BaieVitree
from service.calculs import coefficient_reglementaire
from service.reglementation_togo import seuils_zone, verifier_materiau_autorise


@dataclass
class ResultatConformite:
    element: str
    critere: str
    valeur_calcule: float | None
    valeur_limite: float | None
    conforme: bool | None
    detail: list[str] = field(default_factory=list)


def _verifier_materiaux_autorises(element) -> None:
    for couche in getattr(element, "couches", []):
        verifier_materiau_autorise(couche.materiau.nom)


def _seuil_pour(usage_batiment: str, zone: str) -> dict:
    # Les seuils sont sélectionnés selon le code climatique du bâtiment.
    return seuils_zone(zone)


def seuil_pour(usage_batiment: str, zone: str) -> dict:
    return _seuil_pour(usage_batiment, zone)


def verifier_toiture(toiture: Toiture, usage: str, zone: str) -> ResultatConformite:
    _verifier_materiaux_autorises(toiture)
    seuils = _seuil_pour(usage, zone)
    u_calcule = coefficient_reglementaire(toiture, horizontal=True)
    limite = seuils["u_toiture_max"]
    conforme = u_calcule <= limite
    toiture.estConforme = conforme
    return ResultatConformite(
        element=toiture.reference,
        critere="U toiture (W/m².K)",
        valeur_calcule=u_calcule,
        valeur_limite=limite,
        conforme=conforme,
    )


def verifier_mur(mur: Mur, usage: str, zone: str) -> ResultatConformite:
    _verifier_materiaux_autorises(mur)
    seuils = _seuil_pour(usage, zone)
    u_calcule = coefficient_reglementaire(mur, horizontal=False)
    limite = seuils["u_mur_max"]
    conforme = u_calcule <= limite
    mur.estConforme = conforme
    return ResultatConformite(
        element=mur.reference,
        critere="U mur extérieur (W/m².K)",
        valeur_calcule=u_calcule,
        valeur_limite=limite,
        conforme=conforme,
    )


def verifier_plancher(
    plancher: Plancher,
    usage: str,
    zone: str,
    libelle: str = "Plancher (calcul thermique informatif)",
) -> ResultatConformite:
    _verifier_materiaux_autorises(plancher)
    # Aucun seuil prescriptif plancher n'apparaît au tableau 3 de l'arrêté 731.
    return ResultatConformite(
        element=plancher.reference,
        critere=libelle,
        valeur_calcule=round(plancher.resistance_totale, 3),
        valeur_limite=None,
        conforme=None,
        detail=["Le tableau 3 de l'arrêté 731/2024 ne fixe pas de seuil prescriptif pour les planchers."],
    )


def verifier_plancher_pilotis(
    plancher: Plancher, usage: str, zone: str
) -> ResultatConformite:
    return verifier_plancher(
        plancher, usage, zone,
        libelle="Plancher sur pilotis (calcul thermique informatif)",
    )


def verifier_baie_vitree(
    baieVitree: BaieVitree, usage: str, zone: str
) -> ResultatConformite:
    seuils = _seuil_pour(usage, zone)
    vitrage_simple = "simple" in (baieVitree.typeVitrage or "").lower()
    cle_u = "u_vitrage_simple_max" if vitrage_simple else "u_vitrage_double_max"
    limite_u = seuils[cle_u]
    u_calcule = baieVitree.coefficient if baieVitree.coefficient > 0 else None
    fs_calcule = baieVitree.facteurSolaire if baieVitree.facteurSolaire > 0 else None
    limite_fs = seuils["fs_max"]

    conforme_u = None if u_calcule is None else u_calcule <= limite_u
    conforme_fs = None if fs_calcule is None else fs_calcule <= limite_fs
    if conforme_u is False or conforme_fs is False:
        conforme = False
    elif conforme_u is None or conforme_fs is None:
        conforme = None
    else:
        conforme = True

    details = [
        "Le guide demande les valeurs U et FS de la fenêtre complète fournies par le fabricant.",
        "À défaut de Uw fabricant, le tableau 8 UEMOA ne permet une correction qu'avec les catégories de cadres listées.",
        "Le facteur solaire du catalogue doit être confirmé par la fiche technique du fabricant.",
    ]
    if u_calcule is None:
        details.append("Uw non évalué : type de cadre non couvert par le tableau 8 et valeur fabricant absente.")
    elif conforme_u is False:
        details.append(f"U {u_calcule:.3f} > limite {limite_u:.3f}")
    if fs_calcule is None:
        details.append("FS non évalué : valeur fabricant absente.")
    elif conforme_fs is False:
        details.append(f"FS {fs_calcule:.3f} > limite {limite_fs:.3f}")
    if not baieVitree.protectionQuantifiable:
        details.append("Les retours latéraux ne sont pas quantifiés par le tableau 10; seule une éventuelle partie horizontale est prise en compte.")
    if baieVitree.protection and baieVitree.protection.get("type") in {"Débord horizontal", "Débord et côtés"}:
        details.append(f"FP calculé selon (A + r) / (H + d) : {baieVitree.facteurProjection:.3f}.")

    baieVitree.estConforme = conforme is True
    return ResultatConformite(
        element=baieVitree.reference,
        critere=f"Paroi vitrée (U={u_calcule if u_calcule is not None else 'N/D'}, FS={fs_calcule if fs_calcule is not None else 'N/D'})",
        valeur_calcule=u_calcule,
        valeur_limite=limite_u,
        conforme=conforme,
        detail=details,
    )

def verifier_ouvrage(ouvrage: Ouvrage, zone: str) -> list[ResultatConformite]:
    resultat: list[ResultatConformite] = []
    for toiture in ouvrage.toiture:
        resultat.append(verifier_toiture(toiture, ouvrage.usageBatiment, zone))
    for mur in ouvrage.mur:
        resultat.append(verifier_mur(mur, ouvrage.usageBatiment, zone))
    for plancher in ouvrage.plancherPilotis:
        resultat.append(verifier_plancher_pilotis(plancher, ouvrage.usageBatiment, zone))
    for plancher in ouvrage.plancher:
        resultat.append(verifier_plancher(plancher, ouvrage.usageBatiment, zone))
    for baie in ouvrage.baie:
        resultat.append(verifier_baie_vitree(baie, ouvrage.usageBatiment, zone))
    return resultat
