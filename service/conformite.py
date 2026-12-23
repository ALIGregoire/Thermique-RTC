import json
import unicodedata
from dataclasses import dataclass, field
from pathlib import Path
from models.ouvrage import Ouvrage
from models.mur import Mur
from models.plancher import Plancher
from models.toiture import Toiture
from models.baieVitree import BaieVitree

try:
    from .calculs import tranche_tgbv, coefficient_reglementaire
except ImportError:
    from calculs import tranche_tgbv, coefficient_reglementaire


RTC_PATH = Path(__file__).parent.parent / "data" / "rtc.json"

def _charger_seuil() -> dict:
    with open(RTC_PATH, encoding = "utf-8") as f:
        return json.load(f)

RTC_SEUIL = _charger_seuil()


def _normaliser_texte(valeur: str) -> str:
    texte = unicodedata.normalize("NFKD", valeur.strip().lower())
    return "".join(caractere for caractere in texte if not unicodedata.combining(caractere))


def _cle_usage_reglementaire(usage_batiment: str) -> str:
    usage = _normaliser_texte(usage_batiment)
    if usage == "residentiel":
        return "residentiel"
    return "tertiaire"


@dataclass
# Réunit le critère, la valeur calculée et le résultat du contrôle.
class ResultatConformite:
    element: str
    critere: str
    valeur_calcule: float | None
    valeur_limite: float | None
    conforme: bool | None
    detail: list[str] = field(default_factory=list)


# Choisit les seuils selon l'usage, la zone climatique et le TGBV.
def _seuil_pour(usage_batiment: str, zone: str, tgbv_pct: float) -> dict:
    cle_usage = _cle_usage_reglementaire(usage_batiment)
    if zone not in RTC_SEUIL["seuils"][cle_usage]:
        raise ValueError(f"Zone '{zone}' inconnue. Zones disponibles : {list(RTC_SEUIL['seuils'][cle_usage].keys())}")

    tranche = tranche_tgbv(tgbv_pct)
    return RTC_SEUIL["seuils"][cle_usage][zone][tranche]


def seuil_pour(usage_batiment: str, zone: str, tgbv_pct: float) -> dict:
    return _seuil_pour(usage_batiment, zone, tgbv_pct)

# Vérifie le coefficient U de la toiture face au seuil RTCM de référence.
def verifier_toiture(toiture: Toiture, usage: str, zone: str, tgbv_pct: float, ) -> ResultatConformite:
    seuils = _seuil_pour(usage, zone, tgbv_pct)
    u_calcule = coefficient_reglementaire(toiture, horizontal = True)
    limite = seuils["u_toiture_max"]
    conforme = (limite is None) or (u_calcule <= limite)
    toiture.estConforme = conforme

    return ResultatConformite(
        element=toiture.reference,
        critere="U toiture (W/m².K)",
        valeur_calcule= u_calcule,
        valeur_limite= limite,
        conforme = conforme
    )

# Vérifie le coefficient U du mur face au seuil réglementaire.
def verifier_mur(mur: Mur, usage: str, zone: str, tgbv_pct: float, ) -> ResultatConformite:
    seuils = _seuil_pour(usage, zone, tgbv_pct)
    u_calcule = coefficient_reglementaire(mur, horizontal = False)
    limite = seuils["u_mur_max"]
    conforme = (limite is None) or (u_calcule <= limite)
    mur.estConforme = conforme

    return ResultatConformite(
        element=mur.reference,
        critere="U Mur (W/m².K)",
        valeur_calcule= u_calcule,
        valeur_limite= limite,
        conforme = conforme
    )

# Vérifie que la résistance R du plancher atteint le minimum requis.
def verifier_plancher(plancher: Plancher, usage: str, zone: str, tgbv_pct: float, libelle: str = "R plancher sur sol (m².K/W)") -> ResultatConformite:
    seuils = _seuil_pour(usage, zone, tgbv_pct)
    r_calcule = plancher.resistance_totale
    limite = seuils["r_plancher_min"]
    conforme = (limite is None) or (r_calcule >= limite)
    plancher.estConforme = conforme

    return ResultatConformite(
        element=plancher.reference,
        critere=libelle,
        valeur_calcule= round(r_calcule, 3),
        valeur_limite= limite,
        conforme = conforme
    )


# Applique le même contrôle R au plancher sur pilotis.
def verifier_plancher_pilotis(plancher: Plancher, usage: str, zone: str, tgbv_pct: float, ) -> ResultatConformite:
    return verifier_plancher(plancher, usage, zone, tgbv_pct, libelle="R plancher sur pilotis (m².K/W)")

# Vérifie le coefficient U et le facteur solaire selon l'orientation.
def verifier_baie_vitree(baieVitree: BaieVitree, usage: str, zone: str, tgbv_pct: float, ) -> ResultatConformite:

    seuils = _seuil_pour(usage, zone, tgbv_pct)
    u_calcule = baieVitree.coefficient
    limite_u = seuils["u_vitrage_max"]
    conforme_u = (limite_u is None) or (u_calcule <= limite_u)

    cle_fs = "fs_nord_max" if baieVitree.orientation.lower() == "nord" else "fs_autres_max"
    limite_fs = seuils[cle_fs]
    conforme_fs = (limite_fs is None) or (baieVitree.facteurSolaire <= limite_fs)

    # Une baie respecte le référentiel RTCM de référence si U et le facteur solaire sont conformes.
    conforme = conforme_u and conforme_fs
    baieVitree.estConforme = conforme
    details = []
    if not conforme_fs:
        details.append(f"FS {baieVitree.facteurSolaire} > limite {limite_fs}")
    if not conforme_u:
        details.append(f"U {baieVitree.coefficient} > limite {limite_u}")
   
    return ResultatConformite(
        element=baieVitree.reference,
        critere=f"Baie vitrée (U={baieVitree.coefficient}, FS={baieVitree.facteurSolaire}, orientation={baieVitree.orientation})",
        valeur_calcule= u_calcule,
        valeur_limite= limite_u,
        conforme = conforme,
        detail=details,
    )

# Regroupe les résultats de conformité de tous les éléments du bâtiment.
def verifier_ouvrage(ouvrage: Ouvrage, zone: str) -> list[ResultatConformite]:
    resultat: list[ResultatConformite] = []

    for toiture in ouvrage.toiture:
        resultat.append(verifier_toiture(toiture, ouvrage.usageBatiment, zone, ouvrage.tgbv))
    for mur in ouvrage.mur:
        resultat.append(verifier_mur(mur, ouvrage.usageBatiment, zone, ouvrage.tgbv))
    for plancher_pilotis in ouvrage.plancherPilotis:
        resultat.append(verifier_plancher_pilotis(plancher_pilotis, ouvrage.usageBatiment, zone, ouvrage.tgbv))
    for plancher in ouvrage.plancher:
        resultat.append(verifier_plancher(plancher, ouvrage.usageBatiment, zone, ouvrage.tgbv))
    for baie in ouvrage.baie:
        resultat.append(verifier_baie_vitree(baie, ouvrage.usageBatiment, zone, ouvrage.tgbv))

    return resultat
