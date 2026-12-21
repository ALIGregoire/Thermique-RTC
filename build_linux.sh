#!/usr/bin/env bash
# ============================================================
#  ThermoRTC - Construction de l'executable Linux
#  A executer sur une machine Linux, avec Python 3.10+ installe.
#
#  Usage :
#      chmod +x build_linux.sh
#      ./build_linux.sh
#
#  Si le lancement de ThermoRTC (ou de ce script) echoue avec un
#  message du type "could not load the Qt platform plugin xcb" ou
#  "libxcb-cursor.so.0: cannot open shared object file", il manque
#  des bibliotheques systeme requises par Qt. Installez-les avec :
#
#    Debian / Ubuntu :
#      sudo apt install libxcb-cursor0 libxkbcommon-x11-0 \
#          libxcb-icccm4 libxcb-image0 libxcb-keysyms1 libxcb-randr0 \
#          libxcb-render-util0 libxcb-xinerama0 libxcb-xfixes0 \
#          libxcb-shape0 libgl1 libegl1
#
#    Fedora :
#      sudo dnf install xcb-util-cursor libxkbcommon-x11 mesa-libGL
#
#    Arch / Manjaro :
#      sudo pacman -S xcb-util-cursor libxkbcommon-x11 mesa
# ============================================================

set -e

echo
echo "=== Etape 1/3 : installation des dependances Python ==="
python3 -m pip install --upgrade pip
python3 -m pip install -r requirements.txt

echo
echo "=== Etape 2/3 : nettoyage des anciennes constructions ==="
rm -rf build dist ThermoRTC.spec

echo
echo "=== Etape 3/3 : construction de l'executable ThermoRTC ==="
python3 -m PyInstaller \
    --name "ThermoRTC" \
    --windowed \
    --onefile \
    --add-data "data:data" \
    --add-data "ui/style.qss:ui" \
    --add-data "assets:assets" \
    --collect-all qtawesome \
    --noconfirm \
    --clean \
    main.py

echo
echo "============================================================"
echo " Termine ! L'executable se trouve dans : dist/ThermoRTC"
echo
echo " Pour le lancer :"
echo "     ./dist/ThermoRTC"
echo
echo " Vous pouvez copier ce seul fichier (dist/ThermoRTC) sur une"
echo " autre machine Linux de meme architecture pour le distribuer,"
echo " a condition que les bibliotheques Qt listees en haut de ce"
echo " script y soient installees."
echo "============================================================"
