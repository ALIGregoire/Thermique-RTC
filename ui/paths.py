
import sys
from pathlib import Path

# Repere les ressources du projet ou de l'ex'cutable empaquet'.
def _ressources_dir() -> Path:
    if getattr(sys, "frozen", False):
        return Path(getattr(sys, "_MEIPASS", Path(sys.executable).resolve().parent))
    return Path(__file__).resolve().parent.parent


# Pr'pare le dossier o' l'utilisateur conserve ses projets.
def _documents_dir() -> Path:
    if getattr(sys, "frozen", False):
        dossier = Path.home() / "Documents" / "ThermoRTC" / "Projets"
    else:
        dossier = _ressources_dir() / "Projets"
    dossier.mkdir(parents=True, exist_ok=True)
    return dossier


BASE_DIR = _ressources_dir()
RTC_PATH = BASE_DIR / "data" / "rtc.json"
STYLE_PATH = BASE_DIR / "ui" / "style.qss"
PROJECTS_DIR = _documents_dir()
ASSETS_DIR = BASE_DIR / "assets"
ICON_PATH = ASSETS_DIR / "icon.ico"
LOGO_PATH = ASSETS_DIR / "logo.png"
POLITIQUE_CONFIDENTIALITE_PATH = ASSETS_DIR / "POLITIQUE_CONFIDENTIALITE.txt"
