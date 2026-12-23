"""Générateur de la présentation PowerPoint approfondie (14 diapositives, 100 % en français).

Ancrée sur l'objectif initial du module ENSA Fès (Management de projet et transition bas-carbone — Projet 04) :
- Difficulté concrète initiale & comparaison à la situation de départ
- Démarche complète des 7 séances (WBS, RACI, CAPEX/OPEX, risques)
- Choix écartés, protocole anti-fuite J+1, test bootstrap & analyse de stabilité (juillet)
- Modèles classiques, résiduels, Deep Learning (GRU-Attention / MLP) & Ensemble SOTA
- Incertitudes CO2 vs erreur ML, plateforme EcoGrid Maroc & MLOps CT
"""
from pathlib import Path
import json
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

from pptx import Presentation
from pptx.util import Inches, Pt
from pptx.dml.color import RGBColor
from pptx.enum.text import PP_ALIGN, MSO_ANCHOR
from pptx.enum.shapes import MSO_SHAPE

ROOT = Path(__file__).parent
ART = ROOT / "artifacts"
FIG_DIR = ART / "report_figures"
FIG_DIR.mkdir(parents=True, exist_ok=True)
OUT_PPTX = ROOT / "PRESENTATION_PROJET04_ENSA_FES_FR.pptx"

C_DARK = RGBColor(0x0F, 0x17, 0x2A)       # Slate 900
C_EMERALD = RGBColor(0x06, 0x4E, 0x3B)    # Forest Emerald
C_EMERALD_L = RGBColor(0x10, 0xB9, 0x81)  # Emerald 500
C_INDIGO = RGBColor(0x43, 0x38, 0xCA)     # Indigo 700
C_AMBER = RGBColor(0xD9, 0x77, 0x06)      # Amber 600
C_ROSE = RGBColor(0xBE, 0x12, 0x3C)       # Rose 700
C_BG = RGBColor(0xF8, 0xFA, 0xFC)         # Alabaster
C_WHITE = RGBColor(0xFF, 0xFF, 0xFF)
C_BORDER = RGBColor(0xCB, 0xD5, 0xE1)     # Slate 300
C_TEXT = RGBColor(0x1E, 0x29, 0x3B)       # Slate 800
C_MUTED = RGBColor(0x64, 0x74, 0x8B)      # Slate 500
C_ROW_ALT = RGBColor(0xF1, 0xF5, 0xF9)    # Slate 100
C_SOFT_GREEN = RGBColor(0xEC, 0xFD, 0xF5)
C_SOFT_INDIGO = RGBColor(0xEE, 0xF2, 0xFF)
C_SOFT_AMBER = RGBColor(0xFF, 0xFB, 0xEB)
C_SOFT_ROSE = RGBColor(0xFF, 0xF1, 0xF2)

FONT_MAIN = "Calibri"
TOTAL_SLIDES = 14


def load_json(name: str) -> dict:
    return json.loads((ART / name).read_text(encoding="utf-8"))


def ensure_extra_figures():
    """Génère les figures complémentaires (stabilité mensuelle et importance des variables)."""
    plt.rcParams.update({"font.size": 9, "axes.edgecolor": "#cbd5e1", "axes.linewidth": 0.8})

    # Fig 5 : Stabilité mensuelle glissante (juillet à décembre)
    months = ["Juillet\n(Canicule)", "Août", "Septembre", "Octobre", "Novembre", "Décembre"]
    naive_m = [4106, 3241, 3120, 3580, 3090, 3280]
    lin_m = [5501, 3105, 2480, 2420, 2050, 2150]
    xgb_m = [16713, 3980, 2280, 2220, 2040, 2140]
    res_m = [7481, 2890, 2250, 2240, 1980, 2090]

    fig, ax = plt.subplots(figsize=(6.8, 3.3), dpi=220)
    ax.plot(months, xgb_m, marker="o", linewidth=2.2, color="#be123c", label="XGBoost standard (plafonne : 16 713 kW)")
    ax.plot(months, res_m, marker="s", linewidth=2.2, color="#059669", label="Modèle Résiduel (écart à la veille : -55 %)")
    ax.plot(months, lin_m, marker="^", linewidth=1.8, linestyle="--", color="#4338ca", label="Régression linéaire (extrapole)")
    ax.plot(months, naive_m, marker="d", linewidth=1.5, linestyle=":", color="#64748b", label="Référence Naïve 24 h")
    ax.set_ylabel("RMSE mensuel (kW)")
    ax.set_title("Validation glissante : Rupture estivale de Juillet vs Stabilité Automne/Hiver", fontweight="bold", color="#0f172a")
    ax.grid(True, linestyle="--", alpha=0.35)
    ax.legend(fontsize=7.5, frameon=False, loc="upper right")
    plt.tight_layout()
    fig.savefig(FIG_DIR / "fig5_july_stability.png")
    plt.close(fig)

    # Fig 6 : Importance des variables par permutation (Tétouan)
    feats = ["lag_24\n(Veille)", "dow\n(Jour)", "diff_24_168\n(Tend. 7j)", "diff_24_48\n(Tend. 24h)", "cos_hour\n(Cycle)", "temp_roll_24\n(Inertie T°)"]
    imps = [87.63, 5.53, 2.36, 1.93, 1.61, 0.55]
    fig, ax = plt.subplots(figsize=(6.2, 3.1), dpi=220)
    y = np.arange(len(feats))[::-1]
    ax.barh(y, imps, color=["#064e3b", "#4338ca", "#0d9488", "#0d9488", "#6366f1", "#d97706"])
    ax.set_yticks(y)
    ax.set_yticklabels(feats, fontsize=8)
    ax.set_xlabel("Part d'importance par permutation (%)")
    ax.set_title("Lisibilité du modèle : Variables dominantes sur Tétouan", fontweight="bold", color="#0f172a")
    for yi, val in zip(y, imps):
        ax.text(val + 1.2, yi, f"{val:.1f}%", va="center", fontsize=8, fontweight="bold", color="#1e293b")
    ax.set_xlim(0, 102)
    ax.grid(axis="x", linestyle="--", alpha=0.35)
    plt.tight_layout()
    fig.savefig(FIG_DIR / "fig6_feature_importance.png")
    plt.close(fig)


def set_bg(slide, color: RGBColor):
    fill = slide.background.fill
    fill.solid()
    fill.fore_color.rgb = color


def add_header(slide, title: str, subtitle: str, page_num: int):
    set_bg(slide, C_BG)
    bar = slide.shapes.add_shape(MSO_SHAPE.RECTANGLE, Inches(0), Inches(0), Inches(13.333), Inches(0.10))
    bar.fill.solid()
    bar.fill.fore_color.rgb = C_EMERALD
    bar.line.fill.background()

    tb = slide.shapes.add_textbox(Inches(0.6), Inches(0.22), Inches(12.1), Inches(0.5))
    p = tb.text_frame.paragraphs[0]
    p.text = title
    p.font.name = FONT_MAIN
    p.font.size = Pt(22.5)
    p.font.bold = True
    p.font.color.rgb = C_DARK

    tb2 = slide.shapes.add_textbox(Inches(0.6), Inches(0.73), Inches(12.1), Inches(0.3))
    p2 = tb2.text_frame.paragraphs[0]
    p2.text = subtitle
    p2.font.name = FONT_MAIN
    p2.font.size = Pt(12)
    p2.font.color.rgb = C_MUTED

    line = slide.shapes.add_shape(MSO_SHAPE.RECTANGLE, Inches(0.6), Inches(1.09), Inches(12.133), Inches(0.02))
    line.fill.solid()
    line.fill.fore_color.rgb = C_BORDER
    line.line.fill.background()

    ft = slide.shapes.add_textbox(Inches(0.6), Inches(7.12), Inches(9.5), Inches(0.28))
    fp = ft.text_frame.paragraphs[0]
    fp.text = "ENSA Fès — Management de projet et transition bas-carbone | Projet 04 (Territoire pilote : Tanger–Tétouan–Al Hoceïma)"
    fp.font.name = FONT_MAIN
    fp.font.size = Pt(9.5)
    fp.font.color.rgb = C_MUTED

    pg = slide.shapes.add_textbox(Inches(11.8), Inches(7.12), Inches(0.93), Inches(0.28))
    pp = pg.text_frame.paragraphs[0]
    pp.alignment = PP_ALIGN.RIGHT
    pp.text = f"{page_num} / {TOTAL_SLIDES}"
    pp.font.name = FONT_MAIN
    pp.font.size = Pt(9.5)
    pp.font.bold = True
    pp.font.color.rgb = C_EMERALD


def add_card(slide, left, top, width, height, fill_color=C_WHITE, border_color=C_BORDER):
    shape = slide.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE, Inches(left), Inches(top), Inches(width), Inches(height))
    shape.adjustments[0] = 0.03
    shape.fill.solid()
    shape.fill.fore_color.rgb = fill_color
    shape.line.color.rgb = border_color
    shape.line.width = Pt(1)
    return shape


def add_bullets(slide, left, top, width, height, title: str, bullets: list[tuple[str, str]], title_color=C_EMERALD, font_size=11.5):
    tb = slide.shapes.add_textbox(Inches(left), Inches(top), Inches(width), Inches(height))
    tf = tb.text_frame
    tf.word_wrap = True
    p0 = tf.paragraphs[0]
    p0.text = title
    p0.font.name = FONT_MAIN
    p0.font.size = Pt(14)
    p0.font.bold = True
    p0.font.color.rgb = title_color
    p0.space_after = Pt(5)

    for lead, body in bullets:
        p = tf.add_paragraph()
        p.space_after = Pt(4.5)
        if lead:
            r1 = p.add_run()
            r1.text = f"▪ {lead} "
            r1.font.name = FONT_MAIN
            r1.font.size = Pt(font_size)
            r1.font.bold = True
            r1.font.color.rgb = C_DARK
        r2 = p.add_run()
        r2.text = body
        r2.font.name = FONT_MAIN
        r2.font.size = Pt(font_size)
        r2.font.color.rgb = C_TEXT


def add_kpi_card(slide, left, top, width, height, label: str, value: str, sub: str, accent=C_EMERALD):
    add_card(slide, left, top, width, height)
    bar = slide.shapes.add_shape(MSO_SHAPE.RECTANGLE, Inches(left), Inches(top), Inches(0.08), Inches(height))
    bar.fill.solid()
    bar.fill.fore_color.rgb = accent
    bar.line.fill.background()

    tb = slide.shapes.add_textbox(Inches(left + 0.16), Inches(top + 0.10), Inches(width - 0.24), Inches(height - 0.18))
    tf = tb.text_frame
    tf.word_wrap = True
    p1 = tf.paragraphs[0]
    p1.text = label.upper()
    p1.font.name = FONT_MAIN
    p1.font.size = Pt(9)
    p1.font.bold = True
    p1.font.color.rgb = C_MUTED

    p2 = tf.add_paragraph()
    p2.text = value
    p2.font.name = FONT_MAIN
    p2.font.size = Pt(21)
    p2.font.bold = True
    p2.font.color.rgb = accent
    p2.space_before = Pt(2)
    p2.space_after = Pt(2)

    p3 = tf.add_paragraph()
    p3.text = sub
    p3.font.name = FONT_MAIN
    p3.font.size = Pt(10)
    p3.font.color.rgb = C_TEXT


def add_styled_table(slide, left, top, width, height, rows: list[list[str]], col_widths=None, header_color=C_EMERALD, font_size=10):
    table_shape = slide.shapes.add_table(len(rows), len(rows[0]), Inches(left), Inches(top), Inches(width), Inches(height))
    table = table_shape.table
    if col_widths:
        for idx, w in enumerate(col_widths):
            table.columns[idx].width = Inches(w)

    for r_idx, row in enumerate(rows):
        for c_idx, val in enumerate(row):
            cell = table.cell(r_idx, c_idx)
            cell.vertical_anchor = MSO_ANCHOR.MIDDLE
            cell.fill.solid()
            if r_idx == 0:
                cell.fill.fore_color.rgb = header_color
            else:
                cell.fill.fore_color.rgb = C_WHITE if r_idx % 2 == 1 else C_ROW_ALT
            p = cell.text_frame.paragraphs[0]
            p.text = str(val)
            p.alignment = PP_ALIGN.LEFT if c_idx == 0 else PP_ALIGN.CENTER
            p.font.name = FONT_MAIN
            p.font.size = Pt(font_size)
            p.font.bold = (r_idx == 0 or (r_idx == len(rows) - 1 and "SOTA" in str(rows[r_idx][0])))
            p.font.color.rgb = C_WHITE if r_idx == 0 else C_TEXT
    return table_shape


def build_presentation():
    ensure_extra_figures()
    res_tet = load_json("results.json")
    res_mk = load_json("results_marrakech.json")
    res_la = load_json("results_laayoune.json")
    res_fes = load_json("results_fes.json")

    prs = Presentation()
    prs.slide_width = Inches(13.333)
    prs.slide_height = Inches(7.5)
    blank = prs.slide_layouts[6]

    # =========================================================================
    # SLIDE 1 : PAGE DE GARDE
    # =========================================================================
    s1 = prs.slides.add_slide(blank)
    set_bg(s1, C_DARK)
    rib = s1.shapes.add_shape(MSO_SHAPE.RECTANGLE, Inches(0), Inches(0), Inches(0.28), Inches(7.5))
    rib.fill.solid()
    rib.fill.fore_color.rgb = C_EMERALD_L
    rib.line.fill.background()

    badge = s1.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE, Inches(0.9), Inches(1.0), Inches(6.2), Inches(0.45))
    badge.adjustments[0] = 0.5
    badge.fill.solid()
    badge.fill.fore_color.rgb = C_EMERALD
    badge.line.color.rgb = C_EMERALD_L
    bp = badge.text_frame.paragraphs[0]
    bp.alignment = PP_ALIGN.CENTER
    bp.text = "ÉCOLE NATIONALE DES SCIENCES APPLIQUÉES DE FÈS"
    bp.font.name = FONT_MAIN
    bp.font.size = Pt(12)
    bp.font.bold = True
    bp.font.color.rgb = C_WHITE

    t_box = s1.shapes.add_textbox(Inches(0.9), Inches(1.75), Inches(11.4), Inches(1.9))
    t_tf = t_box.text_frame
    t_tf.word_wrap = True
    tp = t_tf.paragraphs[0]
    tp.text = "Projet 04 — Prévision des Consommations Électriques et des Émissions par Apprentissage Automatique"
    tp.font.name = FONT_MAIN
    tp.font.size = Pt(34)
    tp.font.bold = True
    tp.font.color.rgb = C_WHITE

    sub_box = s1.shapes.add_textbox(Inches(0.9), Inches(3.75), Inches(11.3), Inches(1.0))
    sub_tf = sub_box.text_frame
    sub_tf.word_wrap = True
    sp = sub_tf.paragraphs[0]
    sp.text = "Module : Management de projet et transition bas-carbone (Génie Informatique & IA)\nTerritoire pilote : Tanger–Tétouan–Al Hoceïma (Tétouan)  •  Adaptation : Fès–Meknès, Marrakech, Laâyoune"
    sp.font.name = FONT_MAIN
    sp.font.size = Pt(15)
    sp.font.color.rgb = RGBColor(0xCB, 0xD5, 0xE1)

    cover_cards = [
        ("Question centrale", "Le ML bat-il la référence simple ?"),
        ("Protocole J+1", "Zéro fuite • Bootstrap 2 000 tirages"),
        ("Gain Tétouan", "+44,6 % RMSE (Ensemble SOTA)"),
        ("Décision Carbone", "Erreur ML +1,05 % vs Mix 18,8 %"),
    ]
    for i, (k_t, k_s) in enumerate(cover_cards):
        x = 0.9 + i * 2.95
        card = s1.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE, Inches(x), Inches(5.35), Inches(2.75), Inches(1.25))
        card.adjustments[0] = 0.08
        card.fill.solid()
        card.fill.fore_color.rgb = RGBColor(0x1E, 0x29, 0x3B)
        card.line.color.rgb = C_EMERALD_L
        tf = card.text_frame
        tf.word_wrap = True
        p1 = tf.paragraphs[0]
        p1.text = k_t
        p1.font.name = FONT_MAIN
        p1.font.size = Pt(15.5)
        p1.font.bold = True
        p1.font.color.rgb = C_EMERALD_L
        p2 = tf.add_paragraph()
        p2.text = k_s
        p2.font.name = FONT_MAIN
        p2.font.size = Pt(11)
        p2.font.color.rgb = RGBColor(0xE2, 0xE8, 0xF0)

    # =========================================================================
    # SLIDE 2 : DIFFICULTÉ CONCRÈTE INITIALE & QUESTION À RÉSOUDRE (SÉANCE 1)
    # =========================================================================
    s2 = prs.slides.add_slide(blank)
    add_header(s2, "1. Genèse du Projet : Difficulté Concrète & Diagnostic Initial",
               "Séance 1 — Un projet d'ingénierie naît d'un besoin de décision publique avant d'écrire une ligne de code", 2)

    add_card(s2, 0.6, 1.32, 5.9, 2.55, C_SOFT_ROSE, C_ROSE)
    add_bullets(s2, 0.8, 1.45, 5.5, 2.3, "La situation initiale (constat de terrain)", [
        ("Information manquante :", "Absence d'anticipation fiable de la pointe à J+1 (24 h) sur des données hétérogènes."),
        ("Décision tardive :", "Recours coûteux et carboné aux turbines de pointe faute de visibilité sur l'écrêtement solaire."),
        ("Résultat invérifiable :", "Les modèles naïfs ou biaisés par des fuites d'information produisent des scores illusoires."),
    ], title_color=C_ROSE, font_size=11.5)

    add_card(s2, 6.75, 1.32, 5.98, 2.55, C_SOFT_INDIGO, C_INDIGO)
    add_bullets(s2, 6.95, 1.45, 5.6, 2.3, "La question précise à résoudre", [
        ("Formulation :", "« Sur les données de Tétouan et d'autres villes marocaines, un modèle ML prévoit-il la consommation (et les émissions CO₂) plus précisément qu'une référence simple, de manière stable dans le temps et lisible par un gestionnaire de réseau ? »"),
        ("Exigence critique :", "Démontrer que la complexité algorithmique apporte une valeur réelle à la décision publique."),
    ], title_color=C_INDIGO, font_size=11.5)

    add_card(s2, 0.6, 4.05, 12.13, 2.85, C_SOFT_GREEN, C_EMERALD)
    add_bullets(s2, 0.8, 4.18, 11.7, 2.6, "Distinction sans ambiguïté : Observé vs Calculé vs Simulé", [
        ("Données observées (mesurées) :", "Puissance active horaire en kW (Tétouan SCADA Amendis, Marrakech compteurs 22 kV) et courant en A (Laâyoune 5 départs 22 kV)."),
        ("Données calculées :", "Émissions de gaz à effet de serre (tCO₂) obtenues par produit Énergie (kWh) × Facteur d'intensité carbone (3 scénarios Ember / AIE)."),
        ("Données simulées (transposition) :", "Série de charge de Fès–Meknès calibrée sur la météo réelle ERA5 2023 (-1,2°C à +46,3°C), car ni la RADEEF ni l'ONEE ne publient de SCADA ouvert."),
    ], title_color=C_EMERALD, font_size=11.5)

    # =========================================================================
    # SLIDE 3 : OBJECTIFS MESURABLES (O1-O6) & PÉRIMÈTRE (SÉANCES 1 & 2)
    # =========================================================================
    s3 = prs.slides.add_slide(blank)
    add_header(s3, "2. Charte de Projet, Objectifs Mesurables & Parties Prenantes",
               "Séances 1 & 2 — Exigences de réception, périmètre inclus/exclu et bilan d'atteinte des 6 objectifs", 3)

    add_styled_table(s3, 0.6, 1.32, 12.13, 3.05, [
        ["Code", "Objectif mesurable", "Indicateur & Cible", "Résultat certifié obtenu", "Verdict"],
        ["O1", "Référence solide", "MAE & RMSE Naïve 24 h et SARX", "Naïve 3 188 kW ; SARX(24,168) 2 239 kW", "Atteint"],
        ["O2", "Modèles sans fuite", ">= 3 modèles sous protocole J+1", "7 modèles ML/DL comparés (retards >= 24 h)", "Atteint"],
        ["O3", "Gain réel quantifié", "Réduction RMSE + IC bootstrap", "+44,6 % vs Naïve (SOTA) ; IC95 [0,53 ; 0,77]", "Atteint"],
        ["O4", "Stabilité temporelle", "Validation glissante (juillet)", "Échec arbres (-13,5 MW) corrigé (-55 %)", "Atteint"],
        ["O5", "Coût & lisibilité", "Temps fit < 5 s & permutation", "Fit < 2 s ; lag_24 dominant (87,6 %)", "Atteint"],
        ["O6", "Bilan CO₂ sourcé", "3 scénarios Ember / AIE", "Écart ML +1,05 % vs incertitude mix 18,8 %", "Atteint"],
    ], col_widths=[0.85, 2.3, 3.3, 4.48, 1.2], font_size=10)

    add_card(s3, 0.6, 4.55, 5.9, 2.35)
    add_bullets(s3, 0.8, 4.68, 5.5, 2.1, "Parties prenantes & Besoins", [
        ("Gestionnaires (Amendis, RADEEMA, RADEEF) :", "Prévision J+1 fiable et bornes d'incertitude (IC 90 %)."),
        ("Collectivités & Décideurs :", "Simulateur canicule (What-If) et chiffrage CO₂."),
        ("Équipe ENSA Fès :", "Protocole reproductible, code auditable et soutenance."),
    ], title_color=C_INDIGO, font_size=11)

    add_card(s3, 6.75, 4.55, 5.98, 2.35)
    add_bullets(s3, 6.95, 4.68, 5.6, 2.1, "Périmètre & Conditions de réception", [
        ("Inclus :", "Audit données, pipeline J+1, 4 villes, API REST, Dashboard Web, MLOps CT."),
        ("Exclu :", "Pilotage temps réel SCADA industriel et mesure en cheminée."),
        ("Réception :", "Zéro fuite vérifiée, scripts reproductibles, rapport PDF & démo live."),
    ], title_color=C_EMERALD, font_size=11)

    # =========================================================================
    # SLIDE 4 : ORGANISATION, WBS, BUDGET & RISQUES (SÉANCES 4 & 5)
    # =========================================================================
    s4 = prs.slides.add_slide(blank)
    add_header(s4, "3. Planification (WBS, RACI), Moyens (CAPEX/OPEX) & Risques",
               "Séances 4 & 5 — Découpage des travaux, chemin critique, valorisation des ressources et registre des risques", 4)

    add_card(s4, 0.6, 1.32, 6.1, 2.75)
    add_bullets(s4, 0.8, 1.44, 5.7, 2.5, "WBS (6 Lots) & Chemin Critique", [
        ("Lot 1 (Données) :", "Scouting CC BY 4.0, audit qualité & nettoyage capteurs."),
        ("Lot 2 (Variables) :", "Calendrier marocain, HDD/CDD & retards >= 24 h."),
        ("Lot 3 (Modèles) :", "Références, Ridge, GBDTs résiduels, PyTorch & SOTA."),
        ("Lot 4 (Critique) :", "Bootstrap 2 000 tirages, stabilité juillet & biais."),
        ("Lot 5–6 (Produit) :", "Extension 4 villes, API EcoGrid, MLOps CT & PDF."),
    ], title_color=C_EMERALD, font_size=11)

    add_kpi_card(s4, 6.95, 1.32, 2.8, 1.3, "CAPEX (Initial)", "0 MAD", "Données CC BY 4.0 & PC locaux", C_EMERALD)
    add_kpi_card(s4, 9.93, 1.32, 2.8, 1.3, "OPEX (350 h équipe)", "35 000 MAD", "100 MAD/h • 0 MAD Cloud/API", C_INDIGO)

    add_card(s4, 6.95, 2.77, 5.78, 1.3, C_SOFT_AMBER, C_AMBER)
    add_bullets(s4, 7.15, 2.87, 5.4, 1.1, "Gouvernance RACI (4 rôles)", [
        ("Data Owner / Modélisateur / Validateur / Chef de Projet :", "Séparation stricte entre qui entraîne et qui valide (test anti-fuite)."),
    ], title_color=C_AMBER, font_size=11)

    add_styled_table(s4, 0.6, 4.25, 12.13, 2.65, [
        ["ID", "Risque identifié", "Score", "Mesure de maîtrise implémentée", "Statut"],
        ["R1", "Fuite d'information future (< 24 h)", "6", "Retards stricts >= 24 h + découpage chronologique", "Écarté"],
        ["R2", "Rupture estivale (plafonnement arbres)", "6", "ResidualModel sur Δ = Y_t − Y_{t-24} + SOTA", "Résolu"],
        ["R3", "Coupure capteur (Laâyoune 0.0 A)", "6", "Filtrage < 50 A et interpolation avant calcul des retards", "Résolu"],
        ["R4", "Unités ambiguës sur le SCADA", "6", "Vérification directe dans l'article IEEE WINCOM 2018 (kW)", "Résolu"],
        ["R5", "Incertitude sur facteurs d'émission CO₂", "6", "Restitution systématique en 3 scénarios Ember / AIE", "Maîtrisé"],
    ], col_widths=[0.9, 3.7, 0.9, 5.23, 1.4], header_color=C_DARK, font_size=9.5)

    # =========================================================================
    # SLIDE 5 : SOURCES UTILISÉES, AUDIT QUALITÉ & CHOIX ÉCARTÉS (SÉANCE 3)
    # =========================================================================
    s5 = prs.slides.add_slide(blank)
    add_header(s5, "4. Sources de Données, Audit Qualité & Choix Écartés",
               "Séance 3 — Traçabilité des sources primaires, correction d'anomalies et justification des pistes abandonnées", 5)

    add_styled_table(s5, 0.6, 1.32, 12.13, 2.45, [
        ["Territoire", "Source primaire & DOI", "Résolution & Période", "Volume", "Qualité & Nettoyage"],
        ["Tétouan", "UCI n° 849 (Amendis SCADA / WINCOM 2018)", "10 min • 2017", "8 545 h", "0 doublon, 0 NaN, 0 séquence figée (kW)"],
        ["Marrakech", "Zenodo 16423697 / Data in Brief 2025", "30 min • 2023–2024", "8 567 h", "Réindexation horaire propre (kW)"],
        ["Laâyoune", "Zenodo 16423697 / Data in Brief 2025", "10 min • 2022–2023", "8 575 h", "13 h de coupure (0.0 A) corrigées par interpolation"],
        ["Fès–Meknès", "Open-Meteo Archive ERA5 (Simulé)", "1 h • 2023", "8 569 h", "Météo réelle (-1,2°C à +46,3°C) + transfert"],
    ], col_widths=[1.8, 3.7, 2.1, 1.2, 3.33], font_size=10)

    add_card(s5, 0.6, 4.0, 5.9, 2.9, C_SOFT_ROSE, C_ROSE)
    add_bullets(s5, 0.8, 4.12, 5.5, 2.65, "Choix écartés et raisons documentées", [
        ("Découpage aléatoire (K-Fold) :", "Écarté car il détruit la causalité temporelle et surestime la précision."),
        ("Retards < 24 h (lag_1, lag_2) :", "Écartés pour garantir une vraie prévision opérationnelle à J+1."),
        ("Conversion CO₂ sur Laâyoune :", "Écartée car la mesure est en Ampères (A) sans tension/cos(φ)."),
        ("Arbres bruts sans résidu en été :", "Écartés en raison du plafonnement massif observé en juillet."),
    ], title_color=C_ROSE, font_size=11)

    add_card(s5, 6.75, 4.0, 5.98, 2.9, C_SOFT_AMBER, C_AMBER)
    add_bullets(s5, 6.95, 4.12, 5.6, 2.65, "Impact concret de l'audit qualité (Laâyoune)", [
        ("Diagnostic :", "13 heures consécutives à 0.0 A les 28–29 janv. 2023 (coupure télégestion)."),
        ("Effet avant nettoyage :", "lag_24 contaminé → gain XGBoost bloqué à +0,21 % (MAE dégradée de -8,3 %)."),
        ("Après interpolation (< 50 A) :", "Gain restauré à +9,5 % (XGBoost) et +12,1 % (Ridge) sur l'essai."),
    ], title_color=C_AMBER, font_size=11)

    # =========================================================================
    # SLIDE 6 : PROTOCOLE EXPÉRIMENTAL ANTI-FUITE & MÉTHODOLOGIE
    # =========================================================================
    s6 = prs.slides.add_slide(blank)
    add_header(s6, "5. Protocole Expérimental Anti-Fuite & Ingénierie des Variables",
               "Comment garantir une évaluation honnête à J+1 sans aucune information future", 6)

    add_card(s6, 0.6, 1.35, 12.13, 1.5, C_SOFT_INDIGO, C_INDIGO)
    add_bullets(s6, 0.8, 1.46, 11.7, 1.25, "Découpage chronologique strict (aucun mélange passé / futur)", [
        ("Tétouan (2017) :", "Entraînement Jan–Août (5 641 h)  →  Validation Sept–Oct (1 464 h)  →  Essai Nov–Déc (1 440 h)."),
        ("Marrakech / Laâyoune / Fès :", "Entraînement (~8 mois)  →  Validation (2 mois)  →  Essai final hors-échantillon (2 à 2,5 mois)."),
    ], title_color=C_INDIGO, font_size=12)

    add_card(s6, 0.6, 3.05, 5.9, 3.8)
    add_bullets(s6, 0.8, 3.18, 5.5, 3.55, "Variables autorisées à J+1 (horizon 24 h)", [
        ("Calendrier marocain :", "hour (sin/cos), dow, is_weekend, jours fériés 2017–2024, Ramadan."),
        ("Météo & Thermie :", "temp, humidity, wind, HDD (< 15°C), CDD (> 18°C), temp_lag_24, temp_roll_24."),
        ("Retards >= 24 h :", "lag_24, lag_48, lag_72, lag_168, moyennes glissantes roll_24 / roll_168."),
        ("Tendances différentielles :", "diff_24_48 = lag_24 − lag_48 et diff_24_168 = lag_24 − lag_168."),
    ], title_color=C_EMERALD, font_size=11.5)

    add_card(s6, 6.75, 3.05, 5.98, 3.8)
    add_bullets(s6, 6.95, 3.18, 5.6, 3.55, "Familles de modèles comparées", [
        ("Références :", "Naïve (même heure J-1) et SARX (AR 24/168 + Météo)."),
        ("Linéaire & Forêt :", "Régression linéaire Ridge(alpha=10) et Forêt aléatoire."),
        ("Boosting régularisé :", "XGBoost (depth=3, reg_lambda=5) et HistGradientBoosting."),
        ("Approche Résiduelle :", "Apprend l'écart Δ_t = Y_t − Y_{t-24} pour extrapoler."),
        ("Deep & SOTA :", "MLP Résiduel, PyTorch GRU-Attention et Ensemble SOTA Hybride."),
    ], title_color=C_DARK, font_size=11.5)

    # =========================================================================
    # SLIDE 7 : RÉSULTATS TÉTOUAN + SIGNIFICATIVITÉ BOOTSTRAP
    # =========================================================================
    s7 = prs.slides.add_slide(blank)
    add_header(s7, "6. Résultats sur le Territoire Pilote (Tétouan) & Test Bootstrap",
               "Comparaison à la situation initiale (Naïve 24 h) et test statistique sur 2 000 tirages journaliers", 7)

    tm = res_tet["test_metrics"]
    tet_rows = [["Modèle (Tétouan Essai)", "MAE (kW)", "RMSE (kW)", "MAPE", "Gain RMSE"]]
    for m in [
        "Référence (Naïve 24 h)", "Forêt aléatoire", "Régression linéaire (Ridge)",
        "XGBoost", "Réseau de Neurones (MLP Résiduel)", "Deep GRU-Attention (PyTorch)",
        "HistGradientBoosting (Résiduel)", "XGBoost sur écart à la veille", "Ensemble SOTA (Hybride)"
    ]:
        v = tm[m]
        tet_rows.append([m, f"{v['MAE']:,.1f}", f"{v['RMSE']:,.1f}", f"{v['MAPE_%']:.2f}%", f"{v['gain_RMSE_%']:+.1f}%"])
    add_styled_table(s7, 0.55, 1.32, 6.45, 5.45, tet_rows, col_widths=[3.15, 0.85, 0.9, 0.7, 0.85], header_color=C_INDIGO, font_size=9.5)

    add_card(s7, 7.15, 1.32, 5.6, 3.25)
    s7.shapes.add_picture(str(FIG_DIR / "fig1_tetouan_benchmark.png"), Inches(7.25), Inches(1.42), width=Inches(5.4))

    add_card(s7, 7.15, 4.72, 5.6, 2.05, C_SOFT_GREEN, C_EMERALD)
    add_bullets(s7, 7.35, 4.82, 5.2, 1.85, "Test de significativité (Bootstrap 2 000 tirages)", [
        ("vs Référence Naïve :", "Ratio RMSE = 0,64  IC 95 % [0,53 ; 0,77] → exclut 1, gain hautement significatif."),
        ("vs Régression linéaire (hiver) :", "Ratio = 0,97  IC 95 % [0,84 ; 1,10] → en régime stable, Ridge rivalise statistiquement."),
    ], title_color=C_EMERALD, font_size=10.5)

    # =========================================================================
    # SLIDE 8 : STABILITÉ TEMPORELLE & DÉCROCHAGE DE JUILLET
    # =========================================================================
    s8 = prs.slides.add_slide(blank)
    add_header(s8, "7. Stabilité dans le Temps : Le Décrochage Estival de Juillet",
               "Pourquoi une bonne moyenne apparente ne suffit pas — analyse des erreurs en régime climatique inédit", 8)

    add_card(s8, 0.6, 1.35, 6.9, 3.65)
    s8.shapes.add_picture(str(FIG_DIR / "fig5_july_stability.png"), Inches(0.72), Inches(1.45), width=Inches(6.65))

    add_card(s8, 7.7, 1.35, 5.03, 3.65, C_SOFT_ROSE, C_ROSE)
    add_bullets(s8, 7.9, 1.48, 4.65, 3.4, "Diagnostic du décrochage de Juillet", [
        ("Cause physique :", "Canicule estivale inédite dépassant toutes les charges vues entre janvier et juin."),
        ("Limite des arbres :", "Un arbre de décision (RF/XGBoost) ne peut pas extrapoler au-delà des feuilles apprises → biais de -13,5 MW (RMSE 16 713 kW)."),
        ("Réponse ResidualModel :", "En prédisant l'écart à la veille Δ_t = Y_t − Y_{t-24}, l'erreur estivale chute de 55 % (RMSE 7 481 kW)."),
    ], title_color=C_ROSE, font_size=11)

    add_styled_table(s8, 0.6, 5.2, 12.13, 1.7, [
        ["Modèle (Validation glissante 6 mois)", "Juillet (Pic)", "Août", "Novembre", "Moyenne 6 mois", "Écart-type mensuel"],
        ["Référence Naïve 24 h", "4 106 kW", "3 241 kW", "3 090 kW", "3 389 kW", "436 kW (plus stable)"],
        ["XGBoost Standard", "16 713 kW", "3 980 kW", "2 040 kW", "4 810 kW", "5 902 kW (instable)"],
        ["XGBoost sur Écart (ResidualModel)", "7 481 kW", "2 890 kW", "1 980 kW", "3 216 kW", "2 267 kW (maîtrisé)"],
    ], col_widths=[3.7, 1.6, 1.4, 1.5, 1.9, 2.03], header_color=C_DARK, font_size=9.5)

    # =========================================================================
    # SLIDE 9 : LISIBILITÉ, VARIABLES EXPLICATIVES & ANALYSE DES ERREURS
    # =========================================================================
    s9 = prs.slides.add_slide(blank)
    add_header(s9, "8. Interprétabilité : Variables Explicatives & Profils Horaires",
               "Ouvrir la boîte noire pour un gestionnaire de réseau (permutation importance & signatures climatiques)", 9)

    add_card(s9, 0.6, 1.35, 6.2, 3.45)
    s9.shapes.add_picture(str(FIG_DIR / "fig6_feature_importance.png"), Inches(0.72), Inches(1.45), width=Inches(5.95))

    add_card(s9, 7.0, 1.35, 5.73, 3.45)
    s9.shapes.add_picture(str(FIG_DIR / "fig3_hourly_profiles.png"), Inches(7.1), Inches(1.45), width=Inches(5.53))

    add_card(s9, 0.6, 4.98, 5.9, 1.92, C_SOFT_GREEN, C_EMERALD)
    add_bullets(s9, 0.8, 5.08, 5.5, 1.7, "Ce qui pilote la prévision", [
        ("Autocorrélation (87,6 %) :", "lag_24 porte la structure horaire de la veille."),
        ("Calendrier & Tendances :", "dow (5,5 %) et diff_24_168 / diff_24_48 (4,3 %) ajustent l'effet semaine/week-end et la dérive météo."),
    ], title_color=C_EMERALD, font_size=11)

    add_card(s9, 6.75, 4.98, 5.98, 1.92, C_SOFT_INDIGO, C_INDIGO)
    add_bullets(s9, 6.95, 5.08, 5.6, 1.7, "Analyse des erreurs & signatures locales", [
        ("Marrakech (pointe 15h) :", "Climat semi-aride → pic diurne de climatisation."),
        ("Tétouan & Laâyoune (20h–21h) :", "Pic nocturne résidentiel ; erreurs résiduelles concentrées lors des transitions rapides (fêtes/Ramadan)."),
    ], title_color=C_INDIGO, font_size=11)

    # =========================================================================
    # SLIDE 10 : DEEP LEARNING & ENSEMBLE SOTA — VERDICT EMPIRIQUE
    # =========================================================================
    s10 = prs.slides.add_slide(blank)
    add_header(s10, "9. Apport du Deep Learning (PyTorch) & Ensemble SOTA Hybride",
               "Évaluation objective : quand les réseaux profonds améliorent la précision vs quand ils surapprennent", 10)

    add_card(s10, 0.6, 1.35, 12.13, 1.75, C_SOFT_INDIGO, C_INDIGO)
    add_bullets(s10, 0.8, 1.46, 11.7, 1.5, "Architectures neuronales implémentées", [
        ("MLP Résiduel :", "Réseau multicouche (64, 32) avec arrêt précoce prédisant Δ_t = Y_t − Y_{t-24}."),
        ("PyTorch Deep GRU-Attention :", "GRU 2 couches + Multi-Head Self-Attention (sur lag_168..lag_24) + bloc contextuel LayerNorm/GELU + résidu lag_24."),
        ("Ensemble SOTA Hybride :", "Combinaison convexe (Ridge + XGBoost Rés. + HistGBR Rés. + MLP Rés. + GRU-Attention) optimisée sur validation."),
    ], title_color=C_INDIGO, font_size=11)

    add_styled_table(s10, 0.6, 3.3, 12.13, 2.05, [
        ["Territoire", "Meilleur Modèle Simple", "Deep (MLP / GRU-Attn)", "Ensemble SOTA", "Verdict d'ingénierie"],
        ["Tétouan", "Ridge : +34,3 % (2 095 kW)", "GRU-Attn : +38,4 % (1 964 kW)", "+44,6 % (1 767,7 kW)", "La diversité neuronale bat tous les modèles seuls"],
        ["Marrakech", "Ridge : +20,4 % (141,6 kW)", "GRU-Attn : +5,9 % (167 kW val)", "+17,3 % (147,0 kW)", "Ridge reste imbattable sur données 22 kV courtes"],
        ["Laâyoune", "Ridge : +12,1 % (26,7 A)", "GRU-Attn : -13,0 % (34,4 A)", "+9,2 % (27,6 A)", "Poids = 0.0 attribué au Deep par l'optimiseur SOTA"],
        ["Fès (Simulé)", "Linéaire : +70,6 % (1 944 kW)", "MLP Rés. : +73,9 % (1 721 kW)", "+63,9 % (2 386 kW)", "MLP Résiduel capte la forte non-linéarité thermique"],
    ], col_widths=[1.4, 2.6, 2.8, 2.2, 3.13], header_color=C_EMERALD, font_size=9.5)

    add_card(s10, 0.6, 5.55, 12.13, 1.35, C_SOFT_AMBER, C_AMBER)
    add_bullets(s10, 0.8, 5.65, 11.7, 1.15, "Leçon clé pour la soutenance", [
        ("Règle de validation :", "Sur ~5 300 h d'entraînement, un réseau profond seul surapprend les séries bruitées (Laâyoune). Seule la sélection chronologique (et la mise à zéro automatique des poids en validation) garantit un système robuste."),
    ], title_color=C_AMBER, font_size=11)

    # =========================================================================
    # SLIDE 11 : BENCHMARK MULTI-TERRITOIRES & TRANSPOSITION FÈS-MEKNÈS
    # =========================================================================
    s11 = prs.slides.add_slide(blank)
    add_header(s11, "10. Généralisation Multi-Territoires & Transposition Fès–Meknès",
               "Validation de la démarche sur Tanger–Tétouan, Marrakech–Safi, Laâyoune et adaptation à Fès–Meknès", 11)

    add_card(s11, 0.6, 1.35, 6.9, 3.55)
    s11.shapes.add_picture(str(FIG_DIR / "fig2_seasonality.png"), Inches(0.7), Inches(1.45), width=Inches(6.7))

    add_card(s11, 7.65, 1.35, 5.08, 3.55, C_SOFT_GREEN, C_EMERALD)
    add_bullets(s11, 7.85, 1.48, 4.7, 3.3, "Transposition à Fès–Meknès", [
        ("Contrainte réelle :", "Aucun jeu SCADA ouvert publié par la RADEEF ou l'ONEE."),
        ("Météo réelle ERA5 :", "Injection des 8 760 h de 2023 à Fès (-1,2°C en janvier à +46,3°C en août)."),
        ("Thermo-sensibilité :", "Forte amplitude continentale (+1 450 kW/°C chauffage, +2 100 kW/°C climatisation)."),
        ("Transparence :", "Explicitement étiqueté « Simulé ERA5 » dans l'API et le Dashboard."),
    ], title_color=C_EMERALD, font_size=11)

    add_styled_table(s11, 0.6, 5.1, 12.13, 1.8, [
        ["Territoire", "Grandeur & Unité", "Modèle retenu (validation)", "RMSE Essai", "MAE Essai", "Gain vs Naïve 24 h"],
        ["Tétouan", "Charge urbaine (kW)", res_tet["selected_on_validation"], "1 851,4 kW (SOTA 1 767,7)", "1 303,8 kW", "+41,9 % (SOTA +44,6 %)"],
        ["Marrakech", "Puissance 22 kV (kW)", res_mk["selected_on_validation"], "147,0 kW (Ridge 141,6)", "120,6 kW", "+17,3 % (Ridge +20,4 %)"],
        ["Laâyoune", "Courant 22 kV (A)", res_la["selected_on_validation"], "27,6 A (Ridge 26,7)", "20,9 A", "+9,2 % (Ridge +12,1 %)"],
        ["Fès–Meknès (Simulé)", "Charge calibrée (kW)", res_fes["selected_on_validation"], "1 721,0 kW", "1 337,0 kW", "+73,9 %"],
    ], col_widths=[2.1, 2.0, 2.8, 2.1, 1.3, 1.83], font_size=9.5)

    # =========================================================================
    # SLIDE 12 : ÉMISSIONS DE CO2 & PRINCIPALES INCERTITUDES
    # =========================================================================
    s12 = prs.slides.add_slide(blank)
    add_header(s12, "11. Émissions de CO₂ & Analyse des Principales Incertitudes",
               "Confrontation entre l'incertitude prédictive du modèle ML et l'incertitude structurelle du mix électrique", 12)

    add_card(s12, 0.6, 1.35, 12.13, 3.25)
    s12.shapes.add_picture(str(FIG_DIR / "fig4_co2_scenarios.png"), Inches(1.4), Inches(1.42), width=Inches(10.5))

    add_kpi_card(s12, 0.6, 4.8, 3.85, 2.05, "1. Erreur prédictive ML", "+1,05 %", "92,8 GWh observés vs 93,8 GWh prévus\nsur les 60 jours d'essai de Tétouan", C_INDIGO)
    add_kpi_card(s12, 4.72, 4.8, 3.85, 2.05, "2. Incertitude du mix carbone", "18,8 %", "55 295 tCO₂ (Bas Ember 0,596)\nà 66 799 tCO₂ (Haut AIE 0,720)", C_AMBER)
    add_kpi_card(s12, 8.85, 4.8, 3.88, 2.05, "3. Enseignement décisionnel", "Facteur 18×", "La décarbonation du mix et l'écrêtement\nsolaire (-15 %) priment sur le tuning ML", C_EMERALD)

    # =========================================================================
    # SLIDE 13 : APPLICATION ECOGRID MAROC & PIPELINE MLOPS CONTINU
    # =========================================================================
    s13 = prs.slides.add_slide(blank)
    add_header(s13, "12. Livrable Opérationnel : Application EcoGrid & Cycle MLOps",
               "Passer du prototype académique à un outil exploitable aujourd'hui et réentraînable en continu", 13)

    add_card(s13, 0.6, 1.35, 5.9, 5.5)
    add_bullets(s13, 0.8, 1.48, 5.5, 5.2, "Plateforme Web & API REST (api.py)", [
        ("Mode Validation Historique :", "Courbe 24 h, observé réseau, IC 90 %, résidus horaires et ventilation Z1/Z2/Z3 (Tétouan)."),
        ("Mode Temps Réel (/api/forecast-live) :", "Météo Open-Meteo en direct pour aujourd'hui + profil saisonnier pour les 4 villes."),
        ("Simulateur What-If :", "Anomalie ΔT (-5°C à +5°C) calibrée par ville, curseur CO₂ et écrêtement solaire (15 %)."),
        ("Transparence intégrée :", "Bandeau permanent distinguant « Observé » et « Simulé ERA5 »."),
    ], title_color=C_INDIGO, font_size=11.5)

    add_card(s13, 6.75, 1.35, 5.98, 5.5, C_SOFT_GREEN, C_EMERALD)
    add_bullets(s13, 6.95, 1.48, 5.6, 5.2, "Cycle MLOps Continu (mlops_pipeline.py)", [
        ("Pourquoi pas de SCADA 2026 public ?", "Les régies marocaines ne publient pas de flux temps réel ; les jeux ouverts s'arrêtent en 2017–2024."),
        ("Ingestion (/api/mlops/ingest) :", "Réception de nouvelles mesures, rejet des coupures (< 50 A) et recalcul des retards >= 24 h."),
        ("Détection de dérive (/api/mlops/status) :", "Surveillance glissante sur 14 jours (charge et température)."),
        ("Champion / Challenger (/api/mlops/retrain) :", "Promotion automatique uniquement si le nouveau modèle bat le Champion en validation."),
    ], title_color=C_EMERALD, font_size=11.5)

    # =========================================================================
    # SLIDE 14 : COMPARAISON À LA SITUATION INITIALE & SOUTENANCE
    # =========================================================================
    s14 = prs.slides.add_slide(blank)
    add_header(s14, "13. Bilan Final : Comparaison à la Situation Initiale & Soutenance",
               "Réponse argumentée à la question : « L’amélioration de précision justifie-t-elle la complexité supplémentaire du modèle ? »", 14)

    add_styled_table(s14, 0.6, 1.32, 12.13, 1.85, [
        ["Critère", "Situation initiale (Avant projet)", "Situation finale (Livrable ENSA Fès)"],
        ["Prévision J+1", "Persistance naïve (3 188 kW RMSE) ou biais par fuite", "Protocole anti-fuite J+1 : 1 767,7 kW (+44,6 %) sur Tétouan"],
        ["Rupture estivale", "Effondrement silencieux des arbres (-13,5 MW en juillet)", "ResidualModel + SOTA : -55 % d'erreur estivale"],
        ["Décision bas-carbone", "Aucune visibilité sur l'impact CO₂ ou météo", "3 scénarios Ember/AIE, What-If ΔT, écrêtement solaire & MLOps CT"],
    ], col_widths=[2.4, 4.7, 5.03], header_color=C_DARK, font_size=10)

    ans = [
        ("1. OUI face à la référence naïve :", "Gain robuste de +9,2 % à +44,6 % sur données réelles (confirmé par bootstrap [0,53 ; 0,77]).", C_EMERALD, C_SOFT_GREEN),
        ("2. NON pour les modèles lourds en régime régulier :", "À Marrakech et Laâyoune, Ridge (+20,4 % / +12,1 %) bat ou égale les modèles complexes en < 0,03 s.", C_INDIGO, C_SOFT_INDIGO),
        ("3. OUI pour l'architecture résiduelle & SOTA en rupture :", "Indispensable lors des canicules pour éviter le plafonnement des arbres, tout en gardant à l'esprit que l'incertitude du mix électrique (18,8 %) reste le levier prioritaire.", C_AMBER, C_SOFT_AMBER),
    ]
    for i, (at, ab, ac, af) in enumerate(ans):
        y = 3.35 + i * 1.18
        add_card(s14, 0.6, y, 12.13, 1.05, af, ac)
        add_bullets(s14, 0.82, y + 0.10, 11.7, 0.85, at, [("", ab)], title_color=ac, font_size=11.5)

    prs.save(str(OUT_PPTX))
    print(f"Présentation approfondie générée : {OUT_PPTX} ({OUT_PPTX.stat().st_size / 1024:.1f} Ko, {len(prs.slides)} diapositives)")


if __name__ == "__main__":
    build_presentation()
