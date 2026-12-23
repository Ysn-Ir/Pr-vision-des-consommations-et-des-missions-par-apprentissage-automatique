"""Générateur de la présentation PowerPoint basée sur un template générique minimaliste
(artifacts/template_minimal.pptx) — 14 diapositives en français pour la soutenance
ENSA Fès (Projet 04 : Prévision des consommations et des émissions par ML).
"""
from pathlib import Path
import json
from pptx import Presentation
from pptx.util import Inches, Pt
from pptx.dml.color import RGBColor
from pptx.enum.text import PP_ALIGN, MSO_ANCHOR

ROOT = Path(__file__).parent
ART = ROOT / "artifacts"
FIG_DIR = ART / "report_figures"
TEMPLATE_PATH = ART / "template_minimal.pptx"
OUT_PPTX = ROOT / "PRESENTATION_PROJET04_ENSA_FES_FR.pptx"

C_DARK = RGBColor(0x1E, 0x29, 0x3B)
C_ACCENT = RGBColor(0x1B, 0x43, 0x32)  # Deep forest green (from template family)
C_MUTED = RGBColor(0x47, 0x55, 0x69)
C_WHITE = RGBColor(0xFF, 0xFF, 0xFF)
C_ALT = RGBColor(0xF1, 0xF5, 0xF9)


def load_json(name: str) -> dict:
    return json.loads((ART / name).read_text(encoding="utf-8"))


def clear_existing_slides(prs: Presentation):
    """Supprime les diapositives d'exemple du template tout en conservant le masque et les layouts."""
    xml_slides = prs.slides._sldIdLst
    for sldId in list(xml_slides):
        rId = sldId.rId
        prs.part.drop_rel(rId)
        xml_slides.remove(sldId)


def fill_bullets(placeholder, items: list[tuple[str, str]], font_size=13.5):
    tf = placeholder.text_frame
    tf.clear()
    tf.word_wrap = True
    for idx, (lead, body) in enumerate(items):
        p = tf.paragraphs[0] if idx == 0 else tf.add_paragraph()
        p.space_after = Pt(8)
        if lead:
            r1 = p.add_run()
            r1.text = f"• {lead} "
            r1.font.size = Pt(font_size)
            r1.font.bold = True
            r1.font.color.rgb = C_DARK
        r2 = p.add_run()
        r2.text = body if lead else f"• {body}"
        r2.font.size = Pt(font_size)
        r2.font.color.rgb = C_MUTED if lead else C_DARK


def add_table(slide, left, top, width, height, rows: list[list[str]], col_widths=None, font_size=10.5):
    tbl_shape = slide.shapes.add_table(len(rows), len(rows[0]), Inches(left), Inches(top), Inches(width), Inches(height))
    tbl = tbl_shape.table
    if col_widths:
        for i, w in enumerate(col_widths):
            tbl.columns[i].width = Inches(w)
    for r_i, row in enumerate(rows):
        for c_i, val in enumerate(row):
            cell = tbl.cell(r_i, c_i)
            cell.vertical_anchor = MSO_ANCHOR.MIDDLE
            cell.fill.solid()
            if r_i == 0:
                cell.fill.fore_color.rgb = C_ACCENT
            else:
                cell.fill.fore_color.rgb = C_WHITE if r_i % 2 == 1 else C_ALT
            p = cell.text_frame.paragraphs[0]
            p.text = str(val)
            p.alignment = PP_ALIGN.LEFT if c_i == 0 else PP_ALIGN.CENTER
            p.font.size = Pt(font_size)
            p.font.bold = (r_i == 0 or ("SOTA" in str(rows[r_i][0]) and r_i == len(rows) - 1))
            p.font.color.rgb = C_WHITE if r_i == 0 else C_DARK
    return tbl_shape


def add_slide_title(slide, title_text: str):
    tb = slide.shapes.add_textbox(Inches(0.75), Inches(0.45), Inches(11.8), Inches(0.65))
    p = tb.text_frame.paragraphs[0]
    p.text = title_text
    p.font.size = Pt(24)
    p.font.bold = True
    p.font.color.rgb = C_ACCENT


def build_presentation():
    res_tet = load_json("results.json")
    res_mk = load_json("results_marrakech.json")
    res_la = load_json("results_laayoune.json")
    res_fes = load_json("results_fes.json")

    prs = Presentation(str(TEMPLATE_PATH))
    clear_existing_slides(prs)

    L_TITLE = prs.slide_layouts[0]     # Title Slide (0: Title, 1: Subtitle)
    L_SECTION = prs.slide_layouts[1]   # Section Header (0: Section title)
    L_BODY = prs.slide_layouts[2]      # Title and Body (0: Title, 1: Body)
    L_TWOCOL = prs.slide_layouts[3]    # Title and Two Column (0: Title, 1: Left, 2: Right)
    L_BLANK = prs.slide_layouts[5]     # Blank

    # -------------------------------------------------------------------------
    # SLIDE 1 : TITRE
    # -------------------------------------------------------------------------
    s1 = prs.slides.add_slide(L_TITLE)
    s1.placeholders[0].text = "Projet 04 — Prévision des Consommations Électriques et des Émissions par Apprentissage Automatique"
    s1.placeholders[1].text = (
        "ÉCOLE NATIONALE DES SCIENCES APPLIQUÉES DE FÈS\n"
        "Module : Management de projet et transition bas-carbone (Génie Informatique & IA)\n"
        "Territoire pilote : Tanger–Tétouan–Al Hoceïma  •  Extension : Marrakech, Laâyoune, Fès–Meknès"
    )

    # -------------------------------------------------------------------------
    # SLIDE 2 : DIFFICULTÉ CONCRÈTE & QUESTION À RÉSOUDRE (ORATEUR 1)
    # -------------------------------------------------------------------------
    s2 = prs.slides.add_slide(L_TWOCOL)
    s2.placeholders[0].text = "1. Genèse du Projet & Question à Résoudre (Séance 1)"
    fill_bullets(s2.placeholders[1], [
        ("Difficulté concrète initiale :", "Anticiper la pointe électrique à J+1 (24 h) pour limiter le recours aux centrales de pointe carbonées et planifier le solaire."),
        ("Constat de départ :", "Les prévisions naïves (persistance 24 h) restent imprécises (3 188 kW RMSE), tandis que des modèles biaisés par fuite d'information donnent des scores illusoires."),
        ("Question centrale :", "Un modèle ML prévoit-il la consommation et les émissions CO₂ plus précisément qu'une référence simple, de manière stable et lisible ?"),
    ], font_size=13.5)
    fill_bullets(s2.placeholders[2], [
        ("Observé (Mesuré) :", "Puissance active (kW) à Tétouan (SCADA Amendis) et Marrakech (22 kV) ; courant (A) à Laâyoune."),
        ("Calculé :", "Émissions de CO₂ (tCO₂) = Énergie (kWh) × Facteur d'intensité du mix (3 scénarios Ember / AIE)."),
        ("Simulé (Transposition) :", "Fès–Meknès calibrée sur météo réelle ERA5 2023 (-1,2°C à +46,3°C), faute de SCADA public RADEEF/ONEE."),
    ], font_size=13.5)

    # -------------------------------------------------------------------------
    # SLIDE 3 : OBJECTIFS MESURABLES (O1–O6) & PÉRIMÈTRE (ORATEUR 1)
    # -------------------------------------------------------------------------
    s3 = prs.slides.add_slide(L_BLANK)
    add_slide_title(s3, "2. Charte de Projet & Bilan des 6 Objectifs Mesurables (Séances 1 & 2)")
    add_table(s3, 0.75, 1.3, 11.8, 3.6, [
        ["Code", "Objectif", "Critère de vérification", "Résultat certifié obtenu", "Verdict"],
        ["O1", "Références solides", "MAE & RMSE Naïve 24 h et SARX", "Naïve : 3 188 kW | SARX : 2 239 kW", "Atteint"],
        ["O2", "Comparer >= 3 modèles", "Protocole chronologique J+1 sans fuite", "7 modèles ML/DL comparés (retards >= 24 h)", "Atteint"],
        ["O3", "Quantifier l'apport réel", "Réduction RMSE + IC bootstrap 2 000", "+44,6 % (SOTA) ; IC 95 % [0,53 ; 0,77]", "Atteint"],
        ["O4", "Stabilité temporelle", "Validation glissante (juillet)", "Erreur canicule réduite de 55 % (ResidualModel)", "Atteint"],
        ["O5", "Coût & Lisibilité", "Temps fit < 5 s & permutation", "Fit < 2 s ; lag_24 dominant (87,6 %)", "Atteint"],
        ["O6", "Estimer les émissions CO₂", "3 scénarios Ember / AIE", "Écart ML +1,05 % vs mix carbone 18,8 %", "Atteint"],
    ], col_widths=[0.9, 2.3, 3.2, 4.2, 1.2], font_size=10.5)
    tb3 = s3.shapes.add_textbox(Inches(0.75), Inches(5.2), Inches(11.8), Inches(1.5))
    fill_bullets(tb3, [
        ("Parties prenantes :", "Gestionnaires de distribution (Amendis, RADEEMA, RADEEF), collectivités territoriales et équipe ENSA Fès."),
        ("Périmètre :", "Inclus : audit données, pipeline J+1, 4 villes, API REST, Dashboard Web & MLOps CT. Exclu : pilotage SCADA industriel temps réel."),
    ], font_size=12.5)

    # -------------------------------------------------------------------------
    # SLIDE 4 : MANAGEMENT DE PROJET — WBS, BUDGET & RISQUES (ORATEUR 1)
    # -------------------------------------------------------------------------
    s4 = prs.slides.add_slide(L_BLANK)
    add_slide_title(s4, "3. Planification (WBS, RACI), Budget & Maîtrise des Risques (Séances 4 & 5)")
    tb4 = s4.shapes.add_textbox(Inches(0.75), Inches(1.25), Inches(11.8), Inches(1.8))
    fill_bullets(tb4, [
        ("Découpage WBS :", "Lot 1 Données & Qualité → Lot 2 Variables J+1 → Lot 3 Modèles & SOTA → Lot 4 Critique & Bootstrap → Lot 5 Extension 4 villes → Lot 6 EcoGrid & MLOps."),
        ("Budget CAPEX / OPEX :", "CAPEX = 0 MAD (données CC BY 4.0)  |  OPEX équipe = 350 h × 100 MAD/h = 35 000 MAD  |  OPEX Cloud/API = 0 MAD."),
    ], font_size=12.5)
    add_table(s4, 0.75, 3.2, 11.8, 3.4, [
        ["ID", "Risque identifié", "Score", "Mesure de maîtrise implémentée", "Statut"],
        ["R1", "Fuite d'information future (< 24 h)", "6", "Retards stricts >= 24 h + découpage chronologique", "Écarté"],
        ["R2", "Plafonnement estival des arbres", "6", "ResidualModel (écart à la veille) + Ensemble SOTA", "Résolu"],
        ["R3", "Coupure capteur (Laâyoune 0.0 A)", "6", "Détection < 50 A et interpolation temporelle pré-lag", "Résolu"],
        ["R4", "Unités ambiguës sur le SCADA", "6", "Vérification directe dans l'article IEEE WINCOM 2018 (kW)", "Résolu"],
        ["R5", "Incertitude sur facteurs d'émission CO₂", "6", "Restitution en 3 scénarios sourcés (Ember / AIE)", "Maîtrisé"],
    ], col_widths=[0.9, 3.5, 0.9, 5.1, 1.4], font_size=10.5)

    # -------------------------------------------------------------------------
    # SLIDE 5 : SOURCES, AUDIT QUALITÉ & CHOIX ÉCARTÉS (ORATEUR 2)
    # -------------------------------------------------------------------------
    s5 = prs.slides.add_slide(L_BLANK)
    add_slide_title(s5, "4. Sources de Données, Audit Qualité & Choix Écartés (Séance 3)")
    add_table(s5, 0.75, 1.25, 11.8, 2.55, [
        ["Territoire", "Source primaire & Licence", "Période & Pas", "Volume", "Audit Qualité & Corrections"],
        ["Tétouan", "UCI n° 849 / Amendis SCADA (CC BY 4.0)", "2017 (10 min)", "8 545 h", "0 doublon, 0 NaN, unité kW vérifiée"],
        ["Marrakech", "Zenodo 16423697 / Data in Brief (CC BY 4.0)", "2023–24 (30 min)", "8 567 h", "Réindexation horaire propre (kW)"],
        ["Laâyoune", "Zenodo 16423697 / Data in Brief (CC BY 4.0)", "2022–23 (10 min)", "8 575 h", "13 h à 0.0 A corrigées par interpolation"],
        ["Fès–Meknès", "Open-Meteo ERA5 (Simulé, CC BY 4.0)", "2023 (1 h)", "8 569 h", "Météo réelle (-1,2°C à +46,3°C) + transfert"],
    ], col_widths=[1.8, 3.7, 2.0, 1.2, 3.1], font_size=10)
    tb5 = s5.shapes.add_textbox(Inches(0.75), Inches(4.05), Inches(11.8), Inches(2.8))
    fill_bullets(tb5, [
        ("Correction critique (Laâyoune) :", "13 h consécutives à 0.0 A (28–29 janv. 2023) contaminaient lag_24 et roll_24 (+0,21 % gain). Après interpolation (< 50 A), le gain passe à +9,2 % / +12,1 %."),
        ("Choix écartés :", "1) Découpage aléatoire K-Fold (détruit la causalité) ; 2) Retards < 24 h (fuite J+1) ; 3) Conversion CO₂ sur Laâyoune (mesurée en Ampères) ; 4) Arbres bruts sans résidu en été."),
    ], font_size=12.5)

    # -------------------------------------------------------------------------
    # SLIDE 6 : SECTION TRANSITION MODÉLISATION (ORATEUR 2)
    # -------------------------------------------------------------------------
    s6 = prs.slides.add_slide(L_SECTION)
    s6.placeholders[0].text = "Protocole Anti-Fuite, Modèles Classiques, Deep Learning & Ensemble SOTA"

    # -------------------------------------------------------------------------
    # SLIDE 7 : PROTOCOLE EXPÉRIMENTAL & VARIABLES J+1 (ORATEUR 2)
    # -------------------------------------------------------------------------
    s7 = prs.slides.add_slide(L_TWOCOL)
    s7.placeholders[0].text = "5. Protocole Expérimental J+1 & Familles de Modèles"
    fill_bullets(s7.placeholders[1], [
        ("Découpage chronologique strict :", "Train (Jan–Août) → Validation (Sept–Oct) → Essai final hors-échantillon (Nov–Déc)."),
        ("Calendrier marocain :", "Heure cyclique (sin/cos), jour semaine, week-end, jours fériés 2017–2024, Ramadan."),
        ("Thermie & Retards >= 24 h :", "HDD (< 15°C), CDD (> 18°C), temp_roll_24, lag_24/48/72/168, diff_24_48, diff_24_168."),
    ], font_size=13.5)
    fill_bullets(s7.placeholders[2], [
        ("Références :", "Naïve 24 h et SARX (AR 24/168 + Météo)."),
        ("Classiques :", "Régression Ridge(alpha=10) et Forêt aléatoire."),
        ("Boosting Résiduel :", "XGBoost et HistGradientBoosting prédisant Δ_t = Y_t − Y_{t-24}."),
        ("Deep & SOTA :", "MLP Résiduel, PyTorch GRU-Attention et Ensemble SOTA Hybride (poids optimisés sur validation)."),
    ], font_size=13.5)

    # -------------------------------------------------------------------------
    # SLIDE 8 : RÉSULTATS TÉTOUAN & TEST BOOTSTRAP (ORATEUR 2)
    # -------------------------------------------------------------------------
    s8 = prs.slides.add_slide(L_BLANK)
    add_slide_title(s8, "6. Résultats Tétouan (Essai Nov–Déc 2017) & Test Bootstrap")
    tm = res_tet["test_metrics"]
    tet_rows = [["Modèle", "MAE (kW)", "RMSE (kW)", "MAPE", "Gain RMSE"]]
    for m in [
        "Référence (Naïve 24 h)", "Forêt aléatoire", "Régression linéaire (Ridge)",
        "XGBoost", "Réseau de Neurones (MLP Résiduel)", "Deep GRU-Attention (PyTorch)",
        "HistGradientBoosting (Résiduel)", "XGBoost sur écart à la veille", "Ensemble SOTA (Hybride)"
    ]:
        v = tm[m]
        tet_rows.append([m, f"{v['MAE']:,.1f}", f"{v['RMSE']:,.1f}", f"{v['MAPE_%']:.2f}%", f"{v['gain_RMSE_%']:+.1f}%"])
    add_table(s8, 0.65, 1.25, 6.4, 5.1, tet_rows, col_widths=[3.1, 0.85, 0.9, 0.7, 0.85], font_size=9.5)
    s8.shapes.add_picture(str(FIG_DIR / "fig1_tetouan_benchmark.png"), Inches(7.2), Inches(1.3), width=Inches(5.5))
    tb8 = s8.shapes.add_textbox(Inches(7.2), Inches(4.35), Inches(5.5), Inches(2.2))
    fill_bullets(tb8, [
        ("Bootstrap (2 000 tirages) :", "Ratio RMSE vs Naïve = 0,64 IC 95 % [0,53 ; 0,77] → gain hautement significatif."),
        ("vs Ridge en hiver :", "IC 95 % [0,84 ; 1,10] → en régime hivernal stable, Ridge rivalise statistiquement."),
    ], font_size=11.5)

    # -------------------------------------------------------------------------
    # SLIDE 9 : STABILITÉ TEMPORELLE — RUPTURE DE JUILLET (ORATEUR 2)
    # -------------------------------------------------------------------------
    s9 = prs.slides.add_slide(L_TWOCOL)
    s9.placeholders[0].text = "7. Stabilité dans le Temps : Le Décrochage de Juillet"
    s9.shapes.add_picture(str(FIG_DIR / "fig5_july_stability.png"), Inches(0.75), Inches(1.55), width=Inches(6.2))
    fill_bullets(s9.placeholders[2], [
        ("Canicule inédite (juillet) :", "Les charges estivales dépassent toutes les valeurs vues entre janvier et juin."),
        ("Effondrement des arbres :", "XGBoost standard plafonne aux feuilles apprises → RMSE 16 713 kW (biais -13,5 MW)."),
        ("Solution ResidualModel :", "En apprenant l'écart à la veille Δ_t = Y_t − Y_{t-24}, l'erreur chute de 55 % (7 481 kW)."),
        ("Leçon :", "Sans modélisation résiduelle, un modèle performant en hiver peut devenir dangereux en été."),
    ], font_size=13)

    # -------------------------------------------------------------------------
    # SLIDE 10 : INTERPRÉTABILITÉ & PROFILS HORAIRES (ORATEUR 2)
    # -------------------------------------------------------------------------
    s10 = prs.slides.add_slide(L_BLANK)
    add_slide_title(s10, "8. Lisibilité du Modèle & Signatures Climatiques Marocaines")
    s10.shapes.add_picture(str(FIG_DIR / "fig6_feature_importance.png"), Inches(0.65), Inches(1.35), width=Inches(5.9))
    s10.shapes.add_picture(str(FIG_DIR / "fig3_hourly_profiles.png"), Inches(6.75), Inches(1.35), width=Inches(5.9))
    tb10 = s10.shapes.add_textbox(Inches(0.75), Inches(4.75), Inches(11.8), Inches(2.1))
    fill_bullets(tb10, [
        ("Variables dominantes :", "lag_24 (87,6 %) porte la forme horaire ; dow (5,5 %) et diff_24_168 / diff_24_48 (4,3 %) ajustent l'effet semaine et la tendance météo."),
        ("Contrastes territoriaux :", "Marrakech culmine à 15h00 (climatisation en climat semi-aride) ; Tétouan et Laâyoune culminent à 20h00–21h00."),
    ], font_size=12.5)

    # -------------------------------------------------------------------------
    # SLIDE 11 : DEEP LEARNING & BENCHMARK MULTI-TERRITOIRES (ORATEUR 3)
    # -------------------------------------------------------------------------
    s11 = prs.slides.add_slide(L_BLANK)
    add_slide_title(s11, "9. Apport du Deep Learning (PyTorch) & Benchmark Multi-Territoires")
    add_table(s11, 0.75, 1.3, 11.8, 2.7, [
        ["Territoire", "Nature", "Modèle retenu (validation)", "RMSE Essai", "MAE Essai", "Gain vs Naïve"],
        ["Tétouan", "Observé (kW)", res_tet["selected_on_validation"], "1 851,4 kW (SOTA 1 767,7)", "1 303,8 kW", "+41,9 % (SOTA +44,6 %)"],
        ["Marrakech", "Observé (kW)", res_mk["selected_on_validation"], "147,0 kW (Ridge 141,6)", "120,6 kW", "+17,3 % (Ridge +20,4 %)"],
        ["Laâyoune", "Observé (A)", res_la["selected_on_validation"], "27,6 A (Ridge 26,7)", "20,9 A", "+9,2 % (Ridge +12,1 %)"],
        ["Fès–Meknès", "Simulé ERA5", res_fes["selected_on_validation"], "1 721,0 kW", "1 337,0 kW", "+73,9 %"],
    ], col_widths=[1.7, 1.5, 3.0, 2.3, 1.3, 2.0], font_size=10)
    tb11 = s11.shapes.add_textbox(Inches(0.75), Inches(4.25), Inches(11.8), Inches(2.6))
    fill_bullets(tb11, [
        ("Où le Deep Learning aide :", "À Tétouan, GRU-Attention (+38,4 %) apporte une diversité utile qui propulse l'Ensemble SOTA à +44,6 % ; à Fès, MLP Résiduel (+73,9 %) capte la forte amplitude thermique."),
        ("Où le simple gagne :", "Sur Marrakech et Laâyoune (~5 300 h bruitées), GRU-Attention surapprend (-13,0 % à Laâyoune) et reçoit un poids de 0.0 dans l'Ensemble SOTA."),
    ], font_size=12.5)

    # -------------------------------------------------------------------------
    # SLIDE 12 : ÉMISSIONS DE CO2 & PRINCIPALES INCERTITUDES (ORATEUR 3)
    # -------------------------------------------------------------------------
    s12 = prs.slides.add_slide(L_BLANK)
    add_slide_title(s12, "10. Émissions de CO₂ & Incertitude du Mix Électrique (Tétouan 60 j)")
    s12.shapes.add_picture(str(FIG_DIR / "fig4_co2_scenarios.png"), Inches(1.4), Inches(1.25), width=Inches(10.5))
    tb12 = s12.shapes.add_textbox(Inches(0.75), Inches(5.1), Inches(11.8), Inches(1.9))
    fill_bullets(tb12, [
        ("Erreur prédictive ML (+1,05 %) :", "92,8 GWh observés vs 93,8 GWh prévus → écart de 579 à 700 tCO₂ selon le scénario."),
        ("Incertitude du mix carbone (18,8 %) :", "55 295 tCO₂ (Bas Ember 0,596) à 66 799 tCO₂ (Haut AIE 0,720) → soit 11 625 tCO₂ d'écart (18× plus grand que l'erreur du modèle)."),
    ], font_size=12.5)

    # -------------------------------------------------------------------------
    # SLIDE 13 : APPLICATION ECOGRID MAROC & MLOPS CONTINU (ORATEUR 3)
    # -------------------------------------------------------------------------
    s13 = prs.slides.add_slide(L_TWOCOL)
    s13.placeholders[0].text = "11. Application EcoGrid Maroc & Cycle MLOps Continu"
    fill_bullets(s13.placeholders[1], [
        ("WebApp & API REST (api.py) :", "Interface claire à 4 vues : Pilotage J+1, Benchmark & Variables, Stabilité Saisonnière et Synthèse Soutenance."),
        ("Mode Temps Réel (/api/forecast-live) :", "Météo Open-Meteo en direct pour aujourd'hui + profil saisonnier sur les 4 villes."),
        ("Simulateurs décisionnels :", "Anomalie thermique ΔT (-5°C à +5°C), intensité carbone et écrêtement solaire diurne (15 %)."),
    ], font_size=13)
    fill_bullets(s13.placeholders[2], [
        ("Pourquoi un pipeline MLOps ?", "Les régies marocaines ne publient pas de flux SCADA 2026 en direct ; les derniers jeux ouverts datent de 2017–2024."),
        ("Ingestion (/api/mlops/ingest) :", "Reçoit les nouvelles mesures horaires, filtre les coupures (< 50 A) et recalcule les retards >= 24 h."),
        ("Dérive & Promotion (/api/mlops/retrain) :", "Détection de dérive 14 jours + réentraînement Champion/Challenger avec promotion conditionnelle."),
    ], font_size=13)

    # -------------------------------------------------------------------------
    # SLIDE 14 : BILAN FINAL & RÉPONSE DE SOUTENANCE (ORATEUR 3)
    # -------------------------------------------------------------------------
    s14 = prs.slides.add_slide(L_BODY)
    s14.placeholders[0].text = "12. Bilan Initial vs Final & Réponse à la Question de Soutenance"
    fill_bullets(s14.placeholders[1], [
        ("Comparaison à la situation initiale :", "De 3 188 kW (persistance naïve) sans visibilité CO₂ à 1 767,7 kW (+44,6 %), erreur estivale divisée par 2, et plateforme opérationnelle."),
        ("1. OUI face à la référence naïve :", "Gain robuste de +9,2 % à +44,6 % sur données réelles (confirmé par bootstrap [0,53 ; 0,77])."),
        ("2. NON pour les modèles lourds en régime régulier :", "À Marrakech et Laâyoune, Ridge (+20,4 % / +12,1 %) bat ou égale les modèles complexes en < 0,03 s."),
        ("3. OUI pour l'approche résiduelle & SOTA en rupture :", "Indispensable en canicule pour éviter le plafonnement des arbres, tout en rappelant que la décarbonation du mix (18,8 %) prime sur le raffinement algorithmique."),
    ], font_size=13.5)

    prs.save(str(OUT_PPTX))
    print(f"Présentation générée depuis template : {OUT_PPTX} ({OUT_PPTX.stat().st_size / 1024:.1f} Ko, {len(prs.slides)} diapositives)")


if __name__ == "__main__":
    build_presentation()
