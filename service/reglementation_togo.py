"""Référentiel et calculs de performance énergétique applicables au Togo.

Sources principales :
- Arrêté interministériel togolais n°731 du 23 août 2024, JO du 28 octobre 2024.
- Directive n°05/2020/CM/UEMOA du 26 juin 2020 et son guide technique.

Les données sont conservées avec leurs sources et les limites de transcription.
Ce module ne délivre pas de certificat officiel : les inspections et la
certification restent du ressort des autorités et experts agréés.
"""
from __future__ import annotations

from math import isfinite
from typing import Iterable, Mapping

ZONES_CLIMATIQUES = {
    "0A": "Climat tropical de type mousson",
    "1A": "Climat tropical de type savane",
    "2A": "Climat tropical de type équatorial",
    "3A": "Climat tropical équatorial de transition et des montagnes",
    "0B": "Climat aride de type subtropical",
    "1B": "Climat aride de type sahélien",
    "2B": "Climat semi-aride chaud",
}

# Tableau 3 de la Directive UEMOA 05/2020, repris dans le guide annexé
# à l'arrêté togolais 731/2024.
SEUILS_ENVELOPPE = {
    "0A": {"u_toiture_max": 1.1, "u_mur_max": 1.1, "u_vitrage_simple_max": 6.8, "u_vitrage_double_max": 6.8, "fs_max": 0.82, "rom_moyen_max": 19.0, "rom_sud_est_ouest_max": 25.0},
    "1A": {"u_toiture_max": 1.1, "u_mur_max": 1.8, "u_vitrage_simple_max": 6.8, "u_vitrage_double_max": 6.8, "fs_max": 0.82, "rom_moyen_max": 20.0, "rom_sud_est_ouest_max": 25.0},
    "2A": {"u_toiture_max": 1.1, "u_mur_max": 1.8, "u_vitrage_simple_max": 6.8, "u_vitrage_double_max": 6.8, "fs_max": 0.82, "rom_moyen_max": 20.0, "rom_sud_est_ouest_max": 25.0},
    "3A": {"u_toiture_max": 1.1, "u_mur_max": 1.8, "u_vitrage_simple_max": 6.8, "u_vitrage_double_max": 6.8, "fs_max": 0.82, "rom_moyen_max": 20.0, "rom_sud_est_ouest_max": 25.0},
    "0B": {"u_toiture_max": 0.8, "u_mur_max": 0.8, "u_vitrage_simple_max": 6.2, "u_vitrage_double_max": 6.2, "fs_max": 0.82, "rom_moyen_max": 18.0, "rom_sud_est_ouest_max": 22.0},
    "1B": {"u_toiture_max": 0.8, "u_mur_max": 1.1, "u_vitrage_simple_max": 6.2, "u_vitrage_double_max": 6.2, "fs_max": 0.82, "rom_moyen_max": 18.0, "rom_sud_est_ouest_max": 22.0},
    "2B": {"u_toiture_max": 0.8, "u_mur_max": 1.1, "u_vitrage_simple_max": 6.2, "u_vitrage_double_max": 6.2, "fs_max": 0.82, "rom_moyen_max": 18.0, "rom_sud_est_ouest_max": 22.0},
}

# Tableau 4 de la Directive UEMOA 05/2020 : U maximal du vitrage nu.
# Le U global de la fenêtre et le facteur solaire doivent prioritairement
# provenir de la fiche technique du fabricant (remarque du guide).
SEUILS_VITRAGE_NU = (
    {"type": "simple", "lame_air_mm": None, "menuiserie": "bois", "u_vertical_max": 5.0, "u_horizontal_max": 6.2},
    {"type": "simple", "lame_air_mm": None, "menuiserie": "metal", "u_vertical_max": 5.8, "u_horizontal_max": 6.8},
    {"type": "double", "lame_air_mm": (5, 7), "menuiserie": "bois", "u_vertical_max": 3.3, "u_horizontal_max": 3.5},
    {"type": "double", "lame_air_mm": (5, 7), "menuiserie": "metal", "u_vertical_max": 4.0, "u_horizontal_max": 4.3},
    {"type": "double", "lame_air_mm": (8, 9), "menuiserie": "bois", "u_vertical_max": 3.1, "u_horizontal_max": 3.3},
    {"type": "double", "lame_air_mm": (8, 9), "menuiserie": "metal", "u_vertical_max": 3.9, "u_horizontal_max": 4.2},
    {"type": "double", "lame_air_mm": (10, 11), "menuiserie": "bois", "u_vertical_max": 3.0, "u_horizontal_max": 3.2},
    {"type": "double", "lame_air_mm": (10, 11), "menuiserie": "metal", "u_vertical_max": 3.8, "u_horizontal_max": 4.1},
    {"type": "double", "lame_air_mm": (12, 13), "menuiserie": "bois", "u_vertical_max": 2.9, "u_horizontal_max": 3.1},
    {"type": "double", "lame_air_mm": (12, 13), "menuiserie": "metal", "u_vertical_max": 3.7, "u_horizontal_max": 4.0},
    {"type": "double_fenetre", "lame_air_mm": (30.000001, None), "menuiserie": "bois", "u_vertical_max": 2.6, "u_horizontal_max": 2.7},
    {"type": "double_fenetre", "lame_air_mm": (30.000001, None), "menuiserie": "metal", "u_vertical_max": 3.0, "u_horizontal_max": 3.2},
)

SEUILS_EER = {
    "split": ((0.0, 4.5, 2.7), (4.5, 7.1, 2.8), (7.1, None, 2.9)),
    "fenetre": 2.7,
    "armoire": 2.8,
    "centrale": 2.7,
}

# Tableau 6 UEMOA 05/2020. Les espaces sont à évaluer individuellement.
SEUILS_DPE_W_M2 = {
    "entites_legislatives_judiciaires": 10.9,
    "centres_penitentiaires": 8.7,
    "collectivites_administratives": 9.6,
    "bureaux_avec_accueil": 9.4,
    "bureaux_sans_accueil": 8.8,
    "congres_conferences_reunions": 10.9,
    "bibliotheques": 12.8,
    "ateliers_sans_travail_physique": 12.8,
    "ecoles_universites_salles_classes": 9.4,
    "halls_entrees": 2.5,
    "hopitaux_cliniques_plus_300m2": 11.3,
    "centres_sante_jusqua_300m2": 9.7,
    "centres_sportifs": 10.0,
    "cinemas_spectacles_theatres": 8.2,
    "musees_galeries_expositions": 11.0,
    "commissariats": 9.4,
    "hebergement_jusqua_3_personnes": 7.5,
    "hebergement_plus_3_personnes_base": 6.1,
    "cantines_scolaires_universitaires": 9.7,
    "cafeterias_restaurants_bars": 10.9,
    "supermarches_commerces_alimentaires": 13.6,
    "pharmacies_quincailleries": 12.0,
    "stockage_entreposage": 7.1,
    "casernes_pompiers": 7.2,
    "stationnement_interieur": 3.0,
    "espaces_exterieurs_parking_cours": 2.3,
    "exposition_vehicules": 8.6,
    "wc_individuels": 5.0,
    "sejour_veranda": 8.0,
    "chambres": 6.0,
    "cours_jardins_terrasses_interieurs": 3.0,
    "salle_a_manger_residentielle": 8.0,
    "salles_bain_wc": 5.5,
    "caves_debarras_garages": 5.5,
    "devantures_maisons": 3.0,
}

FACTEURS_CORRECTION_U_FENETRE = {
    "simple": {
        "aluminium": 1.087,
        "aluminium_avec_rupture_thermique": 1.029,
        "bois_revetu_aluminium": 0.942,
        "bois_et_vinyle": 0.942,
        "fibre_verre_et_vinyle": 0.904,
    },
    "double": {
        "aluminium": 1.333,
        "aluminium_avec_rupture_thermique": 1.188,
        "bois_revetu_aluminium": 1.042,
        "bois_et_vinyle": 1.042,
        "fibre_verre_et_vinyle": 1.000,
    },
}

SEUILS_COMPROMIS = {
    "0A": {"u_eq_max": 1.91, "rom_eq_max": 14.5},
    "1A": {"u_eq_max": 2.38, "rom_eq_max": 15.2},
    "2A": {"u_eq_max": 2.38, "rom_eq_max": 15.2},
    "3A": {"u_eq_max": 2.38, "rom_eq_max": 15.2},
    "0B": {"u_eq_max": 1.53, "rom_eq_max": 13.7},
    "1B": {"u_eq_max": 1.72, "rom_eq_max": 13.7},
    "2B": {"u_eq_max": 1.72, "rom_eq_max": 13.7},
}

TAUX_ENERGIES_RENOUVELABLES = {
    "eau_chaude_sanitaire_min_pct": 10.0,
    "electricite_batiments_publics_cibles_min_pct": 5.0,
    "electricite_batiments_publics_cibles": ("administration", "universites", "hopitaux"),
}

def _positif(valeur: float, nom: str, *, zero_autorise: bool = False) -> float:
    try:
        nombre = float(valeur)
    except (TypeError, ValueError) as erreur:
        raise ValueError(f"{nom} doit être un nombre.") from erreur
    if not isfinite(nombre) or (nombre < 0 if zero_autorise else nombre <= 0):
        operateur = "positif ou nul" if zero_autorise else "strictement positif"
        raise ValueError(f"{nom} doit être {operateur}.")
    return nombre

def seuils_zone(zone: str) -> dict:
    code = str(zone).strip().upper()
    if code not in SEUILS_ENVELOPPE:
        raise ValueError(f"Zone climatique inconnue : {zone!r}.")
    return dict(SEUILS_ENVELOPPE[code])

def coefficient_u_paroi(resistances: Iterable[float]) -> float:
    total = sum(_positif(r, "Chaque résistance thermique") for r in resistances)
    if total <= 0:
        raise ValueError("La somme des résistances thermiques doit être positive.")
    return 1.0 / total

def calculer_rom(surface_ouvertures: float, surface_facade: float) -> float:
    ouvertures = _positif(surface_ouvertures, "La surface des ouvertures", zero_autorise=True)
    facade = _positif(surface_facade, "La surface de façade")
    if ouvertures > facade:
        raise ValueError("La surface des ouvertures ne peut pas dépasser la surface de façade.")
    return 100.0 * ouvertures / facade

def calculer_u_equivalent(composants: Iterable[Mapping[str, float]]) -> float:
    numerateur = 0.0
    aire_totale = 0.0
    for composant in composants:
        aire = _positif(composant["aire"], "L'aire")
        coefficient = _positif(composant["u"], "Le coefficient U", zero_autorise=True)
        numerateur += aire * coefficient
        aire_totale += aire
    if aire_totale <= 0:
        raise ValueError("Au moins une composante de surface positive est requise.")
    return numerateur / aire_totale

def calculer_fp(avancee: float, hauteur_fenetre: float, distance_sous_auvent: float, retrait_vitrage: float = 0.0) -> float:
    a = _positif(avancee, "L'avancée de l'auvent", zero_autorise=True)
    h = _positif(hauteur_fenetre, "La hauteur de la fenêtre")
    d = _positif(distance_sous_auvent, "La distance sous auvent", zero_autorise=True)
    r = _positif(retrait_vitrage, "Le retrait du vitrage", zero_autorise=True)
    return (a + r) / (h + d)

def coefficient_masque_architectural(fp: float, orientation: str, protection: str = "porte_a_faux") -> float:
    projection = _positif(fp, "Le facteur de projection", zero_autorise=True)
    orient = str(orientation).strip().upper().replace("-", "").replace("_", "").replace(" ", "")
    orientation = {
        "NORD": "N", "NE": "N", "NO": "N", "NORDEST": "N", "NORDOUEST": "N",
        "EST": "E", "EN": "E", "ES": "E", "ESTNORD": "E", "ESTSUD": "E",
        "OUEST": "O", "ON": "O", "OS": "O", "OUESTNORD": "O", "OUESTSUD": "O",
        "SUD": "S", "SE": "S", "SO": "S", "SUDEST": "S", "SUDOUEST": "S",
    }.get(orient, orient)
    if orientation not in {"N", "E", "O", "S"}:
        raise ValueError(f"Orientation non reconnue : {orientation!r}.")
    if protection == "store":
        return {"N": 0.70, "E": 0.85, "O": 0.85, "S": 0.90}[orientation]
    if protection != "porte_a_faux":
        raise ValueError("Protection non documentée par le tableau 10 UEMOA.")
    if projection <= 0.05:
        index = 0
    elif projection <= 0.15:
        index = 1
    elif projection <= 0.25:
        index = 2
    elif projection <= 0.40:
        index = 3
    else:
        raise ValueError("Le tableau 10 publié comporte un intervalle final ambigu (libellé FP ≤ 0,40 répété) ; FP > 0,40 doit être vérifié manuellement.")
    valeurs = (
        {"N": 0.70, "E": 1.00, "O": 1.00, "S": 1.00},
        {"N": 0.70, "E": 0.95, "O": 0.95, "S": 0.90},
        {"N": 0.70, "E": 0.90, "O": 0.90, "S": 0.80},
        {"N": 0.70, "E": 0.875, "O": 0.875, "S": 0.75},
    )
    return valeurs[index][orientation]

def calculer_rom_equivalent(fenetres: Iterable[Mapping[str, float]], aire_facades_verticales: float, lucarnes: Iterable[Mapping[str, float]] = (), aire_toiture: float = 0.0) -> float:
    aire_verticale = _positif(aire_facades_verticales, "L'aire totale des façades verticales")
    somme_fenetres = 0.0
    for fenetre in fenetres:
        aire = _positif(fenetre["aire"], "L'aire de fenêtre", zero_autorise=True)
        fs = _positif(fenetre["fs"], "Le facteur solaire", zero_autorise=True)
        fma = _positif(fenetre["fma"], "Le coefficient de masque architectural", zero_autorise=True)
        somme_fenetres += aire * fs * fma
    rom_fenetres = somme_fenetres / aire_verticale
    liste_lucarnes = list(lucarnes)
    if not liste_lucarnes:
        return 100.0 * rom_fenetres
    aire_horizontale = _positif(aire_toiture, "L'aire totale de toiture")
    somme_lucarnes = 0.0
    for lucarne in liste_lucarnes:
        aire = _positif(lucarne["aire"], "L'aire de lucarne", zero_autorise=True)
        fs = _positif(lucarne["fs"], "Le facteur solaire", zero_autorise=True)
        somme_lucarnes += aire * fs
    return 100.0 * (rom_fenetres + 2.0 * somme_lucarnes / aire_horizontale)

def calculer_u_fenetre_avec_cadre(coefficient_vitrage: float, type_vitrage: str, type_cadre: str) -> float:
    """Applique les facteurs de correction du tableau 8 UEMOA au Ug fourni."""
    vitrage = str(type_vitrage).strip().lower()
    vitrage = "simple" if "simple" in vitrage else "double" if "double" in vitrage else ""
    cadre = str(type_cadre).strip().lower()
    correspondances = {
        "aluminium sans rupture de pont thermique": "aluminium",
        "aluminium avec rupture de pont thermique": "aluminium_avec_rupture_thermique",
        "mixte bois/aluminium": "bois_revetu_aluminium",
        "bois revêtu d'aluminium": "bois_revetu_aluminium",
        "bois et vinyle": "bois_et_vinyle",
        "fibre de verre et vinyle": "fibre_verre_et_vinyle",
    }
    cle_cadre = correspondances.get(cadre)
    if not vitrage or cle_cadre is None:
        raise ValueError("Aucun facteur de correction du tableau 8 pour ce type de vitrage ou de cadre : utiliser la valeur Uw de la fiche fabricant.")
    facteur = FACTEURS_CORRECTION_U_FENETRE[vitrage][cle_cadre]
    return _positif(coefficient_vitrage, "Le coefficient Ug") * facteur


def calculer_u_fenetre_avec_occultations(coefficient_vitrage: float, voilage: bool = False, rideau: bool = False, epaisseur_occultation_m: float = 0.0, conductivite_occultation: float | None = None) -> float:
    """Applique l'équation 7 du guide UEMOA pour les résistances additionnelles."""
    ug = _positif(coefficient_vitrage, "Le coefficient U du vitrage")
    resistance = (0.025 if voilage else 0.0) + (0.030 if rideau else 0.0)
    epaisseur = _positif(epaisseur_occultation_m, "L'épaisseur de l'occultation", zero_autorise=True)
    if epaisseur > 0:
        if conductivite_occultation is None:
            raise ValueError("La conductivité de l'occultation est requise si son épaisseur est renseignée.")
        lam = _positif(conductivite_occultation, "La conductivité de l'occultation")
        resistance += 0.16 + epaisseur / lam
    return 1.0 / (1.0 / ug + resistance)


def calculer_eer(puissance_frigorifique_kw: float, puissance_electrique_kw: float) -> float:
    frigorifique = _positif(puissance_frigorifique_kw, "La puissance frigorifique")
    electrique = _positif(puissance_electrique_kw, "La puissance électrique")
    return frigorifique / electrique

def seuil_eer(type_systeme: str, puissance_frigorifique_kw: float | None = None) -> float:
    type_normalise = str(type_systeme).strip().lower()
    if type_normalise == "split":
        puissance = _positif(puissance_frigorifique_kw, "La puissance frigorifique")
        for minimum, maximum, seuil in SEUILS_EER["split"]:
            if puissance >= minimum and (maximum is None or puissance < maximum):
                return seuil
        raise ValueError("Puissance frigorifique non couverte.")
    if type_normalise in SEUILS_EER and type_normalise != "split":
        return float(SEUILS_EER[type_normalise])
    raise ValueError(f"Type de climatisation inconnu : {type_systeme!r}.")

def calculer_dpe(puissance_eclairage_w: float, aire_plancher_m2: float) -> float:
    puissance = _positif(puissance_eclairage_w, "La puissance d'éclairage", zero_autorise=True)
    aire = _positif(aire_plancher_m2, "L'aire de plancher")
    return puissance / aire

def verifier_dpe(categorie: str, dpe_w_m2: float, nombre_personnes: int | None = None) -> tuple[float, bool]:
    cle = str(categorie).strip()
    if cle == "hebergement_plus_3_personnes":
        if nombre_personnes is None or nombre_personnes < 4:
            raise ValueError("Le nombre de personnes doit être au moins égal à 4.")
        limite = 6.1 + (nombre_personnes - 3)
    elif cle == "wc_plusieurs_unites":
        if nombre_personnes is None or nombre_personnes < 2:
            raise ValueError("Le nombre d'unités doit être au moins égal à 2.")
        limite = 5.0 + (nombre_personnes - 1)
    else:
        try:
            limite = SEUILS_DPE_W_M2[cle]
        except KeyError as erreur:
            raise ValueError(f"Catégorie d'éclairage inconnue : {categorie!r}.") from erreur
    valeur = _positif(dpe_w_m2, "La DPE", zero_autorise=True)
    return float(limite), valeur <= limite

def verifier_renouvelable(part_couverte_pct: float, type_besoin: str, categorie_batiment: str = "") -> tuple[float, bool]:
    part = _positif(part_couverte_pct, "La part renouvelable", zero_autorise=True)
    if part > 100:
        raise ValueError("La part renouvelable ne peut pas dépasser 100 %.")
    besoin = str(type_besoin).strip().lower()
    if besoin == "eau_chaude_sanitaire":
        limite = TAUX_ENERGIES_RENOUVELABLES["eau_chaude_sanitaire_min_pct"]
    elif besoin == "electricite":
        categorie = str(categorie_batiment).strip().lower()
        if categorie not in TAUX_ENERGIES_RENOUVELABLES["electricite_batiments_publics_cibles"]:
            raise ValueError("Le seuil de 5 % d'électricité renouvelable vise les bâtiments publics d'administration, universités et hôpitaux.")
        limite = TAUX_ENERGIES_RENOUVELABLES["electricite_batiments_publics_cibles_min_pct"]
    else:
        raise ValueError(f"Type de besoin énergétique inconnu : {type_besoin!r}.")
    return limite, part >= limite

def seuil_vitrage_nu(type_vitrage: str, menuiserie: str, lame_air_mm: float | None, paroi: str) -> float:
    t = str(type_vitrage).strip().lower()
    m = str(menuiserie).strip().lower()
    p = str(paroi).strip().lower()
    cle_paroi = "u_vertical_max" if p == "verticale" else "u_horizontal_max" if p == "horizontale" else None
    if cle_paroi is None:
        raise ValueError("La paroi doit être 'verticale' ou 'horizontale'.")
    for ligne in SEUILS_VITRAGE_NU:
        if ligne["type"] != t or ligne["menuiserie"] != m:
            continue
        intervalle = ligne["lame_air_mm"]
        if intervalle is None and lame_air_mm is None:
            return ligne[cle_paroi]
        if intervalle is not None and lame_air_mm is not None:
            minimum, maximum = intervalle
            if lame_air_mm >= minimum and (maximum is None or lame_air_mm <= maximum):
                return ligne[cle_paroi]
    raise ValueError("Aucune valeur du tableau 4 ne correspond à ce vitrage, cette menuiserie et cette lame d'air.")

def verifier_materiau_autorise(nom_materiau: str) -> None:
    """Bloque l'amiante dans les matériaux de construction (arrêté togolais 725/2024)."""
    nom = str(nom_materiau or "").strip().lower()
    if "amiante" in nom or "asbestos" in nom:
        raise ValueError(
            f"Le matériau « {nom_materiau} » contient de l'amiante et ne doit pas être utilisé au Togo (arrêté 725/2024)."
        )


def verifier_domaine_application(
    surface_utile_m2: float,
    usage: str,
    operation: str,
    exception: str = "aucune",
    modification_thermique_pct: float | None = None,
) -> tuple[bool, str]:
    surface = _positif(surface_utile_m2, "La surface utile")
    secteur = str(usage).strip().lower()
    nature = str(operation).strip().lower()
    derogation = str(exception).strip().lower()
    if derogation not in {"", "aucune", "patrimoine", "militaire", "provisoire", "industriel", "atelier", "agricole_faible_demande", "lieu_culte", "serre", "entrepot_refrigere", "agricole_non_residentiel", "entrepot", "existant_sans_renovation"}:
        raise ValueError("Exception réglementaire inconnue.")
    if derogation not in {"", "aucune"}:
        return False, f"Exception ou catégorie non ciblée à vérifier : {derogation}."
    if secteur not in {"residentiel", "commercial", "public"}:
        raise ValueError("Le secteur doit être residentiel, commercial ou public.")
    if nature not in {"neuf", "renovation_majeure"}:
        return False, "Le champ d'application vise les bâtiments neufs et les rénovations majeures."
    if nature == "renovation_majeure":
        if modification_thermique_pct is None:
            return False, "Précisez le pourcentage de modification des caractéristiques thermo-physiques."
        modification = _positif(modification_thermique_pct, "Le pourcentage de modification", zero_autorise=True)
        if modification < 10:
            return False, "La rénovation ne répond pas à la définition légale de rénovation majeure (10 % ou plus)."
    seuil = 100.0 if secteur == "residentiel" else 500.0
    if surface < seuil:
        return False, f"Surface utile inférieure au seuil d'application de {seuil:.0f} m²."
    return True, "Dans le champ d'application des exigences minimales."
