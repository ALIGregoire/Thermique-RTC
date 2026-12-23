# ThermoRTC

Logiciel d'aide à la conformité RTC (Réglementation Thermique de
Construction) — fonctionne sous **Windows**, **Linux** et **macOS**.

Le programme lui-même (écrit en Python/PySide6) est entièrement
multiplateforme. Seule la méthode d'installation diffère selon votre
système.

## Guide d'utilisation et confidentialité

Un guide d'utilisation pas à pas est accessible directement dans le
logiciel, via le menu **Aide → Guide d'utilisation**. La politique de
confidentialité (le logiciel fonctionne entièrement hors connexion et ne
collecte ni ne transmet aucune donnée) est présentée à l'installation sous
Windows, et reste consultable à tout moment via **Aide → Politique de
confidentialité**, ou dans le fichier `assets/POLITIQUE_CONFIDENTIALITE.txt`.

---

## Windows

Deux options :

1. **Exécutable tout-en-un** : si on vous a fourni `ThermoRTC.exe` ou
   `ThermoRTC_Setup.exe`, lancez-le directement, aucune installation de
   Python n'est nécessaire.
2. **Depuis les sources** (si vous avez ce dossier de code) :
   ```
   py -m pip install -r requirements.txt
   py main.py
   ```
   Pour reconstruire l'exécutable vous-même : `build_exe.bat` (puis
   `build_installer.bat` si vous avez Inno Setup installé).

## Linux

Il n'y a pas de fichier `.exe` pour Linux — c'est un format Windows qui ne
fonctionne pas sur Linux. Deux façons de lancer ThermoRTC :

### Option A — Lancer directement depuis les sources (le plus simple)

```bash
python3 -m pip install --upgrade pip
python3 -m pip install -r requirements.txt
python3 main.py
```

### Option B — Construire un exécutable Linux autonome

```bash
chmod +x build_linux.sh
./build_linux.sh
./dist/ThermoRTC
```

### En cas d'erreur au lancement (bibliothèques Qt manquantes)

Sur une installation Linux fraîche ou minimale, il manque parfois des
bibliothèques système dont Qt a besoin pour afficher les fenêtres. Le
symptôme typique est un message dans le terminal du type :

```
qt.qpa.plugin: Could not load the Qt platform plugin "xcb"
```

ou

```
libxcb-cursor.so.0: cannot open shared object file
```

Ce n'est pas un bug de ThermoRTC : c'est une dépendance système
manquante. Corrigez avec la commande correspondant à votre distribution :

- **Debian / Ubuntu / Linux Mint :**
  ```bash
  sudo apt install libxcb-cursor0 libxkbcommon-x11-0 libxcb-icccm4 \
      libxcb-image0 libxcb-keysyms1 libxcb-randr0 libxcb-render-util0 \
      libxcb-xinerama0 libxcb-xfixes0 libxcb-shape0 libgl1 libegl1
  ```
- **Fedora :**
  ```bash
  sudo dnf install xcb-util-cursor libxkbcommon-x11 mesa-libGL
  ```
- **Arch / Manjaro :**
  ```bash
  sudo pacman -S xcb-util-cursor libxkbcommon-x11 mesa
  ```

Relancez ensuite `python3 main.py` (ou `./dist/ThermoRTC`).

## macOS

```bash
python3 -m pip install -r requirements.txt
python3 main.py
```

---

## Les libellés/textes des formulaires ne s'affichent pas ?

Ce problème (labels invisibles ou texte blanc sur fond blanc) a été
corrigé : l'application impose désormais son propre thème clair (style
"Fusion" avec une palette de couleurs fixe) au lieu d'hériter du thème du
système d'exploitation. Auparavant, un thème sombre du système (Windows en
mode sombre, ou un environnement de bureau Linux en thème sombre) pouvait
rendre certains textes invisibles.

Si vous utilisiez une version antérieure de ThermoRTC et rencontriez ce
problème, mettez à jour vers cette version : le problème ne devrait plus
se reproduire, quel que soit le thème (clair ou sombre) de votre système.

---

## Dossier des projets

Vos projets (`.trm`) sont enregistrés :
- dans `Projets/` à côté du programme si vous lancez depuis les sources,
- dans `Documents/ThermoRTC/Projets/` si vous utilisez l'exécutable
  installé (Windows) ou construit (Linux).
