# ThermoRTC

**Logiciel de bureau d'aide à l'étude thermique des bâtiments, conçu autour du contexte réglementaire togolais et des références UEMOA.**

ThermoRTC permet de décrire les éléments constitutifs d'un bâtiment, d'organiser les données d'un projet et d'effectuer des calculs thermiques sur les parois et les baies vitrées. Le logiciel propose également des visualisations 3D et un module expérimental de pré-évaluation énergétique horaire.

[![Contrôles qualité](https://github.com/ALIGregoire/Thermique-RTC/actions/workflows/quality.yml/badge.svg?branch=main)](https://github.com/ALIGregoire/Thermique-RTC/actions/workflows/quality.yml)
![Python](https://img.shields.io/badge/Python-3.11%2B-blue)
![Interface](https://img.shields.io/badge/Interface-PySide6-green)
![Licence](https://img.shields.io/badge/Licence-Propri%C3%A9taire-red)

> **Important :** ThermoRTC est un outil d'aide au calcul et à la préparation des études. Il ne constitue pas un logiciel officiellement agréé, un organisme de contrôle ou un certificateur. Les résultats disponibles ne démontrent pas, à eux seuls, la conformité réglementaire complète d'un bâtiment.

---

## Sommaire

- [Présentation](#présentation)
- [Fonctionnalités](#fonctionnalités)
- [Références réglementaires](#références-réglementaires)
- [État d'avancement et limites](#état-davancement-et-limites)
- [Prérequis](#prérequis)
- [Installation depuis les sources](#installation-depuis-les-sources)
- [Lancement](#lancement)
- [Création d'un exécutable](#création-dun-exécutable)
- [Tests](#tests)
- [Organisation du projet](#organisation-du-projet)
- [Données et confidentialité](#données-et-confidentialité)
- [Licence et droits d'utilisation](#licence-et-droits-dutilisation)
- [Contact](#contact)

---

## Présentation

ThermoRTC est développé en **Python** avec **PySide6**. Il s'agit d'une application de bureau multiplateforme destinée à accompagner la saisie des caractéristiques thermiques d'un bâtiment et l'analyse de certains éléments de son enveloppe.

Le projet met l'accent sur :

- la structuration des données des ouvrages et des matériaux ;
- le calcul des résistances et des coefficients de transmission thermique ;
- la prise en compte des caractéristiques des baies vitrées ;
- la consultation visuelle des parois et d'une maquette de bâtiment en 3D ;
- la préparation de documents techniques ;
- l'expérimentation d'une approche énergétique horaire simplifiée.

L'application est conçue pour fonctionner localement sur l'ordinateur de l'utilisateur.

## Fonctionnalités

### Gestion des projets

- Création et modification de projets de bâtiment.
- Enregistrement et réouverture des projets au format ThermoRTC (`.trm`).
- Organisation des informations relatives au projet, au maître d'ouvrage et au signataire.
- Conservation des données du projet lors de son enregistrement.

### Matériaux et éléments constructifs

- Catalogue de matériaux et de leurs propriétés thermiques.
- Composition multicouche des parois.
- Description des murs, planchers et toitures.
- Gestion des baies vitrées et de leurs caractéristiques.
- Calcul de la résistance thermique totale et du coefficient de transmission thermique selon les données saisies.

### Analyse des baies vitrées

- Saisie des caractéristiques des vitrages et menuiseries.
- Prise en compte des paramètres de transmission thermique et solaire disponibles.
- Distinction entre les caractéristiques fournies par le fabricant et les facteurs de correction ou de protection solaire utilisés dans les calculs.

### Visualisation 3D

- Visualisation en coupe des parois et de leurs différentes couches.
- Maquette volumétrique paramétrique d'un bâtiment.
- Modification de dimensions principales et du nombre d'ouvertures.
- Manipulation de la vue avec rotation et zoom.

La maquette volumétrique est illustrative : elle n'est pas reconstruite automatiquement à partir de plans et n'alimente pas directement les calculs de conformité.

### Pré-évaluation énergétique horaire

Le module expérimental propose un modèle thermique mono-zone simplifié de type **1R1C**, avec un pas de temps horaire. Il compare un bâtiment étudié à un bâtiment de référence à partir d'un même jeu de données météorologiques et d'hypothèses de calcul.

Le résultat estimé concerne uniquement l'électricité liée au chauffage et au refroidissement. Il ne représente pas la consommation énergétique totale du bâtiment et ne constitue pas une simulation réglementaire approuvée. Les limites détaillées sont précisées dans la section [État d'avancement et limites](#état-davancement-et-limites).

### Documents techniques

- Génération de fiches et de rapports techniques.
- Export des documents dans les formats pris en charge par l'application, notamment PDF et Word.

---

## Références réglementaires

Le travail d'adaptation réglementaire s'appuie principalement sur les textes suivants :

1. **Togo — Arrêté interministériel n°731/MUHRF/MMRE/MERF/MATDCC du 23 août 2024**, relatif aux mesures d'efficacité énergétique dans les constructions de bâtiments.
   - [Consulter l'arrêté et son annexe sur le portail officiel](https://service-public.gouv.tg/documents/noUserFileDownload?id=1id72004xx50d&storage=files)
   - [Présentation sur le site du ministère chargé de l'Urbanisme](https://urbanisme.gouv.tg/arrete-interminteriel-%E2%84%96731-muhrf-mmre-merf-matdcg-fixant-les-mesures-defficacite-energetique-dans-les-constructions-de-batiments/)

2. **UEMOA — Directive n°05/2020/CM/UEMOA du 26 juin 2020**, relative aux mesures d'efficacité énergétique dans la construction de bâtiments.
   - [Consulter la directive et ses annexes (PDF)](https://www.dge.ci/sites/default/files/tableau/TEXTES%20COMMUNAUTAIRES%20CLASSSIFIES/UEMOA/DIRECTIVE/Directive%20N%C2%B005_2020_CM_UEMOA%20fixant%20des%20mesures%20d%E2%80%99efficacit%C3%A9%20%C3%A9nerg%C3%A9tique%20dans%20la%20construction%20de%20b%C3%A2timents%20dans%20l%27UEMOA%20avec%20Annexes.pdf)

Les données réglementaires structurées utilisées par le projet sont notamment regroupées dans `data/reglementation_togo.json` et exploitées par `service/reglementation_togo.py`.

### Point de vigilance sur le zonage climatique

Le zonage climatique doit être confirmé pour chaque projet à partir des documents officiels applicables à la localisation du bâtiment. ThermoRTC ne déduit pas automatiquement le code climatique à partir de la seule région administrative : une telle correspondance pourrait être trop imprécise à l'échelle d'une commune ou d'une parcelle.

---

## État d'avancement et limites

Le projet intègre des données et des calculs liés à plusieurs exigences de l'arrêté togolais et de la directive UEMOA. Cependant, **toutes les exigences réglementaires ne sont pas encore couvertes par un parcours de saisie et de vérification complet dans l'interface**.

Les éléments suivants nécessitent notamment des compléments, une validation ou une intégration plus poussée :

- la vérification complète des rapports d'ouvertures (ROM) par façade et selon le zonage applicable ;
- la saisie et le contrôle exhaustifs des zones et puissances d'éclairage ;
- la vérification complète des performances des systèmes de climatisation ;
- la prise en compte des besoins d'eau chaude sanitaire et des contributions renouvelables requises ;
- la définition complète du bâtiment de référence et des profils d'usage réglementaires ;
- la mise en œuvre et la validation d'une méthode de simulation énergétique dynamique reconnue pour l'approche performancielle.

Les valeurs thermiques et solaires des fenêtres doivent être vérifiées à partir des fiches techniques des fabricants. Certaines données extraites des documents réglementaires doivent également faire l'objet d'une vérification sur les textes originaux avant toute utilisation dans un dossier officiel.

### Statut du module 1R1C

Le modèle horaire 1R1C est une **pré-évaluation expérimentale et comparative**. Il ne remplace pas un moteur de simulation dynamique officiellement accepté, ni le modèle de référence et les hypothèses prescrits par la réglementation. Il ne couvre que l'électricité estimée du chauffage et du refroidissement ; l'éclairage, l'eau chaude sanitaire, les auxiliaires et les autres usages ne sont pas inclus.

En conséquence, aucun résultat de ce module ne doit être présenté comme une preuve de conformité à la méthode performancielle de l'arrêté n°731/2024.

**La validation finale de la conformité relève des procédures et des autorités compétentes.** Les textes réglementaires en vigueur doivent toujours être consultés avant de prendre une décision technique ou administrative.

---

## Prérequis

Pour exécuter ThermoRTC depuis les sources, il est recommandé de disposer de :

- Python **3.11 ou version ultérieure** ;
- pip ;
- un système Windows, Linux ou macOS ;
- les bibliothèques système nécessaires à Qt sur votre distribution Linux.

Les dépendances Python sont listées dans `requirements.txt`. Elles comprennent notamment PySide6, QtAwesome, PyInstaller et python-docx.

## Installation depuis les sources

Commencez par cloner le dépôt :

```bash
git clone https://github.com/ALIGregoire/Thermique-RTC.git
cd Thermique-RTC
```

Il est recommandé de créer un environnement virtuel.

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

Depuis la racine du projet, avec l'environnement virtuel activé :

```bash
python main.py
```

### Dépendances Qt sous Linux

Sur certaines installations Linux minimales, Qt peut nécessiter des bibliothèques système supplémentaires. Sur Debian, Ubuntu et Linux Mint, la commande suivante peut résoudre les erreurs liées au plugin graphique `xcb` :

```bash
sudo apt update
sudo apt install libxcb-cursor0 libxkbcommon-x11-0 libxcb-icccm4 \
  libxcb-image0 libxcb-keysyms1 libxcb-randr0 libxcb-render-util0 \
  libxcb-xinerama0 libxcb-xfixes0 libxcb-shape0 libgl1 libegl1
```

Relancez ensuite l'application avec `python main.py`.

---

## Création d'un exécutable

Des scripts de génération sont fournis à la racine du dépôt.

| Système | Script | Résultat attendu |
|---|---|---|
| Windows | `build_exe.bat` | Exécutable Windows dans le dossier de distribution |
| Windows | `build_installer.bat` | Installateur Windows, avec Inno Setup installé |
| Linux | `build_linux.sh` | Application autonome dans `dist/` |
| macOS | `build_macos.sh` | Application empaquetée pour macOS |

### Linux

```bash
chmod +x build_linux.sh
./build_linux.sh
```

Le format `.exe` est propre à Windows et ne peut pas être exécuté nativement sous Linux ou macOS.

---

## Tests

Les tests automatisés sont regroupés dans le dossier `tests/`.

Pour lancer l'ensemble des tests :

```bash
python -m unittest discover -s tests -v
```

Pour vérifier la compilation des modules Python :

```bash
python -m compileall -q .
```

Pour exécuter le test de démarrage de l'interface en mode sans affichage :

### Linux / macOS

```bash
QT_QPA_PLATFORM=offscreen python -m unittest discover -s tests -p "test_ui_smoke.py" -v
```

### PowerShell

```powershell
$env:QT_QPA_PLATFORM = "offscreen"
python -m unittest discover -s tests -p "test_ui_smoke.py" -v
```

Le dépôt contient également un workflow GitHub Actions qui lance la compilation et les tests sur les commits et les pull requests ciblant les branches configurées. Consultez l'onglet **Actions** du dépôt pour connaître le résultat des exécutions les plus récentes.

---

## Organisation du projet

```text
Thermique-RTC/
├── .github/
│   └── workflows/       # Automatisation des contrôles qualité
├── assets/              # Icônes, logo et documents associés
├── data/                # Catalogues et données réglementaires
├── database/            # Accès et gestion de la base locale
├── models/              # Modèles métier
├── service/             # Calculs, conformité et services applicatifs
├── tests/               # Tests unitaires et tests d'interface
├── ui/                  # Interface graphique et visualisations
├── main.py              # Point d'entrée de l'application
├── requirements.txt     # Dépendances Python
├── ThermoRTC.spec       # Configuration PyInstaller
└── LICENSE              # Conditions d'utilisation propriétaires
```

---

## Données et confidentialité

ThermoRTC est conçu pour fonctionner localement et hors connexion. Les données de projet sont enregistrées sur l'ordinateur de l'utilisateur, notamment dans les fichiers de projet au format `.trm`. Le logiciel n'a pas besoin d'un compte en ligne pour les opérations courantes décrites dans cette version.

L'utilisateur reste responsable de la sauvegarde et de la protection de ses fichiers. Pour consulter les informations détaillées, ouvrez le fichier [Politique de confidentialité](assets/POLITIQUE_CONFIDENTIALITE.txt) ou le menu **Aide** de l'application.

---

## Licence et droits d'utilisation

**ThermoRTC est un logiciel propriétaire — Tous droits réservés.**

Le dépôt est public afin de permettre la consultation du projet. Cette visibilité publique ne signifie pas que le logiciel est open source et n'accorde pas, à elle seule, le droit de copier, modifier, redistribuer ou exploiter le code.

Toute utilisation, reproduction, modification ou redistribution nécessite l'autorisation écrite préalable du titulaire des droits, sous réserve des dispositions impératives du droit applicable.

Consultez le fichier [LICENSE](LICENSE) pour connaître les conditions applicables.

## Contact

Pour toute question relative au projet ou pour une demande d'autorisation d'utilisation, contactez le propriétaire du dépôt via son profil GitHub :

**[ALIGregoire](https://github.com/ALIGregoire)**

---

<p align="center">
  <strong>ThermoRTC</strong><br>
  <em>Un outil d'aide à l'analyse thermique des bâtiments adapté au contexte togolais.</em>
</p>
