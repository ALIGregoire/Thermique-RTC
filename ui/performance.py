"""Interface de pré-évaluation par simulation thermique horaire."""
from __future__ import annotations

from pathlib import Path

from PySide6.QtCore import Signal
from PySide6.QtWidgets import (
    QFileDialog, QDoubleSpinBox, QFormLayout, QGroupBox, QHBoxLayout,
    QLabel, QLineEdit, QPushButton, QVBoxLayout,
)

from database.db import ProjetThermique
from service.simulation_dynamique import (
    ModeleThermique, charger_meteo_csv, comparer_au_batiment_reference,
    resultat_vers_dict,
)
from ui.helpers import fa_icon
from ui.widgets import MessageBanner, SectionPage


class PerformancePage(SectionPage):
    """Compare un scénario étudié à un scénario de référence sur une météo annuelle."""

    data_changed = Signal()

    def __init__(self, projet: ProjetThermique) -> None:
        super().__init__("Approche performantielle")
        self.projet = projet
        self.meteo_path = QLineEdit()
        self.meteo_path.setReadOnly(True)
        self.meteo_path.setPlaceholderText("Sélectionnez un CSV météo horaire (8760/8784 lignes)")
        browse = QPushButton(fa_icon("fa5s.folder-open"), "Parcourir")
        browse.clicked.connect(self._choisir_meteo)
        weather_row = QHBoxLayout()
        weather_row.addWidget(self.meteo_path, 1)
        weather_row.addWidget(browse)

        note = QLabel(
            "Cette page réalise une pré-évaluation mono-zone 1R1C à pas horaire. "
            "Les deux scénarios utilisent la même météo et les mêmes hypothèses d'usage. "
            "Le scénario de référence doit être défini à partir du modèle réglementaire "
            "applicable par un professionnel. Le résultat porte uniquement sur le chauffage et le refroidissement (HVAC), pas sur l'éclairage, l'eau chaude, les auxiliaires ou les autres usages. Ce calcul simplifié n'est ni une simulation "
            "dynamique réglementaire approuvée ni un certificat énergétique."
        )
        note.setWordWrap(True)
        note.setObjectName("limitBox")

        common = QGroupBox("Hypothèses communes")
        common_form = QFormLayout(common)
        self.area = self._spin(1, 1000000, 100, 1)
        self.volume = self._spin(1, 10000000, 300, 1)
        self.capacity = self._spin(0.1, 1000000, 20, 1)
        self.gains = self._spin(0, 10000, 0.5, 2)
        self.heat_set = self._spin(5, 25, 20, 1)
        self.cool_set = self._spin(18, 40, 26, 1)
        self.cop_heat = self._spin(0.1, 20, 1, 2)
        self.cop_cool = self._spin(0.1, 20, 2.5, 2)
        common_form.addRow("Aire de plancher (m²)", self.area)
        common_form.addRow("Volume chauffé (m³)", self.volume)
        common_form.addRow("Capacité thermique effective (kWh/K)", self.capacity)
        common_form.addRow("Apports internes moyens (kW)", self.gains)
        common_form.addRow("Consigne chauffage (°C)", self.heat_set)
        common_form.addRow("Consigne refroidissement (°C)", self.cool_set)
        common_form.addRow("COP chauffage", self.cop_heat)
        common_form.addRow("COP refroidissement", self.cop_cool)

        self.proposed = self._model_group("Bâtiment étudié", 120, 0.5, 5)
        self.reference = self._model_group("Bâtiment de référence", 180, 0.8, 3)

        models_row = QHBoxLayout()
        models_row.addWidget(self.proposed["box"], 1)
        models_row.addWidget(self.reference["box"], 1)

        self.banner = MessageBanner()
        self.result = QLabel("Aucune simulation réalisée.")
        self.result.setWordWrap(True)
        self.result.setObjectName("metricLabel")
        run_button = QPushButton(fa_icon("fa5s.play"), "Lancer la comparaison annuelle")
        run_button.setObjectName("primaryButton")
        run_button.clicked.connect(self._simuler)

        self.content_layout.addWidget(note)
        self.content_layout.addLayout(weather_row)
        self.content_layout.addWidget(common)
        self.content_layout.addLayout(models_row)
        self.content_layout.addWidget(run_button)
        self.content_layout.addWidget(self.banner)
        self.content_layout.addWidget(self.result)
        self.content_layout.addStretch()

    @staticmethod
    def _spin(minimum: float, maximum: float, value: float, decimals: int) -> QDoubleSpinBox:
        field = QDoubleSpinBox()
        field.setRange(minimum, maximum)
        field.setDecimals(decimals)
        field.setValue(value)
        field.setSingleStep(0.1 if decimals else 1)
        return field

    def _model_group(self, title: str, transmission: float, ach: float, solar: float) -> dict:
        box = QGroupBox(title)
        form = QFormLayout(box)
        fields = {
            "transmission": self._spin(0, 1000000, transmission, 2),
            "ach": self._spin(0, 20, ach, 2),
            "solar": self._spin(0, 100000, solar, 2),
        }
        form.addRow("Conductance enveloppe Htr (W/K)", fields["transmission"])
        form.addRow("Renouvellement d'air (vol/h)", fields["ach"])
        form.addRow("Aire solaire équivalente (m²)", fields["solar"])
        fields["box"] = box
        return fields

    def _choisir_meteo(self) -> None:
        path, _ = QFileDialog.getOpenFileName(self, "Choisir le fichier météo horaire", "", "Fichiers CSV (*.csv)")
        if path:
            self.meteo_path.setText(path)
            self.banner.clear()

    def _construire_modele(self, fields: dict) -> ModeleThermique:
        return ModeleThermique(
            aire_plancher_m2=self.area.value(),
            volume_m3=self.volume.value(),
            transmission_w_k=fields["transmission"].value(),
            renouvellement_air_vol_h=fields["ach"].value(),
            capacite_thermique_kwh_k=self.capacity.value(),
            apports_internes_kw=self.gains.value(),
            aire_solaire_equivalente_m2=fields["solar"].value(),
            consigne_chauffage_c=self.heat_set.value(),
            consigne_refroidissement_c=self.cool_set.value(),
            cop_chauffage=self.cop_heat.value(),
            cop_refroidissement=self.cop_cool.value(),
        )

    def _simuler(self) -> None:
        try:
            if not self.meteo_path.text():
                raise ValueError("Sélectionnez d'abord un fichier météo annuel.")
            meteo = charger_meteo_csv(Path(self.meteo_path.text()))
            comparaison = comparer_au_batiment_reference(
                self._construire_modele(self.proposed),
                self._construire_modele(self.reference),
                meteo,
            )
            p = comparaison.resultat_propose
            r = comparaison.resultat_reference
            verdict = "inférieure ou égale" if comparaison.scenario_propose_meilleur else "supérieure"
            self.result.setText(
                f"Heures simulées : {p.heures_simulees}\n"
                f"HVAC — bâtiment étudié : {p.energie_hvac_electrique_kwh_m2:.2f} kWh/m².an\n"
                f"HVAC — bâtiment de référence : {r.energie_hvac_electrique_kwh_m2:.2f} kWh/m².an\n"
                f"Écart : {comparaison.ecart_kwh_m2:+.2f} kWh/m².an\n"
                f"Évolution : {comparaison.reduction_pct:+.1f} % (réduction positive)\n"
                f"La consommation HVAC calculée du bâtiment étudié est {verdict} à celui du scénario de référence."
            )
            self.projet.donnees_supplementaires["pre_evaluation_performantielle"] = {
                **resultat_vers_dict(comparaison),
                "fichier_meteo": Path(self.meteo_path.text()).name,
            }
            self.data_changed.emit()
            self.banner.show_message(
                "Calcul terminé. Ce résultat est une pré-évaluation simplifiée et ne constitue pas une preuve réglementaire.",
                kind="success",
            )
        except Exception as erreur:
            self.banner.show_message(str(erreur), kind="error")
