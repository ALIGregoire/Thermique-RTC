"""Boîtes de dialogue d'aide : guide d'utilisation du logiciel et politique
de confidentialité, accessibles depuis le menu Aide de la fenêtre
principale (voir ui.main_window)."""

from PySide6.QtCore import Qt
from PySide6.QtWidgets import QDialog, QDialogButtonBox, QTextBrowser, QVBoxLayout

from ui.paths import POLITIQUE_CONFIDENTIALITE_PATH

GUIDE_HTML = """
<h2>Guide d'utilisation de ThermoRTC</h2>
<p>ThermoRTC vous accompagne, étape par étape, dans la vérification de la
conformité thermique réglementaire (RTC) d'un bâtiment. Voici le
déroulement d'un projet, dans l'ordre où le logiciel le propose.</p>

<h3>1. Créer ou ouvrir un projet</h3>
<p>Depuis l'écran d'accueil, cliquez sur <b>Nouveau projet</b> pour créer un
projet vierge (nom et emplacement du fichier <code>.trm</code>), ou sur
<b>Ouvrir un projet</b> pour reprendre un projet existant. La liste des
projets récents est disponible dans le <b>Gestionnaire de projets</b>.</p>

<h3>2. Données générales</h3>
<p>Choisissez la <b>région</b> du projet en cliquant directement sur la
carte du Togo, puis la <b>localité</b>. La <b>zone climatique</b>
correspondante est déterminée automatiquement. Renseignez ensuite l'usage
du bâtiment (résidentiel, tertiaire...) et le <b>TGBV</b> (taux global de
baies vitrées).</p>

<h3>3. Données du projet</h3>
<p>Complétez les informations administratives du projet : maître
d'ouvrage, signataire, désignation de l'ouvrage, etc. Ces informations
apparaîtront sur la fiche technique finale.</p>

<h3>4. Éléments d'enveloppe</h3>
<p>Décrivez ensuite, page par page, les parois de l'enveloppe du
bâtiment :</p>
<ul>
<li><b>Toitures</b></li>
<li><b>Murs extérieurs</b></li>
<li><b>Planchers sur sol plein</b></li>
<li><b>Planchers sur pilotis</b></li>
<li><b>Baies vitrées</b> (fenêtres, portes-fenêtres...) : dimensions,
vitrage, cadre, protection solaire éventuelle. Le coefficient thermique
Uw et le facteur solaire sont calculés automatiquement à partir de ces
informations, et utilisés pour la vérification de conformité.</li>
</ul>
<p>Pour chaque paroi, ajoutez les couches de matériaux qui la composent :
le logiciel calcule alors la résistance thermique et le coefficient de
transmission (U) correspondants.</p>

<h3>5. Fiche technique</h3>
<p>Une fois les données saisies, la page <b>Fiche technique</b> présente
la synthèse de la conformité du bâtiment aux exigences réglementaires
(seuils de la zone climatique concernée), et permet de générer le
<b>rapport PDF</b> final.</p>

<h3>Navigation</h3>
<p>Utilisez le ruban en haut de la fenêtre pour passer d'une section à
l'autre, ou les boutons <b>Précédent</b> / <b>Suivant</b> en bas de
chaque page. Le menu <b>Projet</b> permet à tout moment de créer, ouvrir,
enregistrer ou enregistrer sous un projet.</p>
"""


class GuideDialog(QDialog):
    """Fenêtre affichant le guide d'utilisation du logiciel."""

    def __init__(self, parent=None) -> None:
        super().__init__(parent)
        self.setWindowTitle("Guide d'utilisation - ThermoRTC")
        self.resize(640, 640)
        layout = QVBoxLayout(self)

        contenu = QTextBrowser()
        contenu.setOpenExternalLinks(True)
        contenu.setHtml(GUIDE_HTML)
        layout.addWidget(contenu)

        boutons = QDialogButtonBox(QDialogButtonBox.Close)
        boutons.button(QDialogButtonBox.Close).setText("Fermer")
        boutons.rejected.connect(self.reject)
        boutons.accepted.connect(self.accept)
        boutons.button(QDialogButtonBox.Close).clicked.connect(self.accept)
        layout.addWidget(boutons)


class PolitiqueConfidentialiteDialog(QDialog):
    """Fenêtre affichant la politique de confidentialité du logiciel."""

    def __init__(self, parent=None) -> None:
        super().__init__(parent)
        self.setWindowTitle("Politique de confidentialité - ThermoRTC")
        self.resize(600, 600)
        layout = QVBoxLayout(self)

        contenu = QTextBrowser()
        try:
            texte = POLITIQUE_CONFIDENTIALITE_PATH.read_text(encoding="utf-8")
        except OSError:
            texte = (
                "Le fichier POLITIQUE_CONFIDENTIALITE.txt est introuvable.\n"
                "ThermoRTC fonctionne entièrement hors connexion et ne collecte "
                "ni ne transmet aucune donnée : toutes vos données de projet "
                "restent stockées localement sur votre ordinateur."
            )
        contenu.setPlainText(texte)
        contenu.setLineWrapMode(QTextBrowser.WidgetWidth)
        layout.addWidget(contenu)

        boutons = QDialogButtonBox(QDialogButtonBox.Close)
        boutons.button(QDialogButtonBox.Close).setText("Fermer")
        boutons.rejected.connect(self.reject)
        boutons.accepted.connect(self.accept)
        boutons.button(QDialogButtonBox.Close).clicked.connect(self.accept)
        layout.addWidget(boutons)
