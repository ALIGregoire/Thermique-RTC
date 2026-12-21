# ThermoRTC

Logiciel d'aide à la conformité RTC (Réglementation Thermique de
Construction) — fonctionne sous **Windows**, **Linux** et **macOS**.

Le programme lui-même (écrit en Python/PySide6) est entièrement
multiplateforme. Seule la méthode d'installation diffère selon votre
système.

## Référentiel réglementaire togolais et UEMOA

ThermoRTC s'appuie désormais sur les textes suivants, avec une séparation explicite entre exigences énergétiques et autres exigences du bâtiment.

### Textes principaux pour l'efficacité énergétique

1. **Togo — Arrêté interministériel n°731/MUHRF/MMRE/MERF/MATDCC du 23 août 2024**, publié au Journal officiel de la République togolaise du 28 octobre 2024 (n°108 bis). Il fixe les exigences minimales d'efficacité énergétique des bâtiments, le champ d'application, les procédures d'inspection et les méthodes d'évaluation.
   - [Journal officiel togolais – arrêté 731 et annexe](https://service-public.gouv.tg/documents/noUserFileDownload?id=1id72004xx50d&storage=files)
   - [Page du ministère de l'Urbanisme](https://urbanisme.gouv.tg/arrete-interminteriel-%E2%84%96731-muhrf-mmre-merf-matdcg-fixant-les-mesures-defficacite-energetique-dans-les-constructions-de-batiments/)
2. **UEMOA — Directive n°05/2020/CM/UEMOA du 26 juin 2020**, relative aux mesures d'efficacité énergétique dans la construction de bâtiments. Son guide contient les tableaux détaillés des coefficients U, du facteur solaire, du ROM, des performances minimales des climatiseurs, de l'éclairage, de l'approche par compromis et des méthodes de calcul.
   - [Directive UEMOA 05/2020 et annexes (PDF)](https://www.dge.ci/sites/default/files/tableau/TEXTES%20COMMUNAUTAIRES%20CLASSSIFIES/UEMOA/DIRECTIVE/Directive%20N%C2%B005_2020_CM_UEMOA%20fixant%20des%20mesures%20d%E2%80%99efficacit%C3%A9%20%C3%A9nerg%C3%A9tique%20dans%20la%20construction%20de%20b%C3%A2timents%20dans%20l%27UEMOA%20avec%20Annexes.pdf)

### Périmètre et seuils

L'arrêté togolais vise les bâtiments résidentiels, publics et commerciaux neufs ainsi que les bâtiments existants faisant l'objet d'une rénovation majeure (intervention modifiant au moins 10 % des caractéristiques thermo-physiques et de la performance énergétique). Les seuils de surface utile sont de **100 m² pour le résidentiel** et **500 m² pour les autres secteurs**. L'arrêté prévoit des exceptions, notamment pour certains bâtiments patrimoniaux, militaires, provisoires, industriels et agricoles.

Le guide présente sept codes climatiques (0A, 1A, 2A, 3A, 0B, 1B, 2B). La carte UEMOA identifie les zones 0A, 1A et 2A dans les régions méridionales et côtières incluant le Togo; le guide togolais décrit également un climat 3A de transition et des montagnes. Le code doit être confirmé à partir du zonage officiel applicable à la parcelle. **ThermoRTC ne déduit pas automatiquement la zone à partir de la région administrative**, car la carte consultée ne fournit pas une correspondance suffisamment précise au niveau des communes/parcelles.

### Exigences intégrées dans le moteur réglementaire

- **Approche prescriptive – enveloppe** : U maximal des toitures, murs extérieurs et vitrages, facteur solaire maximal de 0,82, ROM moyen et ROM des façades sud/est/ouest selon le code climatique.
- **Vitrages** : tableau 4 de U maximal des vitrages nus selon le type, la lame d'air, la menuiserie et la position verticale/horizontale. Le guide précise que le U de la fenêtre complète et son facteur solaire doivent être fournis par le fabricant.
- **Climatisation** : EER minimal selon le type d'appareil et sa puissance frigorifique; calcul EER = puissance frigorifique / puissance électrique. Le guide cite ISO 11855-4 pour le calcul des charges thermiques.
- **Éclairage** : densité de puissance maximale par catégorie d'espace; DPE = puissance d'éclairage installée / aire de plancher de la zone.
- **Approche par compromis** : U-eq et ROM-eq avec les seuils du tableau 7; les exigences prescriptives d'éclairage et de climatisation restent applicables.
- **Méthode de performance** : simulation énergétique dynamique du bâtiment proposé, dont la consommation annuelle doit être inférieure ou égale au budget du bâtiment modèle.
- **Énergies renouvelables** : au moins 10 % de la demande d'eau chaude sanitaire pour les catégories visées à l'article 17; au moins 5 % de la demande d'électricité pour les bâtiments publics d'administration, universités et hôpitaux visés à l'article 18.
- **Ventilation** : recommandations de ventilation naturelle et permanente, au moins un ouvrant ou une bouche d'air neuf par pièce principale, circulation de l'air des pièces principales vers les pièces secondaires, aération quotidienne de 10 minutes et ventilation nocturne privilégiée en période chaude. Ces éléments sont des recommandations du guide, pas des seuils chiffrés de conformité.

Les données structurées et les fonctions de calcul correspondantes se trouvent dans `data/reglementation_togo.json` et `service/reglementation_togo.py`.

### Textes togolais connexes à ne pas confondre avec le règlement thermique

- **Arrêté n°725/2024** : substances présentant des risques pour la santé dans les matériaux de construction et équipements électriques/électroniques. Les tôles en amiante-ciment ont été retirées du catalogue de matériaux.
- **Arrêté n°729/2024** : classification et essais de réaction au feu des matériaux de construction.
- **Arrêté n°730/2024** : sécurité contre les risques d'incendie et de panique dans les ERP, IGH, ICPE et bâtiments d'habitation.
- **UEMOA — Directive n°04/2020/CM/UEMOA** : étiquetage énergétique des lampes électriques et appareils électroménagers neufs.

Ces textes connexes sont référencés dans le jeu de données réglementaire, mais leurs contrôles détaillés ne sont pas assimilés à une vérification thermique.

### Limites actuelles et statut des résultats

Le moteur a commencé à remplacer les anciennes références marocaines par les seuils togolais/UEMOA et n'utilise plus le TGBV comme variable réglementaire. **Toutefois, l'application n'est pas encore une vérification complète de l'arrêté 731** : l'interface de saisie des surfaces de façades et ouvertures (ROM), des zones d'éclairage, des équipements de climatisation, des besoins d'eau chaude et des apports renouvelables reste à compléter. La sélection climatique doit être confirmée pour chaque projet. Les valeurs U et FS des fenêtres doivent être confirmées par les fiches fabricant.

Les tableaux 4 et 6 de l'extraction numérique du Journal officiel togolais comportent quelques cellules illisibles ou manquantes. Les valeurs détaillées ont été croisées avec la directive UEMOA 05/2020; elles doivent être revérifiées visuellement sur les originaux avant de présenter un dossier comme réglementairement complet.

ThermoRTC est un outil d'aide au calcul et à la préparation des fiches. Il n'est pas, à ce stade, un logiciel officiellement agréé, un organisme de contrôle ou un certificateur. Le certificat de performance énergétique est délivré par les services compétents de l'État après inspection et approbation du rapport par les organes habilités.

---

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


## Visualisation 3D et approche performantielle expérimentale

### Visualisation 3D
- La coupe 3D des parois affiche les couches et matériaux saisis, avec rotation et zoom.
- Une page « Vue 3D » propose en plus une maquette volumétrique paramétrique du bâtiment (longueur, largeur, hauteur et ouvertures).
- La maquette volumétrique est indicative : elle n'est pas encore reconstruite automatiquement à partir des plans ni utilisée pour les calculs réglementaires.

### Pré-évaluation énergétique horaire
La page « Approche performantielle » contient un modèle thermique mono-zone 1R1C à pas horaire. Elle compare un bâtiment étudié et un bâtiment de référence soumis au même fichier météo annuel et aux mêmes hypothèses d'usage.

Le CSV météo doit contenir exactement 8760 ou 8784 lignes de données et les colonnes :
- `outdoor_temp_c` : température extérieure horaire en °C (valeurs négatives autorisées);
- `solar_w_m2` : rayonnement solaire horizontal en W/m² (facultatif, nul par défaut).

Les paramètres thermiques demandés sont les conductances de transmission, le taux de renouvellement d'air, la capacité thermique effective, les apports internes, l'aire solaire équivalente et les COP des systèmes. Le résultat porte uniquement sur l'électricité estimée pour le chauffage et le refroidissement (HVAC) : il n'inclut pas l'éclairage, l'eau chaude sanitaire, les ventilateurs/pompes ni les autres usages électriques.

**Limite essentielle :** ce modèle 1R1C est une pré-évaluation pédagogique et comparative, pas un moteur de simulation dynamique officiellement approuvé. Il ne remplace pas le bâtiment de référence défini par les textes, les fichiers climatiques de référence, la modélisation multi-zone, les profils horaires réglementaires, ni une simulation validée selon les normes applicables. Le résultat ne doit pas être présenté comme une preuve de conformité à la méthode de performance de l'arrêté 731/2024. Une intégration EnergyPlus ou d'un autre moteur reconnu et approuvé, avec génération/validation du modèle de référence, reste nécessaire avant tout usage réglementaire.
