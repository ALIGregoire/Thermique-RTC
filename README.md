# ThermoRTC

**Logiciel de bureau d'aide à l'étude thermique des bâtiments.**

ThermoRTC permet de décrire l'enveloppe d'un bâtiment, de composer des parois multicouches, de caractériser les baies vitrées, de calculer les résistances et coefficients de transmission thermique, puis de produire une fiche technique. Le logiciel intègre également une visualisation 3D indicative et un module expérimental de pré-évaluation énergétique horaire.

[![Contrôles qualité](https://github.com/ALIGregoire/Thermique-RTC/actions/workflows/quality.yml/badge.svg?branch=main)](https://github.com/ALIGregoire/Thermique-RTC/actions/workflows/quality.yml)
![Python](https://img.shields.io/badge/Python-3.11%2B-blue)
![Interface](https://img.shields.io/badge/Interface-PySide6-green)
![Licence](https://img.shields.io/badge/Licence-Propri%C3%A9taire-red)

> **Important — portée du référentiel :** les seuils intégrés dans `data/rtc.json` proviennent du Règlement Thermique de Construction au Maroc (RTCM) et des données ADEREE. Ils sont conservés comme référentiel technique de comparaison, selon le jeu de données d'origine du projet. Ils ne doivent pas être présentés comme des exigences légales applicables au Togo, à l'UEMOA ou à un autre pays sans validation réglementaire indépendante. ThermoRTC ne délivre aucun certificat officiel.

---

## Sommaire

- [Fonctionnalités](#fonctionnalités)
- [Référentiel et données](#référentiel-et-données)
- [Limites des calculs](#limites-des-calculs)
- [Prérequis](#prérequis)
- [Installation](#installation)
- [Lancement](#lancement)
- [Création d'un exécutable](#création-dun-exécutable)
- [Tests](#tests)
- [Structure du projet](#structure-du-projet)
- [Données et confidentialité](#données-et-confidentialité)
- [Licence](#licence)

## Fonctionnalités

### Projets et ouvrages
- Création, modification, sauvegarde et réouverture des projets au format `.trm`.
- Gestion des données générales, de l'usage du bâtiment, de la zone de calcul et du TGBV.
- Organisation des informations du maître d'ouvrage et du signataire.

### Matériaux et parois
- Catalogue de matériaux et propriétés thermiques.
- Composition multicouche des murs, toitures et planchers.
- Calcul des résistances thermiques des couches et de la paroi.
- Prise en compte des résistances superficielles intérieure et extérieure.
- Calcul du coefficient de transmission thermique global.

### Baies vitrées
- Gestion des vitrages, cadres et dimensions.
- Estimation de `Uw` à partir des surfaces vitrées et de cadre, des coefficients déclarés et du pont thermique linéique `ψ`.
- Saisie des protections solaires et estimation de leur effet géométrique sur le facteur solaire.

### Visualisation 3D
- Visualisation en coupe des différentes couches d'une paroi.
- Maquette volumétrique paramétrique du bâtiment.
- Rotation, zoom et adaptation de dimensions principales.

La maquette 3D est illustrative. Elle ne constitue pas un modèle BIM et ne remplace pas les plans d'exécution.

### Pré-évaluation énergétique
- Modèle thermique mono-zone simplifié de type **1R1C**.
- Simulation à pas horaire à partir d'un fichier météo CSV.
- Comparaison d'un bâtiment étudié à un scénario de référence.

Cette fonctionnalité est expérimentale. Elle ne remplace pas une simulation dynamique validée ni une méthode réglementaire officielle.

### Rapports
- Génération d'une fiche technique de projet.
- Export et impression des résultats dans les formats pris en charge par l'application, notamment PDF et Word.

## Référentiel et données

### Seuils RTCM / ADEREE

Le fichier `data/rtc.json` contient le jeu de seuils initialement intégré au projet :
- usages résidentiel et tertiaire ;
- cinq zones de calcul (`Zone_1` à `Zone_5`) ;
- quatre tranches de TGBV (`≤ 15 %`, `16–25 %`, `26–35 %`, `36–45 %`) ;
- limites de transmission thermique des toitures, murs et vitrages ;
- seuils de résistance thermique de certains planchers ;
- limites du facteur solaire selon l'orientation.

Les coefficients d'échange superficiel sont également définis dans ce fichier. Les résistances superficielles sont calculées à partir de ces coefficients (`Rsi = 1/hi` et `Rse = 1/he`).

### Zonage du projet

La correspondance entre les cinq régions et les zones de calcul est une configuration interne du projet, conservée avec les données initiales. Elle permet de sélectionner une classe de calcul ; elle ne doit pas être interprétée comme une carte climatique officielle ou comme une disposition réglementaire.

### Catalogue des matériaux

Le catalogue `data/materiaux.json` conserve les matériaux du jeu de données initial. Les conductivités thermiques sont documentées comme provenant de références techniques telles que l'ISO 10456 et les tableaux sources du projet. Certaines valeurs de chaleur spécifique sont estimatives et doivent être confirmées lorsqu'elles sont utilisées dans une étude détaillée.

## Limites des calculs

- Les seuils RTCM / ADEREE sont un référentiel de comparaison. Leur présence dans le logiciel ne prouve pas leur applicabilité juridique au lieu du projet.
- Les résultats dépendent de la qualité des dimensions, des propriétés matériaux et des données saisies.
- Le calcul des protections solaires utilise une estimation géométrique simplifiée ; il ne remplace pas une étude solaire détaillée.
- Les propriétés des fenêtres doivent être vérifiées à partir des fiches techniques des fabricants.
- La maquette 3D est illustrative et n'est pas directement utilisée comme modèle de calcul.
- Le modèle 1R1C est une pré-évaluation expérimentale ; il ne couvre pas tous les usages énergétiques du bâtiment et ne constitue pas une certification.

Les résultats doivent être vérifiés par un professionnel compétent avant toute décision technique, contractuelle ou administrative.

## Prérequis

- Python **3.11 ou version ultérieure** ;
- pip ;
- Windows, Linux ou macOS ;
- bibliothèques système nécessaires à Qt sur certaines distributions Linux.

Les dépendances Python sont listées dans `requirements.txt`.

## Installation

Clonez le dépôt :

```bash
git clone https://github.com/ALIGregoire/Thermique-RTC.git
cd Thermique-RTC
```

Créez et activez un environnement virtuel.

### Windows (PowerShell)

```powershell
py -3.11 -m venv .venv
.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
python -m pip install -r requirements.txt
```

### Linux / macOS

```bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install --upgrade pip
python -m pip install -r requirements.txt
```

## Lancement

Depuis la racine du projet :

```bash
python main.py
```

Sur certaines distributions Linux, Qt peut nécessiter des bibliothèques système supplémentaires, notamment les composants XCB et OpenGL.

## Création d'un exécutable

Les scripts de compilation disponibles à la racine sont :
- `build_exe.bat` pour Windows ;
- `build_installer.bat` pour créer un installateur Windows (Inno Setup requis) ;
- `build_linux.sh` pour Linux ;
- `build_macos.sh` pour macOS.

Sous Linux :

```bash
chmod +x build_linux.sh
./build_linux.sh
```

## Tests

Lancer les tests :

```bash
python -m unittest discover -s tests -v
```

Vérifier la compilation des modules :

```bash
python -m compileall -q .
```

Test de démarrage de l'interface en mode sans affichage :

```bash
QT_QPA_PLATFORM=offscreen python -m unittest discover -s tests -p "test_ui_smoke.py" -v
```

Le workflow GitHub Actions exécute les contrôles configurés lors des commits et des pull requests.

## Structure du projet

```text
Thermique-RTC/
├── .github/workflows/   # Contrôles qualité automatisés
├── assets/              # Logo, icônes et documents
├── data/                # Données RTCM, matériaux, vitrages et régions
├── database/            # Persistance SQLite et projets
├── models/              # Modèles métier
├── service/             # Calculs, comparaison et services
├── tests/               # Tests automatisés
├── ui/                  # Interface, rapports et visualisations
├── main.py              # Point d'entrée
├── requirements.txt     # Dépendances Python
├── ThermoRTC.spec       # Configuration PyInstaller
└── LICENSE              # Licence propriétaire
```

## Données et confidentialité

ThermoRTC est conçu pour fonctionner localement. Les projets sont enregistrés sur l'ordinateur de l'utilisateur, notamment au format `.trm`. L'utilisateur reste responsable de la sauvegarde et de la protection de ses fichiers.

Consultez `assets/POLITIQUE_CONFIDENTIALITE.txt` pour les informations détaillées.

## Licence

**ThermoRTC est un logiciel propriétaire — Tous droits réservés.**

La visibilité publique du dépôt ne signifie pas que le logiciel est open source et n'accorde pas, à elle seule, le droit de copier, modifier, redistribuer ou exploiter le code. Toute utilisation non autorisée est interdite, sous réserve du droit applicable.

Consultez le fichier [LICENSE](LICENSE).

---

**ThermoRTC — outil d'aide à l'analyse thermique des bâtiments.**
