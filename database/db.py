import json
import math
import shutil
import sqlite3
from contextlib import closing
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

from models.baieVitree import BaieVitree
from models.couche import Couche
from models.maitreOuvrage import MaitreOuvrage
from models.materiau import Materiau
from models.mur import Mur
from models.ouvrage import Ouvrage
from models.plancher import Plancher
from models.signataire import Signataire
from models.toiture import Toiture

TRM_VERSION = 1
TRM_EXTENSION = ".trm"
DEFAULT_PROJECT_PATH = Path(__file__).parent / "databaseThermique.trm"
DB_PATH = DEFAULT_PROJECT_PATH


@dataclass
class ProjetThermique:
    chemin: Path
    ouvrage: Ouvrage | None = None
    parametres_thermiques: dict[str, Any] = field(default_factory=dict)
    resultats_calculs: dict[str, Any] = field(default_factory=dict)
    resultats_conformite: list[dict[str, Any]] = field(default_factory=list)
    donnees_supplementaires: dict[str, Any] = field(default_factory=dict)


SCHEMA = """
CREATE TABLE IF NOT EXISTS meta (
    cle TEXT PRIMARY KEY,
    valeur TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS ouvrage (
    id INTEGER PRIMARY KEY CHECK (id = 1),
    intitule TEXT NOT NULL DEFAULT '',
    adresse TEXT NOT NULL DEFAULT '',
    emplacement TEXT NOT NULL DEFAULT '',
    zone_climatique TEXT NOT NULL DEFAULT '',
    usage_batiment TEXT NOT NULL DEFAULT '',
    tgbv REAL NOT NULL DEFAULT 0,
    maitre_ouvrage_json TEXT NOT NULL DEFAULT '{}',
    signataire_json TEXT NOT NULL DEFAULT '{}'
);

CREATE TABLE IF NOT EXISTS paroi_opaque (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    type TEXT NOT NULL CHECK (type IN ('mur', 'pilotis', 'plancher', 'toiture')),
    reference TEXT NOT NULL,
    est_conforme INTEGER NOT NULL DEFAULT 0,
    coef_echange_interieur REAL,
    coef_echange_exterieur REAL
);

CREATE TABLE IF NOT EXISTS couche (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    paroi_id INTEGER NOT NULL,
    ordre INTEGER NOT NULL,
    epaisseur REAL NOT NULL,
    materiau_json TEXT NOT NULL,
    couleur TEXT NOT NULL DEFAULT '#9fb7c9',
    motif TEXT NOT NULL DEFAULT 'uni',
    FOREIGN KEY (paroi_id) REFERENCES paroi_opaque(id) ON DELETE CASCADE
);

CREATE TABLE IF NOT EXISTS baie_vitree (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    reference TEXT NOT NULL,
    orientation TEXT NOT NULL,
    largeur REAL NOT NULL DEFAULT 0,
    hauteur REAL NOT NULL DEFAULT 0,
    largeur_cadre REAL NOT NULL DEFAULT 0,
    type_vitrage TEXT NOT NULL DEFAULT '',
    coefficient_vitrage REAL NOT NULL DEFAULT 0,
    facteur_solaire_vitrage REAL NOT NULL DEFAULT 0,
    psi_vitrage REAL NOT NULL DEFAULT 0,
    type_cadre TEXT NOT NULL DEFAULT '',
    coefficient_cadre REAL NOT NULL DEFAULT 0,
    coefficient REAL NOT NULL DEFAULT 0,
    protection_json TEXT,
    est_conforme INTEGER NOT NULL DEFAULT 0
);

CREATE TABLE IF NOT EXISTS donnees_projet (
    cle TEXT PRIMARY KEY,
    json TEXT NOT NULL
);
"""


def chemin_projet(chemin: str | Path) -> Path:
    path = Path(chemin)
    if path.suffix.lower() != TRM_EXTENSION:
        path = path.with_suffix(TRM_EXTENSION)
    return path


def get_connection(chemin: str | Path | None = None) -> sqlite3.Connection:
    path = chemin_projet(chemin or DB_PATH)
    conn = sqlite3.connect(path)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    return conn


def _verifier_version_et_sauvegarder(path: Path) -> None:
    """Refuse les formats plus récents et sauvegarde avant toute évolution du schéma."""
    if not path.exists() or path.stat().st_size == 0:
        return

    with closing(sqlite3.connect(path)) as conn:
        tables = {
            row[0] for row in conn.execute(
                "SELECT name FROM sqlite_master WHERE type = 'table'"
            )
        }
        if not tables:
            return

        version = 0
        if "meta" in tables:
            row = conn.execute(
                "SELECT valeur FROM meta WHERE cle = 'version'"
            ).fetchone()
            if row is not None:
                try:
                    version = int(row[0])
                except (TypeError, ValueError) as erreur:
                    raise ValueError("Version de projet ThermoRTC invalide.") from erreur

        if version > TRM_VERSION:
            raise ValueError(
                f"Ce projet utilise le format {version}, plus récent que celui pris en charge "
                f"par cette version de ThermoRTC ({TRM_VERSION}). Mettez le logiciel à jour."
            )

        colonnes_requises = {
            "couche": {"couleur", "motif"},
            "paroi_opaque": {"coef_echange_interieur", "coef_echange_exterieur"},
            "baie_vitree": {
                "largeur", "hauteur", "largeur_cadre", "type_vitrage",
                "coefficient_vitrage", "facteur_solaire_vitrage", "psi_vitrage",
                "type_cadre", "coefficient_cadre", "protection_json",
            },
        }
        migration_requise = "meta" not in tables or version < TRM_VERSION
        for table, attendues in colonnes_requises.items():
            presentes = (
                {row[1] for row in conn.execute(f"PRAGMA table_info({table})")}
                if table in tables else set()
            )
            if not attendues.issubset(presentes):
                migration_requise = True

    if migration_requise:
        sauvegarde = path.with_name(path.name + ".bak")
        if not sauvegarde.exists():
            shutil.copy2(path, sauvegarde)


def initialiser_projet(chemin: str | Path) -> Path:
    # Ajoute les colonnes absentes pour ouvrir les anciens projets.
    path = chemin_projet(chemin)
    path.parent.mkdir(parents=True, exist_ok=True)
    _verifier_version_et_sauvegarder(path)
    with closing(get_connection(path)) as conn:
        with conn:
            conn.executescript(SCHEMA)
            conn.execute(
                "INSERT OR REPLACE INTO meta(cle, valeur) VALUES (?, ?)",
                ("format", "TRM"),
            )
            conn.execute(
                "INSERT OR REPLACE INTO meta(cle, valeur) VALUES (?, ?)",
                ("version", str(TRM_VERSION)),
            )
            _ajouter_colonne_si_absente(conn, "couche", "couleur", "TEXT NOT NULL DEFAULT '#9fb7c9'")
            _ajouter_colonne_si_absente(conn, "couche", "motif", "TEXT NOT NULL DEFAULT 'uni'")
            _ajouter_colonne_si_absente(conn, "paroi_opaque", "coef_echange_interieur", "REAL")
            _ajouter_colonne_si_absente(conn, "paroi_opaque", "coef_echange_exterieur", "REAL")
            _ajouter_colonne_si_absente(conn, "baie_vitree", "largeur", "REAL NOT NULL DEFAULT 0")
            _ajouter_colonne_si_absente(conn, "baie_vitree", "hauteur", "REAL NOT NULL DEFAULT 0")
            _ajouter_colonne_si_absente(conn, "baie_vitree", "largeur_cadre", "REAL NOT NULL DEFAULT 0")
            _ajouter_colonne_si_absente(conn, "baie_vitree", "type_vitrage", "TEXT NOT NULL DEFAULT ''")
            _ajouter_colonne_si_absente(conn, "baie_vitree", "coefficient_vitrage", "REAL NOT NULL DEFAULT 0")
            _ajouter_colonne_si_absente(conn, "baie_vitree", "facteur_solaire_vitrage", "REAL NOT NULL DEFAULT 0")
            _ajouter_colonne_si_absente(conn, "baie_vitree", "psi_vitrage", "REAL NOT NULL DEFAULT 0")
            _ajouter_colonne_si_absente(conn, "baie_vitree", "type_cadre", "TEXT NOT NULL DEFAULT ''")
            _ajouter_colonne_si_absente(conn, "baie_vitree", "coefficient_cadre", "REAL NOT NULL DEFAULT 0")
            _ajouter_colonne_si_absente(conn, "baie_vitree", "protection_json", "TEXT")
    return path


# Crée un fichier projet et y enregistre l'ouvrage initial, s'il est fourni.
def creer_projet(chemin: str | Path, ouvrage: Ouvrage | None = None, ecraser: bool = False) -> ProjetThermique:
    path = chemin_projet(chemin)
    if path.exists() and not ecraser:
        raise FileExistsError(f"Le projet existe deja : {path}")

    if path.exists() and ecraser:
        path.unlink()

    initialiser_projet(path)
    projet = ProjetThermique(chemin=path, ouvrage=ouvrage)
    if ouvrage is not None:
        enregistrer_projet(projet)
    return projet


# Charge l'ouvrage et les données annexes depuis un fichier projet.
def ouvrir_projet(chemin: str | Path) -> ProjetThermique:
    path = chemin_projet(chemin)
    if not path.exists():
        raise FileNotFoundError(f"Fichier projet introuvable : {path}")

    initialiser_projet(path)
    with closing(get_connection(path)) as conn:
        with conn:
            ouvrage = charger_ouvrage(conn)
            return ProjetThermique(
                chemin=path,
                ouvrage=ouvrage,
                parametres_thermiques=_charger_json(conn, "parametres_thermiques", {}),
                resultats_calculs=_charger_json(conn, "resultats_calculs", {}),
                resultats_conformite=_charger_json(conn, "resultats_conformite", []),
                donnees_supplementaires=_charger_json(conn, "donnees_supplementaires", {}),
            )


# Enregistre l'ouvrage et les données associées dans le fichier projet.
def enregistrer_projet(projet: ProjetThermique) -> None:
    initialiser_projet(projet.chemin)
    with closing(get_connection(projet.chemin)) as conn:
        with conn:
            if projet.ouvrage is not None:
                sauvegarder_ouvrage(conn, projet.ouvrage)
            _sauvegarder_json(conn, "parametres_thermiques", projet.parametres_thermiques)
            _sauvegarder_json(conn, "resultats_calculs", projet.resultats_calculs)
            _sauvegarder_json(conn, "resultats_conformite", projet.resultats_conformite)
            _sauvegarder_json(conn, "donnees_supplementaires", projet.donnees_supplementaires)


# Copie le projet enregistré vers un nouvel emplacement.
def enregistrer_sous(projet: ProjetThermique, nouveau_chemin: str | Path) -> ProjetThermique:
    nouveau_path = chemin_projet(nouveau_chemin)
    nouveau_path.parent.mkdir(parents=True, exist_ok=True)
    enregistrer_projet(projet)
    shutil.copy2(projet.chemin, nouveau_path)
    projet.chemin = nouveau_path
    return projet


# Remplace dans la base les données de l'ouvrage par leur état actuel.
def sauvegarder_ouvrage(conn: sqlite3.Connection, ouvrage: Ouvrage) -> None:
    conn.execute("DELETE FROM couche")
    conn.execute("DELETE FROM paroi_opaque")
    conn.execute("DELETE FROM baie_vitree")
    conn.execute("DELETE FROM ouvrage")

    conn.execute(
        """
        INSERT INTO ouvrage (
            id, intitule, adresse, emplacement, zone_climatique, usage_batiment,
            tgbv, maitre_ouvrage_json, signataire_json
        )
        VALUES (1, ?, ?, ?, ?, ?, ?, ?, ?)
        """,
        (
            ouvrage.intitule,
            ouvrage.adresse,
            ouvrage.emplacement,
            ouvrage.zoneClimatique,
            ouvrage.usageBatiment,
            ouvrage.tgbv,
            json.dumps(_personne_to_dict(ouvrage.maitreOuvrage), ensure_ascii=False),
            json.dumps(_personne_to_dict(ouvrage.signataire), ensure_ascii=False),
        ),
    )

    for type_paroi, parois in (
        ("mur", ouvrage.mur),
        ("pilotis", ouvrage.plancherPilotis),
        ("plancher", ouvrage.plancher),
        ("toiture", ouvrage.toiture),
    ):
        for paroi in parois:
            _sauvegarder_paroi(conn, type_paroi, paroi)

    for baie in ouvrage.baie:
        conn.execute(
            """
            INSERT INTO baie_vitree (
                reference, orientation, largeur, hauteur, largeur_cadre,
                type_vitrage, coefficient_vitrage, facteur_solaire_vitrage, psi_vitrage,
                type_cadre, coefficient_cadre, coefficient, protection_json, est_conforme
            )
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                baie.reference,
                baie.orientation,
                baie.largeur,
                baie.hauteur,
                baie.largeurCadre,
                baie.typeVitrage,
                baie.coefficientVitrage,
                baie.facteurSolaireVitrage,
                baie.psiVitrage,
                baie.typeCadre,
                baie.coefficientCadre,
                baie.coefficient,
                json.dumps(baie.protection, ensure_ascii=False) if baie.protection else None,
                int(baie.estConforme),
            ),
        )


# Reconstruit l'ouvrage à partir des données stockées en base.
def charger_ouvrage(conn: sqlite3.Connection) -> Ouvrage | None:
    row = conn.execute("SELECT * FROM ouvrage WHERE id = 1").fetchone()
    if row is None:
        return None

    ouvrage = Ouvrage(
        id=row["id"],
        intitule=row["intitule"],
        adresse=row["adresse"],
        emplacement=row["emplacement"],
        zoneClimatique=row["zone_climatique"],
        usageBatiment=row["usage_batiment"],
        tgbv=row["tgbv"],
        maitreOuvrage=_maitre_ouvrage_from_dict(json.loads(row["maitre_ouvrage_json"])),
        signataire=_signataire_from_dict(json.loads(row["signataire_json"])),
    )

    for paroi_row in conn.execute("SELECT * FROM paroi_opaque ORDER BY id"):
        paroi = _paroi_from_row(conn, paroi_row)
        if paroi_row["type"] == "mur":
            ouvrage.mur.append(paroi)
        elif paroi_row["type"] == "pilotis":
            ouvrage.plancherPilotis.append(paroi)
        elif paroi_row["type"] == "plancher":
            ouvrage.plancher.append(paroi)
        elif paroi_row["type"] == "toiture":
            ouvrage.toiture.append(paroi)

    for baie_row in conn.execute("SELECT * FROM baie_vitree ORDER BY id"):
        colonnes = baie_row.keys()

        def col(nom: str, defaut=None):
            return baie_row[nom] if nom in colonnes and baie_row[nom] is not None else defaut

        largeur = col("largeur", 0.0)
        hauteur = col("hauteur", 0.0)
        if not largeur and not hauteur and "surface" in colonnes and baie_row["surface"]:
            # Convertit les anciennes baies enregistrées avec une surface globale.
            cote = math.sqrt(max(baie_row["surface"], 0.0))
            largeur = hauteur = cote

        protection_json = col("protection_json")
        protection = json.loads(protection_json) if protection_json else None

        ouvrage.baie.append(
            BaieVitree(
                id=baie_row["id"],
                reference=baie_row["reference"],
                orientation=baie_row["orientation"],
                largeur=largeur or 0.0,
                hauteur=hauteur or 0.0,
                largeurCadre=col("largeur_cadre", 0.0) or 0.0,
                typeVitrage=col("type_vitrage", "") or "",
                coefficientVitrage=col("coefficient_vitrage", 0.0) or 0.0,
                facteurSolaireVitrage=col("facteur_solaire_vitrage", 0.0) or 0.0,
                psiVitrage=col("psi_vitrage", 0.0) or 0.0,
                typeCadre=col("type_cadre", "") or "",
                coefficientCadre=col("coefficient_cadre", 0.0) or 0.0,
                coefficient=baie_row["coefficient"],
                protection=protection,
                estConforme=bool(baie_row["est_conforme"]),
            )
        )

    return ouvrage


# Enregistre une paroi et chacune de ses couches.
def _sauvegarder_paroi(conn: sqlite3.Connection, type_paroi: str, paroi: Mur | Plancher | Toiture) -> None:
    cursor = conn.execute(
        """
        INSERT INTO paroi_opaque(type, reference, est_conforme, coef_echange_interieur, coef_echange_exterieur)
        VALUES (?, ?, ?, ?, ?)
        """,
        (
            type_paroi,
            paroi.reference,
            int(paroi.estConforme),
            getattr(paroi, "coefficientEchangeInterieur", None),
            getattr(paroi, "coefficientEchangeExterieur", None),
        ),
    )
    paroi_id = cursor.lastrowid
    for couche in sorted(paroi.couches, key=lambda item: item.ordre):
        conn.execute(
            """
            INSERT INTO couche(paroi_id, ordre, epaisseur, materiau_json, couleur, motif)
            VALUES (?, ?, ?, ?, ?, ?)
            """,
            (
                paroi_id,
                couche.ordre,
                couche.epaisseur,
                json.dumps(_materiau_to_dict(couche.materiau), ensure_ascii=False),
                couche.couleur,
                couche.motif,
            ),
        )


# Recrée une paroi et ses couches depuis une ligne de la base.
def _paroi_from_row(conn: sqlite3.Connection, row: sqlite3.Row) -> Mur | Plancher | Toiture:
    classe = {"mur": Mur, "pilotis": Plancher, "plancher": Plancher, "toiture": Toiture}[row["type"]]
    colonnes = row.keys()
    paroi = classe(
        id=row["id"],
        reference=row["reference"],
        estConforme=bool(row["est_conforme"]),
        coefficientEchangeInterieur=row["coef_echange_interieur"] if "coef_echange_interieur" in colonnes else None,
        coefficientEchangeExterieur=row["coef_echange_exterieur"] if "coef_echange_exterieur" in colonnes else None,
    )
    for couche_row in conn.execute(
        "SELECT * FROM couche WHERE paroi_id = ? ORDER BY ordre, id",
        (row["id"],),
    ):
        paroi.couches.append(
            Couche(
                id=couche_row["id"],
                ordre=couche_row["ordre"],
                epaisseur=couche_row["epaisseur"],
                materiau=_materiau_from_dict(json.loads(couche_row["materiau_json"])),
                couleur=couche_row["couleur"],
                motif=couche_row["motif"],
            )
        )
    return paroi


def _ajouter_colonne_si_absente(conn: sqlite3.Connection, table: str, colonne: str, definition: str) -> None:
    colonnes = {row["name"] for row in conn.execute(f"PRAGMA table_info({table})")}
    if colonne not in colonnes:
        conn.execute(f"ALTER TABLE {table} ADD COLUMN {colonne} {definition}")


def _sauvegarder_json(conn: sqlite3.Connection, cle: str, valeur: Any) -> None:
    conn.execute(
        "INSERT OR REPLACE INTO donnees_projet(cle, json) VALUES (?, ?)",
        (cle, json.dumps(valeur, ensure_ascii=False)),
    )


def _charger_json(conn: sqlite3.Connection, cle: str, defaut: Any) -> Any:
    row = conn.execute("SELECT json FROM donnees_projet WHERE cle = ?", (cle,)).fetchone()
    if row is None:
        return defaut
    return json.loads(row["json"])


def _personne_to_dict(personne: MaitreOuvrage | Signataire) -> dict[str, Any]:
    return {
        "id": personne.id,
        "nomPrenom": personne.nomPrenom,
        "adresse": personne.adresse,
        "telephone": personne.telephone,
        "fax": personne.fax,
        "email": personne.email,
    }


def _maitre_ouvrage_from_dict(data: dict[str, Any]) -> MaitreOuvrage:
    return MaitreOuvrage(
        id=data.get("id"),
        nomPrenom=data.get("nomPrenom", ""),
        adresse=data.get("adresse", ""),
        telephone=data.get("telephone", ""),
        fax=data.get("fax", ""),
        email=data.get("email", ""),
    )


def _signataire_from_dict(data: dict[str, Any]) -> Signataire:
    return Signataire(
        id=data.get("id"),
        nomPrenom=data.get("nomPrenom", ""),
        adresse=data.get("adresse", ""),
        telephone=data.get("telephone", ""),
        fax=data.get("fax", ""),
        email=data.get("email", ""),
    )


def _materiau_to_dict(materiau: Materiau) -> dict[str, Any]:
    return {
        "id": materiau.id,
        "nom": materiau.nom,
        "_lambda": materiau._lambda,
        "masseVolumique": materiau.masseVolumique,
        "chaleurSpecifique": materiau.chaleurSpecifique,
    }


def _materiau_from_dict(data: dict[str, Any]) -> Materiau:
    return Materiau(
        id=data.get("id"),
        nom=data.get("nom", ""),
        _lambda=data.get("_lambda", data.get("lambda", 0.0)),
        # Garde la lecture des anciens projets utilisant le champ « densite ».
        masseVolumique=data.get("masseVolumique", data.get("densite", 0.0)),
        chaleurSpecifique=data.get("chaleurSpecifique", data.get("chaleur_specifique", 0.0)),
    )
