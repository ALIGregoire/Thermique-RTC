import json
from pathlib import Path
from models.paroiOpaque import ParoiOpaque

RTC_PATH = Path(__file__).parent.parent / "data" / "rtc.json"


def _charger_coefficients_echange_superficiel() -> dict:
    with open(RTC_PATH, encoding="utf-8") as f:
        data = json.load(f)
        return data["coefficients_echange_superficiel"]


COEFFICIENTS_ECHANGE_SUPERFICIEL = _charger_coefficients_echange_superficiel()

H_INTERIEUR_VERTICALE = COEFFICIENTS_ECHANGE_SUPERFICIEL["paroi_verticale"]["h_interieur"]
H_EXTERIEUR_VERTICALE = COEFFICIENTS_ECHANGE_SUPERFICIEL["paroi_verticale"]["h_exterieur"]
H_INTERIEUR_HORIZONTALE = COEFFICIENTS_ECHANGE_SUPERFICIEL["paroi_horizontale"]["h_interieur"]
H_EXTERIEUR_HORIZONTALE = COEFFICIENTS_ECHANGE_SUPERFICIEL["paroi_horizontale"]["h_exterieur"]


# Fournit les coefficients d'échange adaptés à l'orientation de la paroi.
def coefficients_echange_par_defaut(horizontal: bool) -> tuple[float, float]:
    if horizontal:
        return H_INTERIEUR_HORIZONTALE, H_EXTERIEUR_HORIZONTALE
    return H_INTERIEUR_VERTICALE, H_EXTERIEUR_VERTICALE


def coefficients_echange_de(paroi: ParoiOpaque, horizontal: bool) -> tuple[float, float]:
    h_i_defaut, h_e_defaut = coefficients_echange_par_defaut(horizontal)
    h_i = getattr(paroi, "coefficientEchangeInterieur", None)
    h_e = getattr(paroi, "coefficientEchangeExterieur", None)
    return (h_i if h_i else h_i_defaut), (h_e if h_e else h_e_defaut)


def resistance_superficielle_interieure(paroi: ParoiOpaque, horizontal: bool) -> float:
    """Resistance superficielle interieure (Rsi = 1 / h_interieur), en m2.K/W."""
    h_i, _h_e = coefficients_echange_de(paroi, horizontal)
    return 1 / h_i


def resistance_superficielle_exterieure(paroi: ParoiOpaque, horizontal: bool) -> float:
    """Resistance superficielle exterieure (Rse = 1 / h_exterieur), en m2.K/W."""
    _h_i, h_e = coefficients_echange_de(paroi, horizontal)
    return 1 / h_e


# Combine la résistance de la paroi avec les résistances de surface.
def resistance_globale_reglementaire(paroi: ParoiOpaque, horizontal: bool) -> float:
    rsi = resistance_superficielle_interieure(paroi, horizontal)
    rse = resistance_superficielle_exterieure(paroi, horizontal)
    return paroi.resistance_totale + rsi + rse

# Calcule le coefficient U réglementaire à partir de la résistance globale.
def coefficient_reglementaire(paroi: ParoiOpaque, horizontal: bool) -> float:
    # U réglementaire = 1 / (R paroi + Rsi + Rse).
    r = resistance_globale_reglementaire(paroi, horizontal)
    if r <= 0:
        raise ValueError(f"Impossible de calculer le coefficient de ce paroi car la reistance est nulle")
    return 1 / r 


# Classe le TGBV dans la tranche utilisée pour choisir les seuils.
def tranche_tgbv(tgbv_pourcentage: float) -> str:
    if tgbv_pourcentage <= 15:
        return "<=15"
    if tgbv_pourcentage <= 25:
        return "16-25"
    if tgbv_pourcentage <= 35:
        return "26-35"
    if tgbv_pourcentage <= 45:
        return "36-45"
    raise ValueError(f"TGBV = {tgbv_pourcentage}% hors plage couverte par le règlement (max 45%)")
