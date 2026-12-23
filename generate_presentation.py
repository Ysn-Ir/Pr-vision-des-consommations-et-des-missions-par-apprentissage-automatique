"""Générateur de la présentation PowerPoint officielle (PRESENTATION_PROJET04_ENSA_FES.pptx).

Format 16:9 haute lisibilité, alimenté directement par les artefacts certifiés
(artifacts/results*.json) et les figures haute résolution (artifacts/report_figures/).
"""
from pathlib import Path
import json
from pptx import Presentation
from pptx.util import Inches, Pt
from pptx.dml.color import RGBColor
from pptx.enum.text import PP_ALIGN, MSO_ANCHOR
from pptx.enum.shapes import MSO_SHAPE

ROOT = Path(__file__).parent
ART = ROOT / "artifacts"
FIG_DIR = ART / "report_figures"
OUT_PPTX = ROOT / "PRESENTATION_PROJET04_ENSA_FES.pptx"

# Palette éditoriale cohérente avec l'Observatoire Énergie & Carbone
C_DARK = RGBColor(0x0F, 0x17, 0x2A)       # Slate 900
C_EMERALD = RGBColor(0x06, 0x4E, 0x3B)    # Forest Emerald
C_EMERALD_L = RGBColor(0x10, 0xB9, 0x81)  # Emerald 500
C_INDIGO = RGBColor(0x43, 0x38, 0xCA)     # Indigo 700
C_AMBER = RGBColor(0xD9, 0x77, 0x06)      # Amber 600
C_BG = RGBColor(0xF8, 0xFA, 0xFC)         # Alabaster
C_WHITE = RGBColor(0xFF, 0xFF, 0xFF)
C_BORDER = RGBColor(0xCB, 0xD5, 0xE1)     # Slate 300
C_TEXT = RGBColor(0x1E, 0x29, 0x3B)       # Slate 800
C_MUTED = RGBColor(0x64, 0x74, 0x8B)      # Slate 500
C_ROW_ALT = RGBColor(0xF1, 0xF5, 0xF9)    # Slate 100
C_SOFT_GREEN = RGBColor(0xEC, 0xFD, 0xF5)
C_SOFT_INDIGO = RGBColor(0xEE, 0xF2, 0xFF)
C_SOFT_AMBER = RGBColor(0xFF, 0xFB, 0xEB)

FONT_MAIN = "Calibri"


def load_json(name: str) -> dict:
    return json.loads((ART / name).read_text(encoding="utf-8"))


def set_bg(slide, color: RGBColor):
    bg = slide.background
    fill = bg.fill
    fill.solid()
    fill.fore_color.rgb = color


def add_header(slide, title: str, subtitle: str, page_num: int):
    set_bg(slide, C_BG)
    # Top accent bar
    bar = slide.shapes.add_shape(MSO_SHAPE.RECTANGLE, Inches(0), Inches(0), Inches(13.333), Inches(0.10))
    bar.fill.solid()
    bar.fill.fore_color.rgb = C_EMERALD
    bar.line.fill.background()

    # Title
    tb = slide.shapes.add_textbox(Inches(0.6), Inches(0.25), Inches(11.2), Inches(0.55))
    tf = tb.text_frame
    tf.word_wrap = True
    p = tf.paragraphs[0]
    p.text = title
    p.font.name = FONT_MAIN
    p.font.size = Pt(24)
    p.font.bold = True
    p.font.color.rgb = C_DARK

    # Subtitle
    tb2 = slide.shapes.add_textbox(Inches(0.6), Inches(0.78), Inches(11.5), Inches(0.32))
    p2 = tb2.text_frame.paragraphs[0]
    p2.text = subtitle
    p2.font.name = FONT_MAIN
    p2.font.size = Pt(12.5)
    p2.font.color.rgb = C_MUTED

    # Divider line
    line = slide.shapes.add_shape(MSO_SHAPE.RECTANGLE, Inches(0.6), Inches(1.15), Inches(12.133), Inches(0.02))
    line.fill.solid()
    line.fill.fore_color.rgb = C_BORDER
    line.line.fill.background()

    # Footer
    ft = slide.shapes.add_textbox(Inches(0.6), Inches(7.12), Inches(9.5), Inches(0.28))
    fp = ft.text_frame.paragraphs[0]
    fp.text = "ENSA Fès — Management de projet et transition bas-carbone | Projet 04"
    fp.font.name = FONT_MAIN
    fp.font.size = Pt(9.5)
    fp.font.color.rgb = C_MUTED

    pg = slide.shapes.add_textbox(Inches(11.8), Inches(7.12), Inches(0.93), Inches(0.28))
    pp = pg.text_frame.paragraphs[0]
    pp.alignment = PP_ALIGN.RIGHT
    pp.text = f"{page_num} / 11"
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


def add_bullets(slide, left, top, width, height, title: str, bullets: list[tuple[str, str]], title_color=C_EMERALD, font_size=12.5):
    tb = slide.shapes.add_textbox(Inches(left), Inches(top), Inches(width), Inches(height))
    tf = tb.text_frame
    tf.word_wrap = True

    p0 = tf.paragraphs[0]
    p0.text = title
    p0.font.name = FONT_MAIN
    p0.font.size = Pt(14.5)
    p0.font.bold = True
    p0.font.color.rgb = title_color
    p0.space_after = Pt(6)

    for lead, body in bullets:
        p = tf.add_paragraph()
        p.space_after = Pt(5)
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

    tb = slide.shapes.add_textbox(Inches(left + 0.18), Inches(top + 0.12), Inches(width - 0.25), Inches(height - 0.2))
    tf = tb.text_frame
    tf.word_wrap = True
    p1 = tf.paragraphs[0]
    p1.text = label.upper()
    p1.font.name = FONT_MAIN
    p1.font.size = Pt(9.5)
    p1.font.bold = True
    p1.font.color.rgb = C_MUTED

    p2 = tf.add_paragraph()
    p2.text = value
    p2.font.name = FONT_MAIN
    p2.font.size = Pt(22)
    p2.font.bold = True
    p2.font.color.rgb = accent
    p2.space_before = Pt(3)
    p2.space_after = Pt(2)

    p3 = tf.add_paragraph()
    p3.text = sub
    p3.font.name = FONT_MAIN
    p3.font.size = Pt(10.5)
    p3.font.color.rgb = C_TEXT


def add_styled_table(slide, left, top, width, height, rows: list[list[str]], col_widths=None, header_color=C_EMERALD, font_size=10.5):
    n_rows = len(rows)
    n_cols = len(rows[0])
    table_shape = slide.shapes.add_table(n_rows, n_cols, Inches(left), Inches(top), Inches(width), Inches(height))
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
            p.font.bold = (r_idx == 0 or (r_idx == n_rows - 1 and "SOTA" in str(rows[r_idx][0])))
            p.font.color.rgb = C_WHITE if r_idx == 0 else C_TEXT
    return table_shape


def build_presentation():
    res_tet = load_json("results.json")
    res_mk = load_json("results_marrakech.json")
    res_la = load_json("results_laayoune.json")
    res_fes = load_json("results_fes.json")

    prs = Presentation()
    prs.slide_width = Inches(13.333)
    prs.slide_height = Inches(7.5)
    blank = prs.slide_layouts[6]

    # =========================================================================
    # SLIDE 1 : COVER (HERO DARK)
    # =========================================================================
    s1 = prs.slides.add_slide(blank)
    set_bg(s1, C_DARK)

    # Left vertical emerald ribbon
    rib = s1.shapes.add_shape(MSO_SHAPE.RECTANGLE, Inches(0), Inches(0), Inches(0.28), Inches(7.5))
    rib.fill.solid()
    rib.fill.fore_color.rgb = C_EMERALD_L
    rib.line.fill.background()

    # Eyebrow badge
    badge = s1.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE, Inches(0.9), Inches(1.1), Inches(5.8), Inches(0.45))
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

    # Main Title
    t_box = s1.shapes.add_textbox(Inches(0.9), Inches(1.85), Inches(11.4), Inches(1.8))
    t_tf = t_box.text_frame
    t_tf.word_wrap = True
    tp = t_tf.paragraphs[0]
    tp.text = "Projet 04 — Prévision des Consommations Électriques et des Émissions par Apprentissage Automatique"
    tp.font.name = FONT_MAIN
    tp.font.size = Pt(34)
    tp.font.bold = True
    tp.font.color.rgb = C_WHITE

    # Subtitle
    sub_box = s1.shapes.add_textbox(Inches(0.9), Inches(3.75), Inches(11.2), Inches(0.9))
    sub_tf = sub_box.text_frame
    sub_tf.word_wrap = True
    sp = sub_tf.paragraphs[0]
    sp.text = "Module : Management de projet et transition bas-carbone (Génie Informatique & IA)\nTerritoire pilote : Tanger–Tétouan–Al Hoceïma  •  Extension : Marrakech, Laâyoune, Fès–Meknès"
    sp.font.name = FONT_MAIN
    sp.font.size = Pt(15)
    sp.font.color.rgb = RGBColor(0xCB, 0xD5, 0xE1)

    # Bottom KPI strip on cover
    cover_cards = [
        ("4 Territoires", "Tétouan • Marrakech • Laâyoune • Fès", C_EMERALD_L),
        ("+44,6 % RMSE", "Ensemble SOTA Hybride (Tétouan)", RGBColor(0x81, 0x8C, 0xF8)),
        ("Protocole J+1", "Zéro fuite • Retards >= 24 h", RGBColor(0x38, 0xBD, 0xF8)),
        ("EcoGrid & MLOps", "API Live 2026 + Pipeline CT", RGBColor(0xFB, 0xBF, 0x24)),
    ]
    for i, (k_t, k_s, k_c) in enumerate(cover_cards):
        x = 0.9 + i * 2.95
        card = s1.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE, Inches(x), Inches(5.35), Inches(2.75), Inches(1.25))
        card.adjustments[0] = 0.08
        card.fill.solid()
        card.fill.fore_color.rgb = RGBColor(0x1E, 0x29, 0x3B)
        card.line.color.rgb = k_c
        tf = card.text_frame
        tf.word_wrap = True
        p1 = tf.paragraphs[0]
        p1.text = k_t
        p1.font.name = FONT_MAIN
        p1.font.size = Pt(18)
        p1.font.bold = True
        p1.font.color.rgb = k_c
        p2 = tf.add_paragraph()
        p2.text = k_s
        p2.font.name = FONT_MAIN
        p2.font.size = Pt(11)
        p2.font.color.rgb = RGBColor(0xE2, 0xE8, 0xF0)

    # =========================================================================
    # SLIDE 2 : PROBLEMATIQUE, DISTINCTION & OBJECTIFS
    # =========================================================================
    s2 = prs.slides.add_slide(blank)
    add_header(s2, "1. Contexte, Problématique & Distinction des Grandeurs",
               "Séance 1 — Explorer le problème, formuler la question et fixer des objectifs mesurables (O1–O6)", 2)

    add_card(s2, 0.6, 1.38, 5.9, 2.55, C_SOFT_INDIGO, C_INDIGO)
    add_bullets(s2, 0.8, 1.52, 5.5, 2.3, "Question centrale du projet", [
        ("Défi métier :", "Anticiper la courbe de charge à J+1 (24 h) pour réduire les turbines de pointe carbonées et intégrer le solaire."),
        ("Piège fréquent :", "Les fuites d'information (< 24 h) ou le découpage aléatoire donnent des scores irréalistes."),
        ("Problématique :", "Un modèle ML bat-il une référence statistique simple, de façon stable dans le temps et interprétable ?"),
    ], title_color=C_INDIGO, font_size=12)

    add_card(s2, 6.75, 1.38, 5.98, 2.55, C_SOFT_GREEN, C_EMERALD)
    add_bullets(s2, 6.95, 1.52, 5.6, 2.3, "Distinction stricte : Observé vs Calculé vs Simulé", [
        ("Observé (Mesuré) :", "Charge active en kW (Tétouan SCADA, Marrakech 22 kV) et courant en A (Laâyoune 22 kV)."),
        ("Calculé :", "Émissions CO₂ (tCO₂) = Énergie (kWh) × Facteur d'intensité du mix (Ember / AIE)."),
        ("Simulé (Transposition) :", "Fès–Meknès calibrée sur météo réelle ERA5 2023 (aucun SCADA public RADEEF/ONEE)."),
    ], title_color=C_EMERALD, font_size=12)

    add_styled_table(s2, 0.6, 4.15, 12.13, 2.75, [
        ["Code", "Objectif mesurable", "Critère de vérification", "Verdict"],
        ["O1", "Établir des références solides", "Naïve 24 h (3 188 kW) & SARX(24,168) (2 239 kW)", "Atteint"],
        ["O2–O3", "Comparer ≥ 3 modèles sans fuite", "7 modèles ML/DL sous protocole J+1 ; gain +44,6 % RMSE", "Atteint"],
        ["O4", "Stabilité temporelle (canicule)", "Décrochage juillet (-13,5 MW) réduit de 55 % par ResidualModel", "Atteint"],
        ["O5–O6", "Coût, lisibilité & Scénarios CO₂", "Fit < 2 s ; lag_24 dominant ; 3 scénarios Ember/AIE (18,8 % d'écart)", "Atteint"],
    ], col_widths=[1.1, 3.6, 5.83, 1.6], font_size=10.5)

    # =========================================================================
    # SLIDE 3 : MANAGEMENT DE PROJET (WBS, RACI, RISQUES, BUDGET)
    # =========================================================================
    s3 = prs.slides.add_slide(blank)
    add_header(s3, "2. Management de Projet : WBS, Risques & Budget",
               "Séances 2, 4 & 5 — Périmètre, découpage des travaux, maîtrise des risques et équilibre CAPEX / OPEX", 3)

    add_card(s3, 0.6, 1.38, 6.1, 2.8)
    add_bullets(s3, 0.8, 1.5, 5.7, 2.6, "Découpage WBS & Gouvernance RACI", [
        ("Lot 1 — Données :", "Scouting CC BY 4.0, audit qualité, nettoyage capteurs, calendrier marocain."),
        ("Lot 2 — Modélisation :", "Protocole J+1 anti-fuite (>= 24 h), Ridge, GBDTs, Deep GRU-Attention, SOTA."),
        ("Lot 3 — Évaluation :", "Validation glissante, bootstrap 2 000 tirages, stabilité estivale."),
        ("Lot 4 — Déploiement :", "API FastAPI, Dashboard EcoGrid, pipeline MLOps CT et rapport PDF."),
    ], title_color=C_EMERALD, font_size=11.5)

    add_kpi_card(s3, 6.95, 1.38, 2.8, 1.3, "CAPEX (Investissement)", "0 MAD", "Données ouvertes CC BY 4.0 & matériel local", C_EMERALD)
    add_kpi_card(s3, 9.93, 1.38, 2.8, 1.3, "OPEX (350 h équipe)", "35 000 MAD", "100 MAD/h académique • 0 MAD Cloud/API", C_INDIGO)

    add_card(s3, 6.95, 2.83, 5.78, 1.35, C_SOFT_AMBER, C_AMBER)
    add_bullets(s3, 7.15, 2.93, 5.4, 1.15, "Bénéfice décisionnel attendu", [
        ("Réduction erreur :", "Jusqu'à -44,6 % de RMSE → dimensionnement plus fin des réserves tournantes."),
        ("Transition :", "Quantification directe de l'écrêtement solaire diurne (-15 % pointe)."),
    ], title_color=C_AMBER, font_size=11)

    add_styled_table(s3, 0.6, 4.35, 12.13, 2.55, [
        ["ID", "Risque majeur identifié", "Score", "Réponse technique implémentée", "Statut"],
        ["R1", "Fuite d'information future", "6", "Retards strictement >= 24 h + découpage chronologique", "Écarté"],
        ["R2", "Plafonnement estival des arbres", "6", "ResidualModel sur écart à la veille + Ensemble SOTA", "Résolu"],
        ["R3", "Coupure capteur (Laâyoune 0.0 A)", "6", "Détection < 50 A et interpolation temporelle pré-lag", "Résolu"],
        ["R4–R5", "Surapprentissage & Incertitude CO₂", "6", "Régularisation XGBoost/Ridge + 3 scénarios Ember/AIE", "Maîtrisé"],
    ], col_widths=[1.0, 3.6, 1.0, 5.13, 1.4], header_color=C_DARK, font_size=10)

    # =========================================================================
    # SLIDE 4 : DATA SCOUTING & AUDIT QUALITE
    # =========================================================================
    s4 = prs.slides.add_slide(blank)
    add_header(s4, "3. Repérage des Données & Audit Qualité Multi-Territoires",
               "Séance 3 — Sources certifiées CC BY 4.0 et correction d'anomalies capteurs avant modélisation", 4)

    add_styled_table(s4, 0.6, 1.4, 12.13, 2.5, [
        ["Territoire", "Source primaire", "Résolution & Période", "Volume horaire", "Qualité & Corrections"],
        ["Tétouan", "UCI n° 849 (Amendis SCADA)", "10 min • 2017", "8 545 h", "0 doublon, 0 NaN, unité kW vérifiée"],
        ["Marrakech", "Zenodo 16423697 (22 kV)", "30 min • 2023–2024", "8 567 h", "Réindexation horaire propre, pointe diurne 15h"],
        ["Laâyoune", "Zenodo 16423697 (5 départs)", "10 min • 2022–2023", "8 575 h", "13 h de coupure à 0.0 A corrigées (interpolation)"],
        ["Fès–Meknès", "Open-Meteo ERA5 (Simulé)", "1 h • 2023", "8 569 h", "Météo réelle (-1,2°C à +46,3°C) + transfert"],
    ], col_widths=[1.9, 3.1, 2.4, 1.6, 3.13], font_size=10.5)

    add_card(s4, 0.6, 4.15, 5.9, 2.7, C_SOFT_AMBER, C_AMBER)
    add_bullets(s4, 0.8, 4.28, 5.5, 2.4, "Audit critique : Coupure capteur à Laâyoune", [
        ("Anomalie détectée :", "13 heures consécutives à 0.0 A (28–29 janv. 2023) dans les données brutes."),
        ("Impact initial :", "Contamination de lag_24 et roll_24 → effondrement du modèle sur l'essai (+0,21 % seulement)."),
        ("Correction :", "Filtrage < 50 A et interpolation temporelle avant le calcul des retards → gain restauré à +9,2 % / +12,1 %."),
    ], title_color=C_AMBER, font_size=11.5)

    add_card(s4, 6.75, 4.15, 5.98, 2.7, C_SOFT_GREEN, C_EMERALD)
    add_bullets(s4, 6.95, 4.28, 5.6, 2.4, "Ingénierie de variables sans fuite (J+1)", [
        ("Calendrier marocain :", "Heure cyclique (sin/cos), jour semaine, week-end, jours fériés 2017–2024, Ramadan."),
        ("Thermie ERA5 :", "Degrés-jours chauffage (HDD < 15°C) et climatisation (CDD > 18°C), inertie temp_roll_24."),
        ("Retards >= 24 h :", "lag_24, lag_48, lag_72, lag_168, tendances diff_24_48 et diff_24_168."),
    ], title_color=C_EMERALD, font_size=11.5)

    # =========================================================================
    # SLIDE 5 : ARCHITECTURES MODELES (CLASSIQUES -> DEEP -> SOTA)
    # =========================================================================
    s5 = prs.slides.add_slide(blank)
    add_header(s5, "4. Architecture de Modélisation : Du Linéaire au Deep & SOTA",
               "Combinaison rigoureuse de modèles linéaires, arbres résiduels, réseaux profonds PyTorch et optimisation convexe", 5)

    arch_cards = [
        ("1. Références & Linéaire", "Naïve 24 h, SARX & Ridge(alpha=10)", [
            ("Rôle :", "Étalons indispensables et capacité d'extrapolation thermique linéaire."),
            ("Force :", "Très rapide (< 0,03 s), interprétable, excellent à Marrakech (+20,4 %)."),
        ], C_MUTED),
        ("2. Arbres Résiduels", "ResidualModel(XGBoost / HistGBR)", [
            ("Principe :", "Prédit l'écart Δ = Y_t − Y_{t-24} au lieu du niveau brut."),
            ("Impact :", "Élimine le plafonnement estival des arbres et réduit l'erreur de 55 % en juillet."),
        ], C_INDIGO),
        ("3. Deep Learning (PyTorch)", "MLP Résiduel & GRU-Attention", [
            ("Architecture :", "GRU 2 couches + Multi-Head Self-Attention + bloc contextuel GELU + résidu lag_24."),
            ("Résultat :", "+38,4 % sur Tétouan (GRU-Attn) et +73,9 % sur Fès (MLP Résiduel)."),
        ], C_AMBER),
        ("4. Ensemble SOTA Hybride", "SOTAEnsembleModel (Optimisé Val)", [
            ("Méthode :", "Combinaison convexe (w >= 0, Σw = 1) optimisée uniquement sur la validation."),
            ("Record :", "Atteint 1 767,7 kW RMSE (+44,6 %) et 2,06 % MAPE sur Tétouan."),
        ], C_EMERALD),
    ]
    for i, (ct, cs, cb, cc) in enumerate(arch_cards):
        col = i % 2
        row = i // 2
        x = 0.6 + col * 6.2
        y = 1.4 + row * 2.75
        add_card(s5, x, y, 5.93, 2.55)
        bar = s5.shapes.add_shape(MSO_SHAPE.RECTANGLE, Inches(x), Inches(y), Inches(5.93), Inches(0.08))
        bar.fill.solid()
        bar.fill.fore_color.rgb = cc
        bar.line.fill.background()
        add_bullets(s5, x + 0.2, y + 0.18, 5.5, 2.25, f"{ct} — {cs}", cb, title_color=cc, font_size=11.5)

    # =========================================================================
    # SLIDE 6 : RESULTATS TETOUAN (TABLEAU + FIGURE 1)
    # =========================================================================
    s6 = prs.slides.add_slide(blank)
    add_header(s6, "5. Résultats Certifiés sur le Territoire Pilote : Tétouan",
               "Évaluation hors-échantillon (Novembre–Décembre 2017, 1 440 heures) — Protocole anti-fuite J+1", 6)

    tm = res_tet["test_metrics"]
    tet_rows = [["Modèle (Tétouan Essai)", "MAE (kW)", "RMSE (kW)", "MAPE", "Gain RMSE"]]
    order = [
        "Référence (Naïve 24 h)",
        "Forêt aléatoire",
        "Régression linéaire (Ridge)",
        "XGBoost",
        "Réseau de Neurones (MLP Résiduel)",
        "Deep GRU-Attention (PyTorch)",
        "HistGradientBoosting (Résiduel)",
        "XGBoost sur écart à la veille",
        "Ensemble SOTA (Hybride)",
    ]
    for m in order:
        v = tm[m]
        tet_rows.append([m, f"{v['MAE']:,.1f}", f"{v['RMSE']:,.1f}", f"{v['MAPE_%']:.2f}%", f"{v['gain_RMSE_%']:+.1f}%"])

    add_styled_table(s6, 0.55, 1.4, 6.45, 5.35, tet_rows, col_widths=[3.15, 0.85, 0.9, 0.7, 0.85], header_color=C_INDIGO, font_size=9.5)

    add_card(s6, 7.15, 1.4, 5.6, 5.35)
    s6.shapes.add_picture(str(FIG_DIR / "fig1_tetouan_benchmark.png"), Inches(7.25), Inches(1.55), width=Inches(5.4))
    add_bullets(s6, 7.3, 4.35, 5.3, 2.2, "Enseignements clés sur Tétouan", [
        ("Meilleur score :", "Ensemble SOTA Hybride à 1 767,7 kW (+44,6 % vs Naïve)."),
        ("Variables dominantes :", "lag_24 (87,6 %), dow (5,5 %), diff_24_168 (2,4 %)."),
        ("Apport Deep :", "GRU-Attention (+38,4 %) renforce la diversité de l'ensemble."),
    ], title_color=C_EMERALD, font_size=11)

    # =========================================================================
    # SLIDE 7 : STABILITE SAISONNIERE & PROFILS (FIGURES 2 & 3)
    # =========================================================================
    s7 = prs.slides.add_slide(blank)
    add_header(s7, "6. Stabilité Temporelle & Signatures Climatiques Marocaines",
               "Résolution du décrochage estival (juillet) et comparaison des pointes horaires par climat", 7)

    add_card(s7, 0.6, 1.38, 6.0, 3.35)
    s7.shapes.add_picture(str(FIG_DIR / "fig2_seasonality.png"), Inches(0.7), Inches(1.48), width=Inches(5.8))

    add_card(s7, 6.75, 1.38, 5.98, 3.35)
    s7.shapes.add_picture(str(FIG_DIR / "fig3_hourly_profiles.png"), Inches(6.85), Inches(1.48), width=Inches(5.78))

    add_card(s7, 0.6, 4.9, 5.98, 2.0, C_SOFT_AMBER, C_AMBER)
    add_bullets(s7, 0.8, 5.02, 5.6, 1.75, "Pourquoi le modèle résiduel est vital en été", [
        ("Échec des arbres classiques :", "En juillet, XGBoost standard plafonne aux valeurs d'hiver/printemps (RMSE 16 713 kW, biais -13,5 MW)."),
        ("Solution ResidualModel :", "Apprend Δ = Y_t − Y_{t-24} et réduit l'erreur estivale de 55 %."),
    ], title_color=C_AMBER, font_size=11)

    add_card(s7, 6.75, 4.9, 5.98, 2.0, C_SOFT_INDIGO, C_INDIGO)
    add_bullets(s7, 6.95, 5.02, 5.6, 1.75, "Contrastes territoriaux observés", [
        ("Marrakech (semi-aride) :", "Pointe diurne à 15h00 liée à la climatisation."),
        ("Tétouan & Laâyoune :", "Pointe nocturne à 20h00–21h00 (éclairage & activité résidentielle)."),
    ], title_color=C_INDIGO, font_size=11)

    # =========================================================================
    # SLIDE 8 : BENCHMARK MULTI-VILLES & LECON DEEP LEARNING
    # =========================================================================
    s8 = prs.slides.add_slide(blank)
    add_header(s8, "7. Benchmark Multi-Territoires & Leçon sur le Deep Learning",
               "Sélection stricte sur validation chronologique : la complexité n'est retenue que si elle prouve son gain", 8)

    add_styled_table(s8, 0.6, 1.45, 12.13, 2.45, [
        ["Territoire", "Nature", "Modèle retenu (validation)", "RMSE Essai", "MAE Essai", "MAPE", "Gain RMSE"],
        ["Tétouan", "Observé (kW)", res_tet["selected_on_validation"], f"{res_tet['test_metrics'][res_tet['selected_on_validation']]['RMSE']:,.1f} kW", f"{res_tet['test_metrics'][res_tet['selected_on_validation']]['MAE']:,.1f} kW", "2.06 %", "+41.9 % (SOTA +44.6 %)"],
        ["Marrakech", "Observé (kW)", res_mk["selected_on_validation"], f"{res_mk['test_metrics'][res_mk['selected_on_validation']]['RMSE']:,.1f} kW", f"{res_mk['test_metrics'][res_mk['selected_on_validation']]['MAE']:,.1f} kW", "9.46 %", "+17.3 % (Ridge +20.4 %)"],
        ["Laâyoune", "Observé (A)", res_la["selected_on_validation"], f"{res_la['test_metrics'][res_la['selected_on_validation']]['RMSE']:,.1f} A", f"{res_la['test_metrics'][res_la['selected_on_validation']]['MAE']:,.1f} A", "4.06 %", "+9.2 % (Ridge +12.1 %)"],
        ["Fès–Meknès", "Simulé ERA5", res_fes["selected_on_validation"], f"{res_fes['test_metrics'][res_fes['selected_on_validation']]['RMSE']:,.1f} kW", f"{res_fes['test_metrics'][res_fes['selected_on_validation']]['MAE']:,.1f} kW", "1.79 %", "+73.9 %"],
    ], col_widths=[1.7, 1.5, 3.2, 1.4, 1.35, 1.0, 1.98], font_size=10)

    add_card(s8, 0.6, 4.15, 5.9, 2.7, C_SOFT_GREEN, C_EMERALD)
    add_bullets(s8, 0.8, 4.28, 5.5, 2.4, "Quand le Deep Learning apporte un vrai gain", [
        ("Tétouan (+44,6 % SOTA) :", "GRU-Attention (+38,4 %) fournit une diversité neuronale utile à l'ensemble."),
        ("Fès–Meknès (+73,9 %) :", "Le MLP Résiduel capture les non-linéarités thermiques (-1,2°C à +46,3°C) mieux que la régression linéaire (+70,6 %)."),
    ], title_color=C_EMERALD, font_size=11.5)

    add_card(s8, 6.75, 4.15, 5.98, 2.7, C_SOFT_INDIGO, C_INDIGO)
    add_bullets(s8, 6.95, 4.28, 5.6, 2.4, "Quand les modèles simples gagnent", [
        ("Marrakech & Laâyoune :", "Sur ~5 300 h d'entraînement et départs 22 kV bruités, GRU-Attention surapprend (-13,0 % à Laâyoune)."),
        ("Garde-fou automatique :", "L'optimiseur convexe SOTA lui attribue automatiquement un poids de 0.0 sur validation."),
    ], title_color=C_INDIGO, font_size=11.5)

    # =========================================================================
    # SLIDE 9 : BILAN CARBONE & INCERTITUDE DU MIX (FIGURE 4)
    # =========================================================================
    s9 = prs.slides.add_slide(blank)
    add_header(s9, "8. Émissions de CO₂ & Transition Bas-Carbone",
               "Sur 60 jours d'essai à Tétouan (92,8 GWh observés vs 93,8 GWh prévus), l'incertitude du mix domine l'erreur ML", 9)

    add_card(s9, 0.6, 1.4, 12.13, 3.25)
    s9.shapes.add_picture(str(FIG_DIR / "fig4_co2_scenarios.png"), Inches(1.4), Inches(1.48), width=Inches(10.5))

    add_kpi_card(s9, 0.6, 4.85, 3.8, 1.95, "Erreur du modèle prédictif", "+1,05 %", "92,8 GWh observés vs 93,8 GWh prévus\nÉcart négligeable pour la planification", C_INDIGO)
    add_kpi_card(s9, 4.75, 4.85, 3.8, 1.95, "Incertitude du mix carbone", "18,8 %", "Δ = 11 625 tCO₂ entre Bas (0,596)\net Haut (0,720 kgCO₂/kWh)", C_AMBER)
    add_kpi_card(s9, 8.9, 4.85, 3.83, 1.95, "Levier d'action prioritaire", "18 × plus fort", "Décarboner le mix & écrêter 15 % par solaire\nprime sur le raffinement algorithmique", C_EMERALD)

    # =========================================================================
    # SLIDE 10 : APPLICATION ECOGRID & MLOPS CT
    # =========================================================================
    s10 = prs.slides.add_slide(blank)
    add_header(s10, "9. Plateforme EcoGrid Maroc & Cycle MLOps Continu",
               "Application web opérationnelle (FastAPI + Bento UI) prête pour l'exploitation 2026+ dès connexion d'un flux SCADA", 10)

    add_card(s10, 0.6, 1.4, 5.9, 5.45)
    add_bullets(s10, 0.8, 1.55, 5.5, 5.1, "Interface Web & API REST (api.py)", [
        ("Mode Validation Historique :", "Courbe 24 h, observé réseau, IC 90 %, résidus horaires et décomposition Z1/Z2/Z3 (Tétouan)."),
        ("Mode Temps Réel (/api/forecast-live) :", "Météo Open-Meteo en direct pour aujourd'hui (2026) + profil saisonnier pour les 4 villes."),
        ("Simulateur What-If & Carbone :", "Curseur ΔT (-5°C à +5°C) calibré par ville, intensité carbone et écrêtement solaire (15 %)."),
        ("Vues analytiques :", "Benchmark modèles, importance des variables (/api/feature-importance) et saisonnalité."),
    ], title_color=C_INDIGO, font_size=12)

    add_card(s10, 6.75, 1.4, 5.98, 5.45, C_SOFT_GREEN, C_EMERALD)
    add_bullets(s10, 6.95, 1.55, 5.6, 5.1, "Pipeline MLOps Continu (mlops_pipeline.py)", [
        ("Pourquoi pas de SCADA 2026 public ?", "Les régies marocaines ne publient pas de flux temps réel ; les derniers jeux ouverts datent de 2017–2024."),
        ("Ingestion (/api/mlops/ingest) :", "Réception de nouvelles mesures, rejet des coupures (< 50 A) et recalcul des retards >= 24 h."),
        ("Monitoring (/api/mlops/status) :", "Détection de dérive 14 jours (Data & Température Drift) sur chaque territoire."),
        ("Champion / Challenger (/api/mlops/retrain) :", "Réentraînement glissant et promotion automatique uniquement si le Challenger bat le Champion."),
    ], title_color=C_EMERALD, font_size=12)

    # =========================================================================
    # SLIDE 11 : CONCLUSION & SOUTENANCE
    # =========================================================================
    s11 = prs.slides.add_slide(blank)
    add_header(s11, "10. Conclusion Critique & Réponse de Soutenance",
               "Séance 7 — « L’amélioration de précision justifie-t-elle la complexité supplémentaire du modèle ? »", 11)

    ans = [
        ("1. OUI face à la référence naïve", "Le passage aux variables calendaires, météo et retards >= 24 h réduit le RMSE de +9,2 % à +44,6 % sur données réelles (confirmé par bootstrap).", C_EMERALD, C_SOFT_GREEN),
        ("2. NON pour les modèles lourds en régime régulier", "À Marrakech et Laâyoune, une régression Ridge régularisée (+20,4 % / +12,1 %) surpasse ou égale des architectures complexes à coût nul (< 0,03 s).", C_INDIGO, C_SOFT_INDIGO),
        ("3. OUI pour l'architecture résiduelle & SOTA en rupture", "Face aux canicules estivales (juillet), ResidualModel empêche l'effondrement des arbres (-55 % d'erreur) et l'Ensemble SOTA atteint 2,06 % MAPE à Tétouan.", C_AMBER, C_SOFT_AMBER),
    ]
    for i, (at, ab, ac, af) in enumerate(ans):
        y = 1.45 + i * 1.5
        add_card(s11, 0.6, y, 12.13, 1.3, af, ac)
        add_bullets(s11, 0.85, y + 0.14, 11.6, 1.05, at, [("", ab)], title_color=ac, font_size=12.5)

    # Final takeaway strip
    foot = s11.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE, Inches(0.6), Inches(6.05), Inches(12.13), Inches(0.85))
    foot.adjustments[0] = 0.08
    foot.fill.solid()
    foot.fill.fore_color.rgb = C_DARK
    foot.line.fill.background()
    fp = foot.text_frame.paragraphs[0]
    fp.alignment = PP_ALIGN.CENTER
    fp.text = "Message clé : La complexité algorithmique n'est jamais une fin en soi — elle doit être validée sans fuite, justifiée face à la référence, et mise au service de la transition bas-carbone."
    fp.font.name = FONT_MAIN
    fp.font.size = Pt(12.5)
    fp.font.bold = True
    fp.font.color.rgb = C_WHITE

    prs.save(str(OUT_PPTX))
    print(f"Présentation générée avec succès : {OUT_PPTX} ({OUT_PPTX.stat().st_size / 1024:.1f} Ko)")


if __name__ == "__main__":
    build_presentation()
