#!/usr/bin/env bash
# ============================================================
#  ThermoRTC - Construction de l'application macOS (.app)
#  A executer sur un Mac (macOS 11 ou plus recent), avec
#  Python 3.10+ installe (python.org ou Homebrew).
#
#  Usage :
#      chmod +x build_macos.sh
#      ./build_macos.sh
#
#  Resultat :
#      dist/ThermoRTC.app          l'application
#      dist/ThermoRTC-macOS.dmg    image disque a distribuer
#      dist/ThermoRTC-macOS.zip    archive de l'application
#
#  Options (variables d'environnement, toutes facultatives) :
#      VERSION=1.0.0       numero de version affiche dans macOS
#      ARCH=universal2     arm64 | x86_64 | universal2
#                          (universal2 exige un Python universal2,
#                           comme celui de python.org ; par defaut :
#                           l'architecture de ce Mac)
#      PYTHON=python3.12   interpreteur Python a utiliser
#
#  Note : l'application n'est pas "notarisee" par Apple. Sur un
#  autre Mac, au premier lancement : clic droit sur ThermoRTC.app
#  puis "Ouvrir" (une seule fois), ou dans le Terminal :
#      xattr -cr /Applications/ThermoRTC.app
# ============================================================

set -euo pipefail

NOM="ThermoRTC"
VERSION="${VERSION:-1.0.0}"
IDENTIFIANT="tg.thermortc.app"
PYTHON="${PYTHON:-python3}"
VENV=".venv-macos"

# On se place dans le dossier du script (racine du projet)
cd "$(dirname "$0")"

echo
echo "=== Etape 0/6 : verifications ==="
if [ "$(uname -s)" != "Darwin" ]; then
    echo "ERREUR : ce script doit etre lance sur un Mac (macOS)."
    echo "Pour Windows utilisez build_exe.bat, pour Linux build_linux.sh."
    exit 1
fi
if ! command -v "$PYTHON" >/dev/null 2>&1; then
    echo "ERREUR : Python introuvable. Installez Python 3.10 ou plus recent"
    echo "(https://www.python.org/downloads/macos/ ou 'brew install python')."
    exit 1
fi
if ! "$PYTHON" -c 'import sys; sys.exit(0 if sys.version_info >= (3, 10) else 1)'; then
    echo "ERREUR : Python 3.10 ou plus recent est requis. Version trouvee :"
    "$PYTHON" --version
    echo "Le Python livre avec macOS est trop ancien : installez-en un autre."
    exit 1
fi
for fichier in main.py requirements.txt data/rtc.json ui/style.qss assets/logo.png; do
    if [ ! -e "$fichier" ]; then
        echo "ERREUR : fichier manquant : $fichier"
        echo "Lancez ce script depuis la racine du projet ThermoRTC."
        exit 1
    fi
done

echo
echo "=== Etape 1/6 : environnement Python isole et dependances ==="
# Un environnement virtuel evite l'erreur "externally-managed-environment"
# des Python installes par Homebrew.
"$PYTHON" -m venv "$VENV"
# shellcheck disable=SC1091
source "$VENV/bin/activate"
python -m pip install --upgrade pip
python -m pip install -r requirements.txt

echo
echo "=== Etape 2/6 : nettoyage des anciennes constructions ==="
rm -rf build dist "$NOM.spec" build_macos_tmp

echo
echo "=== Etape 3/6 : creation de l'icone macOS (.icns) ==="
# macOS exige un fichier .icns carre. On le fabrique a partir de assets/logo.png
# avec les outils fournis par macOS (sips et iconutil).
ICONE=""
mkdir -p build_macos_tmp
if sips --padToHeightWidth 2000 2000 --padColor FFFFFF assets/logo.png \
        --out build_macos_tmp/carre.png >/dev/null 2>&1; then
    ICONSET="build_macos_tmp/$NOM.iconset"
    mkdir -p "$ICONSET"
    for taille in 16 32 128 256 512; do
        double=$((taille * 2))
        sips -z "$taille" "$taille" build_macos_tmp/carre.png \
            --out "$ICONSET/icon_${taille}x${taille}.png" >/dev/null
        sips -z "$double" "$double" build_macos_tmp/carre.png \
            --out "$ICONSET/icon_${taille}x${taille}@2x.png" >/dev/null
    done
    if iconutil -c icns "$ICONSET" -o "build_macos_tmp/$NOM.icns"; then
        ICONE="build_macos_tmp/$NOM.icns"
        echo "Icone creee : $ICONE"
    fi
fi
if [ -z "$ICONE" ]; then
    echo "Attention : icone non creee, l'application utilisera l'icone par defaut."
fi

echo
echo "=== Etape 4/6 : construction de $NOM.app ==="
OPTIONS=(
    --name "$NOM"
    --windowed
    --onedir
    --osx-bundle-identifier "$IDENTIFIANT"
    --add-data "data:data"
    --add-data "ui/style.qss:ui"
    --add-data "assets:assets"
    --collect-all qtawesome
    --noconfirm
    --clean
)
if [ -n "$ICONE" ]; then
    OPTIONS+=(--icon "$ICONE")
fi
if [ -n "${ARCH:-}" ]; then
    OPTIONS+=(--target-architecture "$ARCH")
fi
python -m PyInstaller "${OPTIONS[@]}" main.py

APP="dist/$NOM.app"
if [ ! -d "$APP" ]; then
    echo "ERREUR : $APP n'a pas ete cree. Lisez les messages ci-dessus."
    exit 1
fi

echo
echo "=== Etape 5/6 : informations de l'application et signature ==="
PLIST="$APP/Contents/Info.plist"
reglage() {
    # reglage <cle> <type> <valeur> : ajoute la cle, ou la modifie si elle existe
    /usr/libexec/PlistBuddy -c "Add :$1 $2 $3" "$PLIST" 2>/dev/null \
        || /usr/libexec/PlistBuddy -c "Set :$1 $3" "$PLIST"
}
reglage CFBundleDisplayName string "$NOM"
reglage CFBundleShortVersionString string "$VERSION"
reglage CFBundleVersion string "$VERSION"
reglage LSMinimumSystemVersion string "11.0"
reglage NSHighResolutionCapable bool true
reglage NSHumanReadableCopyright string "ThermoRTC - Verification de conformite RTC"
# Message affiche par macOS quand le logiciel accede au dossier Documents
# (les projets sont enregistres dans ~/Documents/ThermoRTC/Projets)
reglage NSDocumentsFolderUsageDescription string \
    "ThermoRTC enregistre vos projets (.trm) dans le dossier Documents/ThermoRTC."

# Signature "ad hoc" (sans compte developpeur Apple) : obligatoire pour que
# l'application demarre sur les Mac Apple Silicon (M1, M2, M3...).
codesign --force --deep --sign - "$APP"
codesign --verify --deep --strict "$APP" && echo "Signature ad hoc : OK"

echo
echo "=== Etape 6/6 : creation du .dmg et de l'archive .zip ==="
DMG="dist/$NOM-macOS.dmg"
ZIP="dist/$NOM-macOS.zip"
rm -f "$DMG" "$ZIP"

# Archive .zip (ditto conserve correctement les attributs macOS)
ditto -c -k --sequesterRsrc --keepParent "$APP" "$ZIP"

# Image disque : l'application + un raccourci vers Applications (glisser-deposer)
STAGE="build_macos_tmp/dmg"
mkdir -p "$STAGE"
cp -R "$APP" "$STAGE/"
ln -s /Applications "$STAGE/Applications"
hdiutil create -volname "$NOM" -srcfolder "$STAGE" -ov -format UDZO "$DMG" >/dev/null

rm -rf build_macos_tmp

echo
echo "============================================================"
echo " Termine !"
echo
echo "   Application : dist/$NOM.app"
echo "   Image disque : $DMG"
echo "   Archive      : $ZIP"
echo
echo " Pour lancer :   open dist/$NOM.app"
echo
echo " Installation sur un autre Mac : ouvrir le .dmg puis glisser"
echo " ThermoRTC dans Applications. Au premier lancement : clic droit"
echo " sur ThermoRTC > Ouvrir (l'application n'est pas notarisee)."
echo
echo " Vos projets (.trm) sont enregistres dans :"
echo "   ~/Documents/ThermoRTC/Projets"
echo "============================================================"
