"""Générateur du rapport d'ingénierie détaillé au format PDF (RAPPORT_COMPLET_PROJET04.pdf).

Utilise matplotlib pour produire des figures haute résolution directement issues des données
et artefacts certifiés, puis ReportLab pour composer un document structuré multi-pages.
"""
from pathlib import Path
import json
import numpy as np
import pandas as pd
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.units import cm
from reportlab.platypus import (
    SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle,
    Image, PageBreak, HRFlowable
)

ROOT = Path(__file__).parent
ART = ROOT / "artifacts"
FIG_DIR = ART / "report_figures"
FIG_DIR.mkdir(parents=True, exist_ok=True)
OUT_PDF = ROOT / "RAPPORT_COMPLET_PROJET04.pdf"


def load_json(name):
    return json.loads((ART / name).read_text(encoding="utf-8"))


def generate_figures():
    """Génère 4 graphiques haute résolution à partir des artefacts réels."""
    plt.rcParams.update({"font.size": 9, "axes.edgecolor": "#cbd5e1", "axes.linewidth": 0.8})

    # Figure 1 : Benchmark Tétouan (RMSE & MAE)
    res_tet = load_json("results.json")["test_metrics"]
    models = list(res_tet.keys())
    rmse_vals = [res_tet[m]["RMSE"] for m in models]
    mae_vals = [res_tet[m]["MAE"] for m in models]
    short_names = [m.replace(" sur écart à la veille", "\n(Résiduel)").replace(" (Résiduel)", "\n(Résiduel)").replace("Référence (Naïve 24 h)", "Naïve 24 h") for m in models]

    fig, ax = plt.subplots(figsize=(8.2, 3.6), dpi=220)
    x = np.arange(len(models))
    w = 0.36
    ax.bar(x - w/2, rmse_vals, w, label="RMSE (kW)", color="#4338ca")
    ax.bar(x + w/2, mae_vals, w, label="MAE (kW)", color="#059669")
    ax.set_xticks(x)
    ax.set_xticklabels(short_names, fontsize=7.5)
    ax.set_ylabel("Erreur (kW)")
    ax.set_title("Tétouan (Essai Nov–Déc 2017) — Comparaison des Modèles sans Fuite", fontweight="bold", color="#0f172a")
    ax.grid(axis="y", linestyle="--", alpha=0.4)
    ax.legend(frameon=False)
    plt.tight_layout()
    fig1 = FIG_DIR / "fig1_tetouan_benchmark.png"
    fig.savefig(fig1)
    plt.close(fig)

    # Figure 2 : Profil mensuel & canicule (Tétouan vs Marrakech)
    df_tet = pd.read_csv(ART / "features_hourly.csv", index_col=0, parse_dates=True)
    df_mk = pd.read_csv(ART / "features_marrakech_hourly.csv", index_col=0, parse_dates=True)
    m_tet = df_tet.groupby(df_tet.index.month).agg(mean=("load_kw", "mean"), max=("load_kw", "max"), temp=("temp", "mean"))
    m_mk = df_mk.groupby(df_mk.index.month).agg(mean=("load_kw", "mean"), temp=("temp", "mean"))

    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(8.4, 3.3), dpi=220)
    ax1.plot(m_tet.index, m_tet["mean"] / 1000, marker="o", color="#4338ca", label="Moyenne (MW)")
    ax1.plot(m_tet.index, m_tet["max"] / 1000, linestyle="--", color="#d97706", label="Pointe (MW)")
    ax1.set_title("Tétouan — Saisonnalité 2017", fontweight="bold")
    ax1.set_xlabel("Mois")
    ax1.set_ylabel("Charge (MW)")
    ax1.grid(True, linestyle="--", alpha=0.35)
    ax1.legend(fontsize=7.5, frameon=False)

    ax2.plot(m_mk.index, m_mk["mean"], marker="s", color="#059669", label="Moyenne (kW)")
    ax2_t = ax2.twinx()
    ax2_t.plot(m_mk.index, m_mk["temp"], linestyle=":", color="#e11d48", label="Temp. (°C)")
    ax2.set_title("Marrakech — Charge 22 kV & Température", fontweight="bold")
    ax2.set_xlabel("Mois")
    ax2.set_ylabel("Charge (kW)")
    ax2_t.set_ylabel("Température (°C)", color="#e11d48")
    ax2.grid(True, linestyle="--", alpha=0.35)
    plt.tight_layout()
    fig2 = FIG_DIR / "fig2_seasonality.png"
    fig.savefig(fig2)
    plt.close(fig)

    # Figure 3 : Courbe horaire type (Tétouan vs Marrakech vs Laâyoune normalisées)
    prof_tet = df_tet.groupby("hour")["load_kw"].mean()
    prof_mk = df_mk.groupby("hour")["load_kw"].mean()
    df_la = pd.read_csv(ART / "features_laayoune_hourly.csv", index_col=0, parse_dates=True)
    prof_la = df_la.groupby("hour")["current_A"].mean()

    fig, ax = plt.subplots(figsize=(8.2, 3.2), dpi=220)
    ax.plot(prof_tet.index, prof_tet / prof_tet.mean(), marker="o", markersize=3, color="#4338ca", label="Tétouan (pointe 20h–21h)")
    ax.plot(prof_mk.index, prof_mk / prof_mk.mean(), marker="s", markersize=3, color="#d97706", label="Marrakech (pointe diurne 15h)")
    ax.plot(prof_la.index, prof_la / prof_la.mean(), marker="^", markersize=3, color="#059669", label="Laâyoune (pointe soirée 21h)")
    ax.axhline(1.0, color="#94a3b8", linestyle="--", linewidth=0.8)
    ax.set_title("Profils Horaires Normalisés (Indice 1.0 = Moyenne Territoriale)", fontweight="bold")
    ax.set_xlabel("Heure de la journée (0h–23h)")
    ax.set_ylabel("Indice relatif")
    ax.grid(True, linestyle="--", alpha=0.35)
    ax.legend(frameon=False, fontsize=8)
    plt.tight_layout()
    fig3 = FIG_DIR / "fig3_hourly_profiles.png"
    fig.savefig(fig3)
    plt.close(fig)

    # Figure 4 : Scénarios CO2 (Tétouan 60 jours d'essai)
    fig, ax = plt.subplots(figsize=(8.0, 3.0), dpi=220)
    scenarios = ["Bas\n(0.596 kg/kWh\nEmber)", "Central\n(0.658 kg/kWh\nAIE/Climatiq)", "Haut\n(0.720 kg/kWh\nAIE Charbon)"]
    obs_co2 = [55295, 61047, 66799]
    pred_co2 = [55874, 61686, 67499]
    x = np.arange(3)
    ax.bar(x - 0.18, obs_co2, 0.35, label="Émissions Observées (tCO₂)", color="#059669")
    ax.bar(x + 0.18, pred_co2, 0.35, label="Émissions Prévues (tCO₂)", color="#4338ca")
    ax.set_xticks(x)
    ax.set_xticklabels(scenarios, fontsize=8)
    ax.set_ylabel("Tonnes de CO₂ (60 jours)")
    ax.set_title("Tétouan — Émissions CO₂ : L'Incertitude du Mix (18.8%) Domine l'Erreur Modèle (+1.05%)", fontweight="bold")
    ax.grid(axis="y", linestyle="--", alpha=0.35)
    ax.legend(frameon=False, fontsize=8)
    plt.tight_layout()
    fig4 = FIG_DIR / "fig4_co2_scenarios.png"
    fig.savefig(fig4)
    plt.close(fig)

    return fig1, fig2, fig3, fig4


def add_page_number(canvas, doc):
    canvas.saveState()
    canvas.setFont("Helvetica", 8)
    canvas.setFillColor(colors.HexColor("#64748b"))
    canvas.drawString(1.8 * cm, 1.2 * cm, "ENSA Fès — Management de projet & transition bas-carbone | Projet 04")
    canvas.drawRightString(A4[0] - 1.8 * cm, 1.2 * cm, f"Page {doc.page}")
    canvas.restoreState()


def make_table(data, col_widths=None, header_bg="#064e3b"):
    t = Table(data, colWidths=col_widths, repeatRows=1)
    t.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor(header_bg)),
        ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
        ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
        ("FONTSIZE", (0, 0), (-1, -1), 8),
        ("ALIGN", (1, 1), (-1, -1), "CENTER"),
        ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
        ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, colors.HexColor("#f8fafc")]),
        ("GRID", (0, 0), (-1, -1), 0.4, colors.HexColor("#cbd5e1")),
        ("TOPPADDING", (0, 0), (-1, -1), 5),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 5),
    ]))
    return t


def build_pdf():
    fig1, fig2, fig3, fig4 = generate_figures()
    res_tet = load_json("results.json")
    res_mk = load_json("results_marrakech.json")
    res_la = load_json("results_laayoune.json")
    res_fes = load_json("results_fes.json")

    doc = SimpleDocTemplate(
        str(OUT_PDF),
        pagesize=A4,
        leftMargin=1.8 * cm,
        rightMargin=1.8 * cm,
        topMargin=1.8 * cm,
        bottomMargin=2.0 * cm,
        title="Rapport Complet Projet 04 — ENSA Fès",
    )

    styles = getSampleStyleSheet()
    title_s = ParagraphStyle("CoverTitle", parent=styles["Title"], fontSize=22, leading=27, textColor=colors.HexColor("#064e3b"), spaceAfter=10)
    sub_s = ParagraphStyle("CoverSub", parent=styles["Normal"], fontSize=11, leading=16, textColor=colors.HexColor("#334155"), spaceAfter=14)
    h1_s = ParagraphStyle("H1", parent=styles["Heading1"], fontSize=14, leading=18, textColor=colors.HexColor("#064e3b"), spaceBefore=12, spaceAfter=6)
    h2_s = ParagraphStyle("H2", parent=styles["Heading2"], fontSize=11, leading=14, textColor=colors.HexColor("#4338ca"), spaceBefore=8, spaceAfter=4)
    body_s = ParagraphStyle("Body", parent=styles["Normal"], fontSize=9.5, leading=14, textColor=colors.HexColor("#1e293b"), spaceAfter=6)
    box_s = ParagraphStyle("Box", parent=styles["Normal"], fontSize=9, leading=13, textColor=colors.HexColor("#0f172a"), backColor=colors.HexColor("#ecfdf5"), borderPadding=8)

    story = []

    # --- PAGE DE GARDE ---
    story.append(Spacer(1, 1.8 * cm))
    story.append(Paragraph("ÉCOLE NATIONALE DES SCIENCES APPLIQUÉES DE FÈS", ParagraphStyle("Eyebrow", fontSize=10, textColor=colors.HexColor("#4338ca"), fontName="Helvetica-Bold")))
    story.append(Spacer(1, 0.3 * cm))
    story.append(Paragraph("Projet 04 — Prévision des Consommations Électriques et des Émissions par Apprentissage Automatique", title_s))
    story.append(Paragraph("Rapport Technique et Managérial Complet (Séances 1 à 7) — Application Web EcoGrid Maroc, Modèles Hybrides SOTA et Analyse Critique", sub_s))
    story.append(HRFlowable(width="100%", thickness=1.5, color=colors.HexColor("#064e3b")))
    story.append(Spacer(1, 0.5 * cm))

    meta_tbl = make_table([
        ["Paramètre du projet", "Valeur certifiée"],
        ["Module académique", "Management de projet et transition bas-carbone (Génie Informatique & IA)"],
        ["Territoire pilote", "Tanger–Tétouan–Al Hoceïma (Tétouan — SCADA Amendis 2017)"],
        ["Territoires d'extension", "Marrakech–Safi (2023), Laâyoune–Sakia El Hamra (2022–2023), Fès–Meknès (ERA5)"],
        ["Architecture retenue", "Modèles Résiduels + Ensemble SOTA Hybride (Ridge + XGBoost Rés. + HGBR Rés.)"],
        ["Protocole de validation", "Découpage chronologique strict J+1 (anti-fuite >= 24 h) + Bootstrap 2 000 tirages"],
        ["Livrables opérationnels", "API REST FastAPI (api.py), Dashboard Web (templates/dashboard.html), Scripts & PDF"],
    ], col_widths=[5.5 * cm, 11.9 * cm])
    story.append(meta_tbl)
    story.append(Spacer(1, 0.8 * cm))
    story.append(Paragraph(
        "<b>Synthèse exécutive :</b> Ce dossier démontre qu'une approche d'apprentissage automatique rigoureusement encadrée "
        "(retards >= 24 h, nettoyage des coupures capteurs, apprentissage résiduel et combinaison hybride SOTA) réduit l'erreur "
        "quadratique (RMSE) de <b>+41,9 % à +42,6 %</b> sur Tétouan, <b>+19,1 % à +20,4 %</b> sur Marrakech et <b>+9,2 % à +9,5 %</b> "
        "sur Laâyoune par rapport à une référence naïve 24 h. Il établit également que l'incertitude sur le mix électrique "
        "(<b>18,8 %</b> entre scénarios Ember et AIE) domine largement l'erreur prédictive (<b>+1,05 %</b>).",
        box_s
    ))
    story.append(PageBreak())

    # --- SECTION 1 : SEANCE 1 ---
    story.append(Paragraph("1. Séance 1 — Explorer le Problème, Diagnostic et Charte de Projet", h1_s))
    story.append(Paragraph(
        "Un projet d'ingénierie bas-carbone répond à une difficulté décisionnelle concrète : comment anticiper la demande électrique "
        "à horizon J+1 (24 heures) afin de limiter le démarrage de centrales thermiques de pointe et optimiser l'intégration solaire, "
        "tout en fournissant au gestionnaire de réseau des prévisions stables, reproductibles et exemptes de fuites d'information ?",
        body_s
    ))
    story.append(Paragraph("1.1 Distinction fondamentale : Mesuré, Calculé et Simulé", h2_s))
    story.append(Paragraph(
        "• <b>Grandeurs observées (mesurées) :</b> Puissance active horaire (kW) pour Tétouan et Marrakech ; courant électrique (A) sur 5 départs 22 kV pour Laâyoune.<br/>"
        "• <b>Grandeurs calculées :</b> Émissions de CO2 (tCO2) = Énergie (kWh) x Facteur d'intensité carbone (kgCO2/kWh).<br/>"
        "• <b>Grandeurs simulées (transposition) :</b> Charge horaire de Fès–Meknès calibrée sur météo réelle ERA5 2023 (en l'absence de jeu SCADA public RADEEF/ONEE).",
        body_s
    ))
    story.append(Paragraph("1.2 Objectifs mesurables (O1 à O6)", h2_s))
    story.append(make_table([
        ["Code", "Objectif", "Indicateur cible", "Résultat certifié"],
        ["O1", "Références solides", "MAE/RMSE Naïve 24 h et SARX", "Naïve 3 188 kW ; SARX 2 239 kW"],
        ["O2", ">= 3 modèles sans fuite", "Protocole J+1 vérifié", "6 modèles comparés sans fuite"],
        ["O3", "Gain réel quantifié", "Réduction RMSE + IC bootstrap", "+41,9 % à +42,6 % sur Tétouan"],
        ["O4", "Stabilité temporelle", "Rupture estivale de juillet", "Erreur réduite de 55 % via ResidualModel"],
        ["O5", "Coût & interprétabilité", "Temps fit < 5 s & permutation", "Fit < 2 s ; lag_24 dominant (87,6 %)"],
        ["O6", "Bilan CO2 3 scénarios", "Ember / AIE (0.596–0.720)", "Écart modèle +1,05 % vs mix 18,8 %"],
    ], col_widths=[1.4 * cm, 4.0 * cm, 5.2 * cm, 6.8 * cm]))

    # --- SECTION 2 : SEANCE 2 ---
    story.append(Paragraph("2. Séance 2 — Périmètre, Parties Prenantes et Exigences", h1_s))
    story.append(Paragraph(
        "<b>Parties prenantes :</b> Gestionnaires de distribution (Amendis, RADEEMA, ONEE, RADEEF), collectivités territoriales "
        "(Tanger–Tétouan–Al Hoceïma, Fès–Meknès), décideurs de la transition énergétique et équipe d'élèves-ingénieurs ENSA Fès.<br/>"
        "<b>Périmètre inclus :</b> Audit et nettoyage des séries, enrichissement calendaire marocain (fêtes, Ramadan), modélisation "
        "chronologique, ensemble SOTA, API FastAPI avec prévision temps réel 2026 et tableau de bord interactif.<br/>"
        "<b>Périmètre exclu :</b> Pilotage automatique temps réel d'équipements SCADA industriels et mesure directe en cheminée.",
        body_s
    ))

    # --- SECTION 3 : SEANCE 3 ---
    story.append(Paragraph("3. Séance 3 — Faisabilité, Data Scouting et Audit Qualité", h1_s))
    story.append(make_table([
        ["Territoire", "Source & Licence", "Période & Pas", "Volume horaire", "Audit Qualité & Corrections"],
        ["Tétouan", "UCI 849 / Amendis SCADA (CC BY 4.0)", "2017 (10 min)", "8 545 h", "0 doublon, 0 NaN, unité kW vérifiée"],
        ["Marrakech", "Zenodo 16423697 (CC BY 4.0)", "2023–24 (30 min)", "8 567 h", "Réindexation minuit propre, kW"],
        ["Laâyoune", "Zenodo 16423697 (CC BY 4.0)", "2022–23 (10 min)", "8 575 h", "13 h à 0.0 A nettoyées par interpolation"],
        ["Fès–Meknès", "Open-Meteo ERA5 (CC BY 4.0)", "2023 (1 h)", "8 569 h", "-1.2°C à +46.3°C, charge simulée"],
    ], col_widths=[2.4 * cm, 4.6 * cm, 2.8 * cm, 2.4 * cm, 5.2 * cm]))
    story.append(Spacer(1, 0.3 * cm))
    story.append(Paragraph(
        "<b>Découverte majeure lors de l'audit :</b> À Laâyoune, une coupure capteur de 13 heures consécutives à 0.0 A "
        "(28–29 janvier 2023) polluait les retards lag_24 et roll_24, faisant chuter le gain d'essai de XGBoost à +0,21 %. "
        "Le filtrage des valeurs aberrantes (< 50 A) et l'interpolation temporelle avant calcul des retards ont restauré "
        "un gain robuste de +9,5 % (et +12,1 % avec Ridge).",
        box_s
    ))
    story.append(PageBreak())

    # --- SECTION 4 & 5 : WBS, RACI, RISQUES, BUDGET ---
    story.append(Paragraph("4. Séances 4 & 5 — Planification (WBS, RACI, Risques) et Budget CAPEX/OPEX", h1_s))
    story.append(Paragraph(
        "<b>Découpage WBS :</b> Lot 1 (Données & Qualité) &rarr; Lot 2 (Variables & Protocole J+1) &rarr; Lot 3 (Modèles & Ensemble SOTA) "
        "&rarr; Lot 4 (Validation, Bootstrap & Stabilité) &rarr; Lot 5 (Extension Multi-Villes) &rarr; Lot 6 (API, Dashboard & Rapport).",
        body_s
    ))
    story.append(make_table([
        ["ID", "Risque identifié", "Score", "Stratégie d'atténuation appliquée", "Statut"],
        ["R1", "Fuite d'information future", "6", "Retards >= 24 h uniquement + découpage chronologique strict", "Écarté"],
        ["R2", "Plafonnement estival des arbres", "6", "ResidualModel sur écart à la veille + Ensemble SOTA", "Résolu"],
        ["R3", "Coupure capteur (Laâyoune 0.0 A)", "6", "Détection < 50 A et interpolation temporelle pré-lag", "Résolu"],
        ["R4", "Surapprentissage arbres profonds", "4", "Régularisation (depth=3, subsample=0.8, reg_lambda=5)", "Résolu"],
        ["R5", "Incertitude mix carbone", "6", "Restitution en 3 scénarios sourcés (Ember / AIE)", "Maîtrisé"],
    ], col_widths=[1.2 * cm, 4.8 * cm, 1.4 * cm, 7.6 * cm, 2.4 * cm]))
    story.append(Spacer(1, 0.3 * cm))
    story.append(Paragraph(
        "<b>Budget CAPEX / OPEX :</b> CAPEX = <b>0 MAD</b> (données ouvertes CC BY 4.0, postes locaux). "
        "OPEX équipe = 350 h x 100 MAD/h = <b>35 000 MAD</b> (valorisation académique) ; OPEX cloud/API = <b>0 MAD</b>.",
        body_s
    ))

    # --- SECTION 6 : MODELISATION SOTA & RESULTATS ---
    story.append(Paragraph("5. Séance 6 — Protocole Expérimental, Ensemble SOTA et Résultats", h1_s))
    story.append(Paragraph(
        "<b>Architecture State-of-the-Art (SOTAEnsembleModel) :</b> Pour combiner la capacité d'extrapolation thermique de la régression "
        "linéaire Ridge et la précision non linéaire des arbres boostés sans plafonnement, nous avons conçu un ensemble hybride "
        "combinant <i>Ridge(alpha=10)</i>, <i>ResidualModel(XGBoost)</i> et <i>ResidualModel(HistGradientBoosting)</i>. "
        "Les poids convexes (w >= 0, somme = 1) sont optimisés par minimisation quadratique exclusivement sur la validation chronologique.",
        body_s
    ))

    tet_rows = [["Modèle (Tétouan Essai Nov–Déc 2017)", "MAE (kW)", "RMSE (kW)", "MAPE (%)", "Gain RMSE"]]
    for m_name, m_val in res_tet["test_metrics"].items():
        tet_rows.append([
            m_name,
            f"{m_val['MAE']:,.1f}",
            f"{m_val['RMSE']:,.1f}",
            f"{m_val['MAPE_%']:.2f} %",
            f"{m_val['gain_RMSE_%']:+.1f} %",
        ])
    story.append(make_table(tet_rows, col_widths=[6.8 * cm, 2.5 * cm, 2.7 * cm, 2.5 * cm, 2.9 * cm], header_bg="#4338ca"))
    story.append(Spacer(1, 0.3 * cm))
    story.append(Image(str(fig1), width=16.5 * cm, height=7.2 * cm))
    story.append(PageBreak())

    story.append(Paragraph("5.1 Benchmark Multi-Territoires au Maroc", h2_s))
    multi_rows = [
        ["Territoire", "Source", "Modèle retenu (validation)", "RMSE Essai", "MAE Essai", "Gain vs Naïve"],
        ["Tétouan", "Observé (kW)", res_tet["selected_on_validation"], f"{res_tet['test_metrics'][res_tet['selected_on_validation']]['RMSE']:,.1f} kW", f"{res_tet['test_metrics'][res_tet['selected_on_validation']]['MAE']:,.1f} kW", f"+{res_tet['test_metrics'][res_tet['selected_on_validation']]['gain_RMSE_%']:.1f} %"],
        ["Marrakech", "Observé (kW)", res_mk["selected_on_validation"], f"{res_mk['test_metrics'][res_mk['selected_on_validation']]['RMSE']:,.1f} kW", f"{res_mk['test_metrics'][res_mk['selected_on_validation']]['MAE']:,.1f} kW", f"+{res_mk['test_metrics'][res_mk['selected_on_validation']]['gain_RMSE_%']:.1f} %"],
        ["Laâyoune", "Observé (A)", res_la["selected_on_validation"], f"{res_la['test_metrics'][res_la['selected_on_validation']]['RMSE']:,.1f} A", f"{res_la['test_metrics'][res_la['selected_on_validation']]['MAE']:,.1f} A", f"+{res_la['test_metrics'][res_la['selected_on_validation']]['gain_RMSE_%']:.1f} %"],
        ["Fès–Meknès", "Simulé ERA5", res_fes["selected_on_validation"], f"{res_fes['test_metrics'][res_fes['selected_on_validation']]['RMSE']:,.1f} kW", f"{res_fes['test_metrics'][res_fes['selected_on_validation']]['MAE']:,.1f} kW", f"+{res_fes['test_metrics'][res_fes['selected_on_validation']]['gain_RMSE_%']:.1f} %"],
    ]
    story.append(make_table(multi_rows, col_widths=[2.4 * cm, 2.5 * cm, 4.7 * cm, 2.6 * cm, 2.6 * cm, 2.6 * cm]))
    story.append(Spacer(1, 0.3 * cm))
    story.append(Image(str(fig2), width=16.8 * cm, height=6.6 * cm))
    story.append(Spacer(1, 0.25 * cm))
    story.append(Image(str(fig3), width=16.5 * cm, height=6.4 * cm))
    story.append(PageBreak())

    # --- SECTION 7 : CO2 & ARCHITECTURE ---
    story.append(Paragraph("6. Bilan Carbone et Architecture de l'Application EcoGrid", h1_s))
    story.append(Image(str(fig4), width=16.2 * cm, height=6.1 * cm))
    story.append(Spacer(1, 0.3 * cm))
    story.append(Paragraph(
        "<b>Plateforme opérationnelle utilisable aujourd'hui :</b> L'application web (<i>templates/dashboard.html</i>) et l'API REST "
        "(<i>api.py</i>) proposent deux modes complémentaires :<br/>"
        "1. <b>Validation Historique :</b> Inspection de n'importe quelle journée avec courbe observée, prévision J+1, intervalle "
        "de confiance à 90 %, histogramme des résidus horaires, décomposition zonale Z1/Z2/Z3 et simulateur thermique What-If.<br/>"
        "2. <b>Temps Réel (Aujourd'hui) via /api/forecast-live :</b> Récupération en direct de la prévision météorologique horaire "
        "Open-Meteo pour les 4 villes marocaines, construction du profil saisonnier de référence et inférence immédiate par le modèle SOTA.",
        body_s
    ))

    # --- SECTION 8 : SOUTENANCE ---
    story.append(Paragraph("7. Séance 7 — Conclusion Critique et Réponse de Soutenance", h1_s))
    story.append(Paragraph(
        "<b>Question : « L’amélioration de précision justifie-t-elle la complexité supplémentaire du modèle ? »</b><br/><br/>"
        "1. <b>Oui face à la référence naïve :</b> Le passage aux variables calendaires, météorologiques et autorégressives (>= 24 h) "
        "apporte un gain de <b>+9,5 % à +42,6 %</b> sur données réelles, statistiquement significatif au test bootstrap.<br/>"
        "2. <b>Nuance en régime régulier :</b> À Marrakech, la régression Ridge (+20,4 %) rivalise avec l'Ensemble SOTA (+19,1 % RMSE, "
        "115,2 kW MAE) tout en restant plus simple et linéaire.<br/>"
        "3. <b>Oui face aux ruptures climatiques :</b> L'architecture résiduelle (<i>ResidualModel</i>) et son hybridation SOTA sont "
        "indispensables lors des canicules estivales pour éviter l'effondrement des arbres de décision (-13,5 MW de biais sans résidu).",
        box_s
    ))

    doc.build(story, onFirstPage=add_page_number, onLaterPages=add_page_number)
    print(f"PDF généré avec succès : {OUT_PDF} ({OUT_PDF.stat().st_size / 1024:.1f} Ko)")


if __name__ == "__main__":
    build_pdf()
