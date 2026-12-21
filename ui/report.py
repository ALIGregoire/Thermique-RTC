from html import escape

from PySide6.QtCore import QPointF, QRectF, QSizeF, Qt
from PySide6.QtGui import QColor, QFont, QPageLayout, QPageSize, QPainter, QTextDocument
from PySide6.QtCore import QMarginsF
from PySide6.QtPrintSupport import QPrintDialog, QPrinter
from PySide6.QtWidgets import QFileDialog, QHBoxLayout, QPushButton, QTextEdit

from database.db import ProjetThermique
from service.conformite import seuil_pour
from service.projet_service import (
    statut_global,
    synthese_reglementaire,
    valeur_projet,
    verifier_element,
)
from ui.helpers import ensure_ouvrage, fa_icon, format_zone
from ui.widgets import MessageBanner, SectionPage

from docx import Document
from docx.enum.table import WD_ROW_HEIGHT_RULE, WD_TABLE_ALIGNMENT, WD_CELL_VERTICAL_ALIGNMENT
from docx.enum.section import WD_ORIENT
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml.ns import qn
from docx.oxml import OxmlElement
from docx.shared import Emu, Pt, RGBColor, Twips


VERT = "A8C94A"
BLEU = "EAF2F9"
POLICE = "Arial"
LARGEURS_TWIPS = [3969, 2268, 2268, 2154]
COULEUR_OUI = "166534"
COULEUR_NON = "991B1B"
COULEUR_INDETERMINE = "92400E"
VERT_CLAIR = "EAF2CC"
FOND_OUI = "DCFCE7"
FOND_NON = "FEE2E2"
FOND_INDETERMINE = "FEF3C7"


def _ombrer_cellule(cell, couleur_hex: str) -> None:
    """Applique une couleur de fond a une cellule de tableau Word (non expose
    directement par python-docx, necessite une manipulation XML de bas niveau)."""
    tc_pr = cell._tc.get_or_add_tcPr()
    for ancien in tc_pr.findall(qn("w:shd")):
        tc_pr.remove(ancien)
    shd = OxmlElement("w:shd")
    shd.set(qn("w:val"), "clear")
    shd.set(qn("w:color"), "auto")
    shd.set(qn("w:fill"), couleur_hex)
    tc_pr.append(shd)


def _bordures_tableau(table) -> None:
    tbl_pr = table._tbl.tblPr
    for ancien in tbl_pr.findall(qn("w:tblBorders")):
        tbl_pr.remove(ancien)
    borders = OxmlElement("w:tblBorders")
    for cote in ("top", "left", "bottom", "right", "insideH", "insideV"):
        b = OxmlElement(f"w:{cote}")
        b.set(qn("w:val"), "single")
        b.set(qn("w:sz"), "4")
        b.set(qn("w:space"), "0")
        b.set(qn("w:color"), "000000")
        borders.append(b)
    tbl_pr.append(borders)


def _figer_ligne(row, hauteur_twips: int = 369) -> None:
    row.height = Twips(hauteur_twips)
    row.height_rule = WD_ROW_HEIGHT_RULE.AT_LEAST
    tr_pr = row._tr.get_or_add_trPr()
    cant_split = OxmlElement("w:cantSplit")
    tr_pr.append(cant_split)


def _ecrire(cell, morceaux, taille=9, alignement=WD_ALIGN_PARAGRAPH.CENTER, gras=False, couleur=None,
            garder_avec_suivant=False) -> None:
    """Ecrit dans une cellule. `morceaux` = liste de paragraphes ; chaque paragraphe est une
    liste de tuples (texte, gras, couleur_hex|None)."""
    cell.text = ""
    premier = True
    for paragraphe in morceaux:
        para = cell.paragraphs[0] if premier else cell.add_paragraph()
        premier = False
        para.alignment = alignement
        para.paragraph_format.space_before = Pt(0)
        para.paragraph_format.space_after = Pt(0)
        # Garde ensemble une paroi et le détail de sa composition lors d'un saut de page.
        para.paragraph_format.keep_with_next = garder_avec_suivant
        for texte, g, c in paragraphe:
            run = para.add_run(texte)
            run.font.name = POLICE
            run._element.rPr.rFonts.set(qn("w:eastAsia"), POLICE)
            run.font.size = Pt(taille)
            run.bold = bool(g or gras)
            coul = c or couleur or "000000"
            run.font.color.rgb = RGBColor.from_string(coul)
    cell.vertical_alignment = WD_CELL_VERTICAL_ALIGNMENT.CENTER


class ReportPage(SectionPage):
    """Page finale : affiche la fiche technique (formulaire de controle de conformite RTC)
    et permet de l'imprimer ou de l'exporter en PDF/Word, avec la meme mise en page."""

    def __init__(self, projet: ProjetThermique) -> None:
        super().__init__("Fiche technique")
        self.projet = projet
        self._html = ""

        self.banner = MessageBanner()

        boutons = QHBoxLayout()
        boutons.addStretch()
        self.print_button = QPushButton(fa_icon("fa5s.print"), "Imprimer")
        self.export_pdf_button = QPushButton(fa_icon("fa5s.file-pdf"), "Exporter en PDF")
        self.export_word_button = QPushButton(fa_icon("fa5s.file-word"), "Exporter en Word")
        boutons.addWidget(self.print_button)
        boutons.addWidget(self.export_pdf_button)
        boutons.addWidget(self.export_word_button)

        self.document = QTextEdit()
        self.document.setReadOnly(True)

        self.content_layout.addLayout(boutons)
        self.content_layout.addWidget(self.banner)
        self.content_layout.addWidget(self.document)

        self.print_button.clicked.connect(self.imprimer)
        self.export_pdf_button.clicked.connect(self.export_pdf)
        self.export_word_button.clicked.connect(self.export_word)
        self.refresh()


    def _identification(self, ouvrage) -> dict:
        mo, sig = ouvrage.maitreOuvrage, ouvrage.signataire
        return {
            "intitule": ouvrage.intitule or "",
            "emplacement": ouvrage.emplacement or "",
            "mo": [
                ("Nom et Prénom Maître d'ouvrage :", mo.nomPrenom or ""),
                ("Adresse :", mo.adresse or ""),
                ("Email :", mo.email or ""),
                ("Téléphone :", mo.telephone or ""),
            ],
            "type_batiment": ouvrage.usageBatiment or "",
            "sig": [
                ("Nom et Prénom Signataire :", sig.nomPrenom or ""),
                ("Email :", sig.email or ""),
                ("Téléphone :", sig.telephone or ""),
            ],
            "zone": format_zone(ouvrage.zoneClimatique) or "",
        }


    ENTETE_COUCHES = ("Composition (couches)", "Épaisseur (cm)", "Conductivité λ (W/m.K)", "Résistance R (m².K/W)")
    ENTETE_BAIE = ("Composition (vitrage, cadre)", "Surface / longueur", "Coefficient U ou ψ", "Facteur solaire g")

    def _composition_paroi(self, paroi) -> dict:
        """Detail de composition d'une paroi opaque : une ligne par couche (materiau,
        epaisseur, lambda, resistance)."""
        lignes = []
        for numero, couche in enumerate(sorted(paroi.couches, key=lambda c: c.ordre or 0), start=1):
            try:
                resistance = f"{couche.resistance:.3f}"
            except ValueError:
                resistance = "-"
            lignes.append((
                f"{numero}. {couche.materiau.nom or '-'}",
                f"{couche.epaisseur * 100:.1f}",
                f"{couche.materiau._lambda:.3g}",
                resistance,
            ))
        return {
            "entete": self.ENTETE_COUCHES,
            "lignes": lignes,
            "vide": "Aucune couche saisie pour cette paroi.",
        }

    def _composition_baie(self, baie) -> dict:
        """Detail de composition d'une baie vitree : vitrage, cadre, pont thermique du bord
        de vitrage et protection solaire eventuelle."""
        lignes = [
            (
                f"Vitrage : {baie.typeVitrage or '-'}",
                f"{baie.surfaceVitrage:.2f} m²",
                f"U = {baie.coefficientVitrage:.2f}",
                f"g = {baie.facteurSolaireVitrage:.2f}",
            ),
            (
                f"Cadre : {baie.typeCadre or '-'} (largeur {baie.largeurCadre * 100:.1f} cm)",
                f"{baie.surfaceCadre:.2f} m²",
                f"U = {baie.coefficientCadre:.2f}",
                "-",
            ),
            (
                "Pont thermique du bord de vitrage",
                f"{baie.perimetreVitrage:.2f} m",
                f"ψ = {baie.psiVitrage:.3f}",
                "-",
            ),
        ]
        protection = baie.protection or {}
        if protection and float(protection.get("profondeur", 0.0) or 0.0) > 0:
            lignes.append((
                f"Protection solaire : {protection.get('type') or '-'}",
                f"{float(protection['profondeur']):.2f} m",
                "-",
                f"× {baie.facteurReductionProtection:.2f}",
            ))
        return {"entete": self.ENTETE_BAIE, "lignes": lignes, "vide": None}

    def _statut_projet(self, ouvrage) -> dict:
        """Statut global du projet : CONFORME si tous les elements (parois et baies) respectent
        leurs valeurs limites, NON CONFORME si au moins un element depasse sa limite, et
        INDETERMINE si la verification est impossible (rien de saisi, donnees generales ou
        couches incompletes) : on n'affiche pas "non conforme" pour un simple oubli de saisie."""
        groupes = (
            ("Toiture", "toiture", ouvrage.toiture),
            ("Mur", "mur", ouvrage.mur),
            ("Plancher sur sol", "sol", ouvrage.plancher),
            ("Plancher sur pilotis", "pilotis", ouvrage.plancherPilotis),
            ("Baie vitrée", "baie", ouvrage.baie),
        )
        erreur_generale = None
        try:
            seuil_pour(ouvrage.usageBatiment, ouvrage.zoneClimatique)
        except Exception as erreur:
            erreur_generale = str(erreur)

        total = conformes = 0
        non_conformes: dict[str, list[str]] = {}
        incalculables: dict[str, list[str]] = {}

        def noter(groupe: dict, enveloppe: str, element) -> None:
            groupe.setdefault(enveloppe, []).append(element.reference or "(sans référence)")

        for enveloppe, type_element, elements in groupes:
            for element in elements:
                total += 1
                if erreur_generale is not None:
                    noter(incalculables, enveloppe, element)
                    continue
                if type_element != "baie" and not element.couches:
                    noter(incalculables, enveloppe, element)
                    continue
                try:
                    resultat = verifier_element(element, type_element, ouvrage)
                except Exception:
                    noter(incalculables, enveloppe, element)
                    continue
                if resultat.conforme is True:
                    conformes += 1
                elif resultat.conforme is False:
                    noter(non_conformes, enveloppe, element)
                else:
                    noter(incalculables, enveloppe, element)

        def texte(groupe: dict) -> str:
            return " ; ".join(f"{env} : {', '.join(refs)}" for env, refs in groupe.items())

        details = []
        if non_conformes:
            etat, libelle = "non_conforme", "HORS SEUILS INDICATIFS"
            couleur, fond = COULEUR_NON, FOND_NON
        elif total == 0:
            etat, libelle = "indetermine", "INDÉTERMINÉ"
            couleur, fond = COULEUR_INDETERMINE, FOND_INDETERMINE
            details.append("Aucune paroi ni baie vitrée n'a été saisie.")
        elif erreur_generale is not None:
            etat, libelle = "indetermine", "INDÉTERMINÉ"
            couleur, fond = COULEUR_INDETERMINE, FOND_INDETERMINE
            details.append(f"Données générales incomplètes ou invalides : {erreur_generale}")
        elif incalculables:
            etat, libelle = "indetermine", "INDÉTERMINÉ"
            couleur, fond = COULEUR_INDETERMINE, FOND_INDETERMINE
            details.append("Vérification impossible (couches ou données manquantes) — "
                           + texte(incalculables) + ".")
        else:
            etat, libelle = "conforme", "DANS LES SEUILS INDICATIFS"
            couleur, fond = COULEUR_OUI, FOND_OUI
        return {
            "etat": etat, "libelle": libelle, "couleur": couleur, "fond": fond,
            "total": total, "conformes": conformes, "details": details,
        }

    def _gabarit_categories(self, ouvrage) -> list[dict]:
        """Construit les blocs du gabarit reglementaire (meme structure que le formulaire
        papier fourni par l'utilisateur) : pour chaque categorie (Toiture, Murs, Planchers,
        Fenetres U, Fenetres FS), une liste de lignes construites a partir des VRAIES donnees
        saisies dans le logiciel. Chaque ligne est un dict : description, valeur projet,
        valeur limite, conformite et, pour les parois opaques, le detail de composition
        des couches (`composition`, None pour les baies)."""
        try:
            seuils = seuil_pour(ouvrage.usageBatiment, ouvrage.zoneClimatique)
        except Exception:
            seuils = {}

        def lignes_paroi(elements, type_element):
            lignes = []
            for element in elements:
                try:
                    resultat = verifier_element(element, type_element, ouvrage)
                    valeur = valeur_projet(element, type_element)
                    conforme = resultat.conforme
                    limite = resultat.valeur_limite
                except Exception:
                    valeur, conforme, limite = None, False, None
                lignes.append({
                    "description": element.reference,
                    "valeur": f"{valeur:.2f}" if valeur is not None else "-",
                    "limite": f"{limite:.2f}" if limite is not None else "-",
                    "conforme": conforme,
                    "composition": self._composition_paroi(element),
                })
            return lignes

        lignes_fenetres_u = []
        lignes_fenetres_fs = []
        for baie in ouvrage.baie:
            vitrage_simple = "simple" in (baie.typeVitrage or "").lower()
            cle_u = "u_vitrage_simple_max" if vitrage_simple else "u_vitrage_double_max"
            limite_u = seuils.get(cle_u)
            u_disponible = baie.coefficient > 0
            conforme_u = None if not u_disponible or limite_u is None else baie.coefficient <= limite_u
            lignes_fenetres_u.append({
                "description": f"{baie.reference} ({baie.orientation})",
                "valeur": f"{baie.coefficient:.2f}" if u_disponible else "N/D",
                "limite": f"{limite_u:.2f}" if limite_u is not None else "-",
                "conforme": conforme_u,
                "composition": self._composition_baie(baie),
            })
            limite_fs = seuils.get("fs_max")
            fs_disponible = baie.facteurSolaire > 0
            conforme_fs = None if not fs_disponible or limite_fs is None else baie.facteurSolaire <= limite_fs
            lignes_fenetres_fs.append({
                "description": f"{baie.reference} ({baie.orientation})",
                "valeur": f"{baie.facteurSolaire:.2f}" if fs_disponible else "N/D",
                "limite": f"{limite_fs:.2f}" if limite_fs is not None else "-",
                "conforme": conforme_fs,
                "composition": None,
            })

        categories = [
            {
                "titre": "Toiture : Coefficient de transmission thermique (U) [W/(m².K)]",
                "lignes": lignes_paroi(ouvrage.toiture, "toiture"),
            },
            {
                "titre": "Murs extérieurs : Coefficient de transmission thermique (U) [W/(m².K)]",
                "lignes": lignes_paroi(ouvrage.mur, "mur"),
            },
            {
                "titre": "Planchers sur sol plein : Résistance thermique (R) [m².K/W]",
                "lignes": lignes_paroi(ouvrage.plancher, "sol"),
            },
            {
                "titre": "Planchers sur pilotis : Résistance thermique (R) [m².K/W]",
                "lignes": lignes_paroi(ouvrage.plancherPilotis, "pilotis"),
            },
            {
                "titre": "Baies vitrées : Coefficient de transmission thermique (U) [W/(m².K)]",
                "lignes": lignes_fenetres_u,
            },
            {
                "titre": "Baies vitrées : Facteur solaire (FS)",
                "lignes": lignes_fenetres_fs,
            },
        ]
        return [
            c for c in categories
            if c["lignes"] or not c["titre"].startswith("Planchers")
        ]

    # Recalcule la synthèse réglementaire et actualise la fiche affichée.
    def refresh(self) -> None:
        ouvrage = ensure_ouvrage(self.projet)
        try:
            resultats = synthese_reglementaire(ouvrage)
            conforme = statut_global(ouvrage)
        except Exception:
            resultats = []
            conforme = False

        self._ouvrage = ouvrage
        self._resultats = resultats
        self._conforme = conforme
        self._categories_gabarit = self._gabarit_categories(ouvrage)
        self._statut = self._statut_projet(ouvrage)
        self._html = self._construire_html(ouvrage, self._categories_gabarit, self._statut)
        self.document.setHtml(self._html)

    # Construit le tableau HTML de la fiche et ses détails de composition.
    def _construire_html(self, ouvrage, categories, statut=None) -> str:
        # Les attributs HTML simples sont mieux rendus par Qt à l'écran et à l'impression.
        statut = statut or self._statut_projet(ouvrage)
        ident = self._identification(ouvrage)
        e = escape
        total = sum(LARGEURS_TWIPS)
        largeurs = [f"{100 * w / total:.1f}%" for w in LARGEURS_TWIPS]

        def bloc(paires) -> str:
            return "<br>".join(f"{e(lib)} {e(val)}".rstrip() for lib, val in paires)

        td = 'style="border:1px solid #000000; padding:4px;"'
        td_detail = 'style="border:1px solid #000000; padding:2px 4px;"'
        petit = "font-size:8pt;"
        lignes = [
            f'<tr><td colspan="4" bgcolor="#FFF3CD" style="border:1px solid #92400E; padding:6px;">'
            f'<b>AVERTISSEMENT :</b> cette fiche compare les éléments saisis aux prescriptions de l’arrêté togolais n°731/2024 et de la directive UEMOA n°05/2020. '
            f'Elle ne vérifie pas encore toutes les exigences du bâtiment (ROM, éclairage, climatisation, énergies renouvelables et domaine d’application) et ne constitue pas un certificat de performance énergétique. '
            f'Le certificat officiel relève des experts/structures agréés et des services compétents de l’État.</td></tr>',
            f'<tr><td colspan="4" bgcolor="#{VERT}" align="center" {td}>'
            f'<b><span style="font-size:12pt;">Identification du projet</span></b></td></tr>',
            f'<tr><td colspan="2" {td}>Intitulé : {e(ident["intitule"])}</td>'
            f'<td colspan="2" {td}>Emplacement : {e(ident["emplacement"])}</td></tr>',
            f'<tr><td colspan="2" {td}>{bloc(ident["mo"])}</td>'
            f'<td colspan="2" valign="middle" {td}>Type de bâtiment : {e(ident["type_batiment"])}</td></tr>',
            f'<tr><td colspan="2" {td}>{bloc(ident["sig"])}</td>'
            f'<td colspan="2" valign="middle" {td}>Zone climatique : {e(ident["zone"])}</td></tr>',
            f'<tr><td width="{largeurs[0]}" bgcolor="#{VERT}" align="center" {td}><b>Description</b></td>'
            f'<td width="{largeurs[1]}" bgcolor="#{VERT}" align="center" {td}><b>Valeur projet</b></td>'
            f'<td width="{largeurs[2]}" bgcolor="#{VERT}" align="center" {td}><b>Limite du référentiel togolais/UEMOA</b></td>'
            f'<td width="{largeurs[3]}" bgcolor="#{VERT}" align="center" {td}><b>Résultat indicatif</b></td></tr>',
        ]
        for categorie in categories:
            lignes.append(
                f'<tr><td colspan="4" bgcolor="#{BLEU}" {td}><b>{e(categorie["titre"])}</b></td></tr>'
            )
            if not categorie["lignes"]:
                lignes.append(f'<tr>{"".join(f"<td {td}>&nbsp;</td>" for _ in range(4))}</tr>')
            for ligne in categorie["lignes"]:
                conf = ligne["conforme"]
                couleur = COULEUR_OUI if conf is True else COULEUR_NON if conf is False else COULEUR_INDETERMINE
                composition = ligne["composition"]
                debut_gras, fin_gras = ("<b>", "</b>") if composition is not None else ("", "")
                lignes.append(
                    "<tr>"
                    f'<td align="center" {td}>{debut_gras}{e(ligne["description"])}{fin_gras}</td>'
                    f'<td align="center" {td}>{e(ligne["valeur"])}</td>'
                    f'<td align="center" {td}>{e(ligne["limite"])}</td>'
                    f'<td align="center" {td}><b><span style="color:#{couleur};">'
                    f'{"Dans les seuils" if conf is True else "Hors seuils" if conf is False else "Non évalué"}</span></b></td>'
                    "</tr>"
                )
                if composition is None:
                    continue
                lignes.append(
                    "<tr>" + "".join(
                        f'<td align="{"left" if i == 0 else "center"}" bgcolor="#{VERT_CLAIR}" {td_detail}>'
                        f'<b><span style="{petit}">{e(titre)}</span></b></td>'
                        for i, titre in enumerate(composition["entete"])
                    ) + "</tr>"
                )
                if not composition["lignes"] and composition["vide"]:
                    lignes.append(
                        f'<tr><td colspan="4" align="center" {td_detail}>'
                        f'<span style="{petit}"><i>{e(composition["vide"])}</i></span></td></tr>'
                    )
                for textes in composition["lignes"]:
                    lignes.append(
                        "<tr>" + "".join(
                            f'<td align="{"left" if i == 0 else "center"}" {td_detail}>'
                            f'<span style="{petit}">{e(texte)}</span></td>'
                            for i, texte in enumerate(textes)
                        ) + "</tr>"
                    )

        lignes.append(
            f'<tr><td colspan="4" bgcolor="#{BLEU}" {td}><b>Statut global du projet</b></td></tr>'
        )
        lignes.append(
            f'<tr><td colspan="2" valign="middle" {td}><b>Comparaison au référentiel indicatif (non officiel au Togo)</b></td>'
            f'<td colspan="2" align="center" valign="middle" bgcolor="#{statut["fond"]}" {td}>'
            f'<b><span style="font-size:12pt; color:#{statut["couleur"]};">{e(statut["libelle"])}</span></b></td></tr>'
        )
        for detail in statut["details"]:
            lignes.append(f'<tr><td colspan="4" {td}>{e(detail)}</td></tr>')

        return f"""
        <html><head><style>
            body {{ font-family: '{POLICE}', 'Liberation Sans', sans-serif; font-size: 9pt; color: #000000; }}
            table {{ border-collapse: collapse; }}
        </style></head>
        <body>
        <table width="100%" cellspacing="0" cellpadding="0" border="0"
               style="border-collapse:collapse; border:1px solid #000000;">
            {"".join(lignes)}
        </table>
        </body></html>
        """

    def _document_impression(self) -> QTextDocument:
        document = QTextDocument()
        document.setDocumentMargin(0)
        document.setHtml(self._html)
        return document

    def _configurer_page(self, printer: QPrinter) -> None:
        printer.setPageLayout(
            QPageLayout(QPageSize(QPageSize.A4), QPageLayout.Portrait, QMarginsF(10, 12, 10, 12), QPageLayout.Millimeter)
        )

    # Envoie la fiche mise en page vers l'imprimante.
    def imprimer(self) -> None:
        self.banner.clear()
        try:
            printer = QPrinter(QPrinter.HighResolution)
            self._configurer_page(printer)
            dialogue = QPrintDialog(printer, self)
            dialogue.setWindowTitle("Imprimer la fiche technique")
            if dialogue.exec() != QPrintDialog.Accepted:
                return
            self._imprimer_document(printer, filigrane=False)
            self.banner.show_message("Impression envoyée à l'imprimante.", kind="success")
        except Exception as erreur:
            self.banner.show_message(
                f"Impossible d'imprimer la fiche technique : {erreur}\n"
                "Vérifiez qu'une imprimante est bien installée et configurée sur cet ordinateur."
            )

    # Exporte la fiche au format PDF.
    def export_pdf(self) -> None:
        self.banner.clear()
        path, _ = QFileDialog.getSaveFileName(self, "Exporter en PDF", "fiche_technique.pdf", "PDF (*.pdf)")
        if not path:
            return
        if not path.lower().endswith(".pdf"):
            path += ".pdf"
        try:
            printer = QPrinter(QPrinter.HighResolution)
            printer.setOutputFormat(QPrinter.PdfFormat)
            self._configurer_page(printer)
            printer.setOutputFileName(path)
            self._imprimer_document(printer, filigrane=True)
            self.banner.show_message(f"Fiche technique exportée : {path}", kind="success")
        except Exception as erreur:
            self.banner.show_message(f"Impossible d'exporter la fiche technique en PDF : {erreur}")

    # Cette échelle adapte le rapport conçu à 96 ppp à la résolution de l'imprimante.
    REFERENCE_PPP = 96.0

    def _imprimer_document(self, printer: QPrinter, filigrane: bool) -> None:
        document = self._document_impression()
        echelle = printer.resolution() / self.REFERENCE_PPP
        zone = printer.pageRect(QPrinter.DevicePixel)
        taille_page = QSizeF(zone.width() / echelle, zone.height() / echelle)
        document.setPageSize(taille_page)

        conforme_global = False
        if filigrane:
            try:
                conforme_global = self._statut_projet(ensure_ouvrage(self.projet))["etat"] == "conforme"
            except Exception:
                conforme_global = False

        painter = QPainter(printer)
        try:
            painter.scale(echelle, echelle)
            for numero_page in range(max(1, document.pageCount())):
                if numero_page > 0:
                    printer.newPage()
                haut = numero_page * taille_page.height()
                painter.save()
                painter.translate(0, -haut)
                document.drawContents(painter, QRectF(0, haut, taille_page.width(), taille_page.height()))
                painter.restore()
                if filigrane:
                    painter.save()
                    self._dessiner_filigrane(
                        painter, QRectF(0, 0, taille_page.width(), taille_page.height()), conforme_global
                    )
                    painter.restore()
        finally:
            painter.end()

    def _dessiner_filigrane(self, painter: QPainter, page_rect: QRectF, conforme: bool) -> None:
        texte = "Évaluation indicative"
        couleur = QColor("#15803d") if conforme else QColor("#dc2626")

        angle = -45
        longueur_max = min(page_rect.width(), page_rect.height()) * 1.414 * 0.85

        police = QFont(POLICE)
        police.setBold(True)
        police.setPixelSize(100)
        painter.setFont(police)
        largeur_ref = painter.fontMetrics().horizontalAdvance(texte)
        taille = max(20, int(100 * longueur_max / largeur_ref))
        police.setPixelSize(taille)

        painter.setOpacity(0.35)
        painter.translate(page_rect.center())
        painter.rotate(angle)
        painter.setFont(police)
        painter.setPen(couleur)
        metrics = painter.fontMetrics()
        largeur_texte = metrics.horizontalAdvance(texte)
        painter.drawText(QPointF(-largeur_texte / 2, (metrics.ascent() - metrics.descent()) / 2), texte)

    # Exporte la fiche au format Word.
    def export_word(self) -> None:
        """Exporte la fiche technique au format Word (.docx), identique au formulaire de reference."""
        self.banner.clear()
        path, _ = QFileDialog.getSaveFileName(self, "Exporter en Word", "fiche_technique.docx", "Word (*.docx)")
        if not path:
            return
        if not path.lower().endswith(".docx"):
            path += ".docx"
        try:
            ouvrage = getattr(self, "_ouvrage", None) or ensure_ouvrage(self.projet)
            self.construire_docx(
                ouvrage, self._gabarit_categories(ouvrage), self._statut_projet(ouvrage)
            ).save(path)
            self.banner.show_message(f"Fiche technique exportée : {path}", kind="success")
        except Exception as erreur:
            self.banner.show_message(f"Impossible d'exporter la fiche technique en Word : {erreur}")

    # Assemble les informations du projet dans le document Word.
    def construire_docx(self, ouvrage, categories, statut=None) -> Document:
        statut = statut or self._statut_projet(ouvrage)
        doc = Document()
        section = doc.sections[0]
        section.orientation = WD_ORIENT.PORTRAIT
        section.page_width, section.page_height = Twips(11906), Twips(16838)
        section.top_margin = section.bottom_margin = Twips(680)
        section.left_margin = section.right_margin = Twips(567)

        normal = doc.styles["Normal"]
        normal.font.name = POLICE
        normal.element.rPr.rFonts.set(qn("w:eastAsia"), POLICE)
        normal.font.size = Pt(9)
        normal.paragraph_format.space_after = Pt(0)

        ident = self._identification(ouvrage)
        avertissement = doc.add_paragraph(
            "AVERTISSEMENT : cette fiche compare les éléments saisis aux prescriptions de l’arrêté togolais n°731/2024 et de la directive UEMOA n°05/2020. "
            "Elle ne vérifie pas encore toutes les exigences du bâtiment (ROM, éclairage, climatisation, énergies renouvelables et domaine d’application) et ne constitue pas un certificat de performance énergétique. "
            "Le certificat officiel relève des experts/structures agréés et des services compétents de l’État."
        )
        for run in avertissement.runs:
            run.bold = True
            run.font.color.rgb = RGBColor.from_string("92400E")
        table = doc.add_table(rows=5, cols=4)
        table.alignment = WD_TABLE_ALIGNMENT.CENTER
        table.autofit = False
        _bordures_tableau(table)

        tbl_pr = table._tbl.tblPr
        layout = OxmlElement("w:tblLayout")
        layout.set(qn("w:type"), "fixed")
        tbl_pr.append(layout)
        for gridcol, largeur in zip(table._tbl.tblGrid.findall(qn("w:gridCol")), LARGEURS_TWIPS):
            gridcol.set(qn("w:w"), str(largeur))
        for row in table.rows:
            _figer_ligne(row)
            for cell, largeur in zip(row.cells, LARGEURS_TWIPS):
                cell.width = Twips(largeur)

        def nouvelle_ligne(hauteur: int = 369):
            row = table.add_row()
            _figer_ligne(row, hauteur)
            for cell, largeur in zip(row.cells, LARGEURS_TWIPS):
                cell.width = Twips(largeur)
            return row

        def fusionner(row, debut, fin):
            return row.cells[debut].merge(row.cells[fin])

        def paragraphes(paires):
            return [[(f"{lib} ", False, None), (val, False, None)] for lib, val in paires]

        r0 = table.rows[0]
        _figer_ligne(r0, 454)
        c = fusionner(r0, 0, 3)
        _ecrire(c, [[("Identification du projet", True, None)]], taille=12)
        _ombrer_cellule(c, VERT)

        r1 = table.rows[1]
        _ecrire(fusionner(r1, 0, 1), [[("Intitulé : ", False, None), (ident["intitule"], False, None)]],
                alignement=WD_ALIGN_PARAGRAPH.LEFT)
        _ecrire(fusionner(r1, 2, 3), [[("Emplacement : ", False, None), (ident["emplacement"], False, None)]],
                alignement=WD_ALIGN_PARAGRAPH.LEFT)

        r2 = table.rows[2]
        _ecrire(fusionner(r2, 0, 1), paragraphes(ident["mo"]), alignement=WD_ALIGN_PARAGRAPH.LEFT)
        _ecrire(fusionner(r2, 2, 3),
                [[("Type de bâtiment : ", False, None), (ident["type_batiment"], False, None)]],
                alignement=WD_ALIGN_PARAGRAPH.LEFT)

        r3 = table.rows[3]
        _ecrire(fusionner(r3, 0, 1), paragraphes(ident["sig"]), alignement=WD_ALIGN_PARAGRAPH.LEFT)
        _ecrire(fusionner(r3, 2, 3),
                [[("Zone climatique : ", False, None), (ident["zone"], False, None)]],
                alignement=WD_ALIGN_PARAGRAPH.LEFT)

        entetes = [["Description"], ["Valeur projet"], ["Limite du référentiel togolais/UEMOA"], ["Résultat indicatif"]]
        for cell, lignes_entete in zip(table.rows[4].cells, entetes):
            _ecrire(cell, [[(t, True, None)] for t in lignes_entete])
            _ombrer_cellule(cell, VERT)

        petit = 8
        for categorie in categories:
            bandeau = fusionner(nouvelle_ligne(), 0, 3)
            _ecrire(bandeau, [[(categorie["titre"], True, None)]], taille=9.5,
                    alignement=WD_ALIGN_PARAGRAPH.LEFT, garder_avec_suivant=True)
            _ombrer_cellule(bandeau, BLEU)
            lignes = categorie["lignes"]
            for ligne in lignes:
                conf = ligne["conforme"]
                composition = ligne["composition"]
                garder = composition is not None
                cells = nouvelle_ligne().cells
                _ecrire(cells[0], [[(ligne["description"], composition is not None, None)]],
                        garder_avec_suivant=garder)
                _ecrire(cells[1], [[(ligne["valeur"], False, None)]], garder_avec_suivant=garder)
                _ecrire(cells[2], [[(ligne["limite"], False, None)]], garder_avec_suivant=garder)
                _ecrire(cells[3], [[("Dans les seuils" if conf is True else "Hors seuils" if conf is False else "Non évalué", True, COULEUR_OUI if conf is True else COULEUR_NON if conf is False else COULEUR_INDETERMINE)]],
                        garder_avec_suivant=garder)
                if composition is None:
                    continue

                cells = nouvelle_ligne(300).cells
                for i, (cell, titre) in enumerate(zip(cells, composition["entete"])):
                    _ecrire(cell, [[(titre, True, None)]], taille=petit, garder_avec_suivant=True,
                            alignement=WD_ALIGN_PARAGRAPH.LEFT if i == 0 else WD_ALIGN_PARAGRAPH.CENTER)
                    _ombrer_cellule(cell, VERT_CLAIR)

                if not composition["lignes"] and composition["vide"]:
                    cell = fusionner(nouvelle_ligne(300), 0, 3)
                    _ecrire(cell, [[(composition["vide"], False, None)]], taille=petit)
                for index, textes in enumerate(composition["lignes"]):
                    derniere = index == len(composition["lignes"]) - 1
                    cells = nouvelle_ligne(300).cells
                    for i, (cell, texte) in enumerate(zip(cells, textes)):
                        _ecrire(cell, [[(texte, False, None)]], taille=petit,
                                garder_avec_suivant=not derniere,
                                alignement=WD_ALIGN_PARAGRAPH.LEFT if i == 0 else WD_ALIGN_PARAGRAPH.CENTER)

            if not lignes:
                for cell in nouvelle_ligne().cells:
                    _ecrire(cell, [[("", False, None)]])

        bandeau = fusionner(nouvelle_ligne(), 0, 3)
        _ecrire(bandeau, [[("Statut global du projet", True, None)]], taille=9.5,
                alignement=WD_ALIGN_PARAGRAPH.LEFT, garder_avec_suivant=True)
        _ombrer_cellule(bandeau, BLEU)

        row = nouvelle_ligne(454)
        _ecrire(fusionner(row, 0, 1), [[("Comparaison au référentiel indicatif (non officiel au Togo)", True, None)]],
                alignement=WD_ALIGN_PARAGRAPH.LEFT, garder_avec_suivant=bool(statut["details"]))
        cell_statut = fusionner(row, 2, 3)
        _ecrire(cell_statut, [[(statut["libelle"], True, statut["couleur"])]], taille=12,
                garder_avec_suivant=bool(statut["details"]))
        _ombrer_cellule(cell_statut, statut["fond"])

        for index, detail in enumerate(statut["details"]):
            cell = fusionner(nouvelle_ligne(), 0, 3)
            _ecrire(cell, [[(detail, False, None)]], alignement=WD_ALIGN_PARAGRAPH.LEFT,
                    garder_avec_suivant=index < len(statut["details"]) - 1)
        return doc
