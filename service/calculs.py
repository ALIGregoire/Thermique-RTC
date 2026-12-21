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

# Le guide togolais (annexe de l'arrêté 731/2024, équation 3) définit
# U = 1 / somme(Ri). Les résistances des couches sont calculées par e/lambda ;
# les ponts thermiques sont explicitement exclus de cette formule.
def coefficient_reglementaire(paroi: ParoiOpaque, horizontal: bool) -> float:
    r = paroi.resistance_totale
    if r <= 0:
        raise ValueError("Impossible de calculer U : la résistance totale doit être positive.")
    return 1.0 / r
