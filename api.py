"""Application Web et API Multi-Villes de prévision de charge et d'émissions de CO₂.

Supporte l'inférence et la visualisation pour 3 territoires marocains réels :
1. Tétouan (SCADA Amendis, 2017 - Unité : kW)
2. Marrakech (Compteurs communicants 22 kV, 2023 - Unité : kW)
3. Laâyoune (Compteurs 22 kV sur 5 départs, 2022-2023 - Unité : Ampères)
Et la transposition climatique vers Fès-Meknès (ERA5).

Lancement :
    uvicorn api:app --reload
Accès :
    http://127.0.0.1:8000
"""
from pathlib import Path
import json
import joblib
import numpy as np
import pandas as pd
from fastapi import FastAPI, HTTPException, Query, Body
from fastapi.responses import HTMLResponse

import forecast_utils
from forecast_utils import (
    ResidualModel,  # noqa: F401
    SOTAEnsembleModel,  # noqa: F401
    PyTorchTemporalAttentionRegressor,  # noqa: F401
    ZONE_SHARES,
    FACTORS_DEFAULT,
    compute_prediction_intervals,
    decompose_zones,
    simulate_weather_anomaly,
    calculate_emissions_summary
)
import multi_city_utils
import mlops_pipeline

ROOT = Path(__file__).parent
ART = ROOT / "artifacts"

# ------------------------------------------------------------------------------
# Chargement des modèles et données multi-villes
# ------------------------------------------------------------------------------
CITY_CONFIG = {
    "tetouan": {
        "name": "Tétouan",
        "region": "Tanger-Tétouan-Al Hoceïma",
        "source_type": "Données réelles mesurées (SCADA Amendis)",
        "is_simulated": False,
        "unit": "kW",
        "energy_unit": "MWh",
        "target_col": "load_kw",
        "default_date": "2017-11-15",
        "model_file": ART / "model.joblib",
        "data_file": ART / "features_hourly.csv",
        "results_file": ART / "results.json"
    },
    "marrakech": {
        "name": "Marrakech",
        "region": "Marrakech-Safi",
        "source_type": "Données réelles mesurées (Compteurs 22 kV)",
        "is_simulated": False,
        "unit": "kW",
        "energy_unit": "MWh",
        "target_col": "load_kw",
        "default_date": "2023-11-15",
        "model_file": ART / "model_marrakech.joblib",
        "data_file": ART / "features_marrakech_hourly.csv",
        "results_file": ART / "results_marrakech.json"
    },
    "laayoune": {
        "name": "Laâyoune",
        "region": "Laâyoune-Sakia El Hamra",
        "source_type": "Données réelles mesurées (Départs 22 kV)",
        "is_simulated": False,
        "unit": "A",
        "energy_unit": "kAh",
        "target_col": "current_A",
        "default_date": "2023-07-15",
        "model_file": ART / "model_laayoune.joblib",
        "data_file": ART / "features_laayoune_hourly.csv",
        "results_file": ART / "results_laayoune.json"
    },
    "fes": {
        "name": "Fès-Meknès",
        "region": "Fès-Meknès (Transposition ENSA Fès)",
        "source_type": "Transposition simulée (météo réelle ERA5)",
        "is_simulated": True,
        "unit": "kW",
        "energy_unit": "MWh",
        "target_col": "load_kw",
        "default_date": "2023-11-15",
        "model_file": ART / "model_fes.joblib",
        "data_file": ART / "features_fes_hourly.csv",
        "results_file": ART / "results_fes.json"
    }
}

MODELS = {}
DATASETS = {}
RESULTS = {}

for c_key, cfg in CITY_CONFIG.items():
    if cfg["model_file"].exists() and cfg["data_file"].exists():
        bundle = joblib.load(cfg["model_file"])
        MODELS[c_key] = bundle
        DATASETS[c_key] = pd.read_csv(cfg["data_file"], index_col=0, parse_dates=True)
        if cfg["results_file"].exists():
            RESULTS[c_key] = json.loads(cfg["results_file"].read_text(encoding="utf-8"))

app = FastAPI(
    title="Plateforme Multi-Villes de Prévision Énergétique — Maroc",
    description="Prévision de la charge horaire par apprentissage automatique pour Tétouan, Marrakech et Laâyoune.",
    version="2.0.0"
)


# ==============================================================================
# Endpoints API REST
# ==============================================================================

@app.get("/health")
def health():
    """État du service et disponibilité des modèles par ville."""
    available_cities = {}
    for c_key, cfg in CITY_CONFIG.items():
        if c_key in DATASETS:
            df = DATASETS[c_key]
            model_name = MODELS[c_key]["name"]
            res_city = RESULTS.get(c_key, {}).get("test_metrics", {}).get(model_name, {})
            available_cities[c_key] = {
                "nom": cfg["name"],
                "modele": model_name,
                "unite": cfg["unit"],
                "source_type": cfg["source_type"],
                "is_simulated": cfg["is_simulated"],
                "rmse_test": round(float(res_city.get("RMSE", 0.0)), 2),
                "gain_rmse_pct": round(float(res_city.get("gain_RMSE_%", 0.0)), 2),
                "plage_dates": [str(df.index.min().date()), str(df.index.max().date())]
            }
    return {
        "status": "ok",
        "territoires_actifs": available_cities,
        "transposition": "Fès-Meknès (méthodologie transposable, ERA5)"
    }


@app.get("/forecast")
def forecast(
    city: str = Query("tetouan", description="Ville cible : tetouan, marrakech, laayoune"),
    date: str = Query(..., description="Date au format AAAA-MM-JJ"),
    delta_temp: float = Query(0.0, description="Anomalie thermique simulée en °C (-5 à +5)"),
    emission_factor: float = Query(None, description="Facteur d'émission personnalisé en kgCO2/kWh")
):
    """Prévision horaire (24h) multi-villes avec incertitude, impact météo 'what-if' et émissions."""
    city_key = city.lower()
    if city_key not in DATASETS:
        raise HTTPException(400, f"Ville non reconnue : {city}. Villes disponibles : {list(DATASETS.keys())}")
    
    cfg = CITY_CONFIG[city_key]
    model_bundle = MODELS[city_key]
    model = model_bundle["model"]
    features = model_bundle["features"]
    data = DATASETS[city_key]
    target_col = cfg["target_col"]
    
    try:
        day = pd.Timestamp(date).normalize()
    except Exception:
        raise HTTPException(422, "Format de date invalide. Format attendu : AAAA-MM-JJ")
    
    rows = data.loc[day : day + pd.Timedelta(hours=23)]
    if len(rows) == 0:
        raise HTTPException(
            404,
            f"Date {date} absente pour {cfg['name']}. Plage disponible : {data.index.min().date()} à {data.index.max().date()}."
        )
    
    # 1. Prévision
    base_pred = model.predict(rows[features])
    
    # 2. Simulation météo "what-if" adaptée à l'échelle du territoire
    simulated_pred = simulate_weather_anomaly(rows, base_pred, delta_temp, city=city_key) if city_key != "laayoune" else base_pred
    
    # 3. Intervalles d'incertitude (90%) basés sur le RMSE réel du modèle retenu
    model_name = model_bundle["name"]
    city_test_metrics = RESULTS.get(city_key, {}).get("test_metrics", {}).get(model_name, {})
    rmse_fallback = {"tetouan": 2037.4, "marrakech": 141.8, "laayoune": 26.7, "fes": 1944.0}
    rmse_val = float(city_test_metrics.get("RMSE", rmse_fallback.get(city_key, 2000.0)))
    gain_rmse_pct = float(city_test_metrics.get("gain_RMSE_%", 0.0))
    lower_90, upper_90 = compute_prediction_intervals(simulated_pred, rmse=rmse_val, confidence=0.90)
    
    # 4. Total journalier
    total_day = float(simulated_pred.sum())
    base_total = float(base_pred.sum())
    
    # Observé
    has_obs = target_col in rows.columns and not rows[target_col].isna().all()
    obs_vals = [round(float(v), 1) for v in rows[target_col]] if has_obs else []
    obs_total = float(rows[target_col].sum()) if has_obs else None
    
    # Émissions (si en kW)
    emissions = None
    if cfg["unit"] == "kW":
        emissions = calculate_emissions_summary(total_day, emission_factor)
        
    temperatures = [round(float(t), 1) for t in rows["temp"]] if "temp" in rows.columns else []
    
    return {
        "ville": cfg["name"],
        "region": cfg["region"],
        "source_type": cfg["source_type"],
        "is_simulated": cfg["is_simulated"],
        "date": str(day.date()),
        "unite": cfg["unit"],
        "energy_unit": cfg["energy_unit"],
        "modele": model_name,
        "rmse_test": round(rmse_val, 2),
        "gain_rmse_pct": round(gain_rmse_pct, 2),
        "heures": len(rows),
        "delta_temp_simulee_degC": delta_temp,
        "prevision": [round(float(p), 1) for p in simulated_pred],
        "prevision_base": [round(float(p), 1) for p in base_pred],
        "prevision_lower_90": [round(float(p), 1) for p in lower_90],
        "prevision_upper_90": [round(float(p), 1) for p in upper_90],
        "observe": obs_vals,
        "temperature_degC": temperatures,
        "total_prevu": round(total_day, 1),
        "total_observe": round(obs_total, 1) if obs_total is not None else None,
        "emissions_estimees_tCO2": emissions,
        "zones": decompose_zones(simulated_pred) if city_key == "tetouan" else None
    }


CITY_COORDS = {
    "tetouan": (35.5785, -5.3684),
    "marrakech": (31.6295, -7.9811),
    "laayoune": (27.1536, -13.2033),
    "fes": (34.0333, -5.0000),
}


@app.get("/api/forecast-live")
def forecast_live(
    city: str = Query("tetouan"),
    delta_temp: float = Query(0.0),
    emission_factor: float = Query(None),
):
    """Prévision opérationnelle pour AUJOURD'HUI utilisant la météo temps réel Open-Meteo et le modèle SOTA."""
    import httpx
    from datetime import datetime

    city_key = city.lower()
    if city_key not in DATASETS:
        raise HTTPException(400, f"Ville non reconnue : {city}")

    cfg = CITY_CONFIG[city_key]
    bundle = MODELS[city_key]
    model = bundle["model"]
    features = bundle["features"]
    data = DATASETS[city_key]
    lat, lon = CITY_COORDS[city_key]

    today = pd.Timestamp(datetime.now().strftime("%Y-%m-%d"))
    weather_source = "Open-Meteo Live Forecast"
    try:
        url = (
            f"https://api.open-meteo.com/v1/forecast?latitude={lat}&longitude={lon}"
            "&hourly=temperature_2m,relative_humidity_2m,wind_speed_10m&forecast_days=1&timezone=Africa/Casablanca"
        )
        r = httpx.get(url, timeout=8)
        r.raise_for_status()
        h = r.json()["hourly"]
        temps = np.array(h["temperature_2m"][:24], dtype=float)
        hums = np.array(h["relative_humidity_2m"][:24], dtype=float)
        winds = np.array(h["wind_speed_10m"][:24], dtype=float)
    except Exception:
        weather_source = "Profil climatique saisonnier (mode hors-ligne)"
        same_month = data[data.index.month == today.month]
        prof = same_month.groupby(same_month.index.hour).mean(numeric_only=True)
        temps = prof["temp"].values[:24] if "temp" in prof else np.full(24, 18.0)
        hums = prof["humidity"].values[:24] if "humidity" in prof else np.full(24, 65.0)
        winds = prof["wind"].values[:24] if "wind" in prof else np.full(24, 3.0)

    # Construire le profil de référence saisonnier (même mois et même type de jour semaine/week-end)
    is_wknd = int(today.dayofweek in (5, 6))
    cand = data[(data.index.month == today.month) & (data["is_weekend"] == is_wknd)]
    if len(cand) < 24:
        cand = data[data.index.month == today.month]
    base_24 = cand.groupby(cand.index.hour).mean(numeric_only=True).reindex(range(24)).ffill().bfill()

    rows = base_24.copy()
    rows["hour"] = np.arange(24)
    rows["dow"] = today.dayofweek
    rows["is_weekend"] = is_wknd
    rows["is_holiday"] = 0
    rows["is_ramadan"] = 0
    rows["temp"] = temps + delta_temp
    rows["humidity"] = hums
    rows["wind"] = winds
    rows["hdd"] = np.maximum(0.0, 15.0 - rows["temp"])
    rows["cdd"] = np.maximum(0.0, rows["temp"] - 18.0)
    if "sin_hour" in rows.columns:
        rows["sin_hour"] = np.sin(2 * np.pi * rows["hour"] / 24.0)
        rows["cos_hour"] = np.cos(2 * np.pi * rows["hour"] / 24.0)
    if "temp_lag_24" in rows.columns:
        rows["temp_diff_24"] = rows["temp"] - rows["temp_lag_24"]
        rows["temp_roll_24"] = rows["temp"].mean()

    base_pred = model.predict(rows[features])
    model_name = bundle["name"]
    city_test_metrics = RESULTS.get(city_key, {}).get("test_metrics", {}).get(model_name, {})
    rmse_val = float(city_test_metrics.get("RMSE", 1800.0))
    gain_rmse_pct = float(city_test_metrics.get("gain_RMSE_%", 0.0))
    lower_90, upper_90 = compute_prediction_intervals(base_pred, rmse=rmse_val, confidence=0.90)
    total_day = float(base_pred.sum())

    return {
        "ville": cfg["name"],
        "region": cfg["region"],
        "date": str(today.date()),
        "weather_source": weather_source,
        "source_type": cfg["source_type"],
        "is_simulated": cfg["is_simulated"],
        "unite": cfg["unit"],
        "energy_unit": cfg["energy_unit"],
        "modele": model_name,
        "rmse_test": round(rmse_val, 2),
        "gain_rmse_pct": round(gain_rmse_pct, 2),
        "delta_temp_simulee_degC": delta_temp,
        "prevision": [round(float(p), 1) for p in base_pred],
        "prevision_lower_90": [round(float(p), 1) for p in lower_90],
        "prevision_upper_90": [round(float(p), 1) for p in upper_90],
        "temperature_degC": [round(float(t), 1) for t in rows["temp"]],
        "total_prevu": round(total_day, 1),
        "emissions_estimees_tCO2": calculate_emissions_summary(total_day, emission_factor) if cfg["unit"] == "kW" else None,
        "zones": decompose_zones(base_pred) if city_key == "tetouan" else None,
    }


@app.get("/api/overview")
def overview(city: str = "tetouan"):
    """Métriques comparatives des modèles pour la ville sélectionnée."""
    city_key = city.lower()
    return RESULTS.get(city_key, RESULTS.get("tetouan", {}))


@app.get("/api/monthly-stats")
def monthly_stats(city: str = "tetouan"):
    """Statistiques mensuelles et profil horaire semaine/week-end pour la ville."""
    city_key = city.lower()
    if city_key not in DATASETS:
        raise HTTPException(400, f"Ville non reconnue : {city}")
    cfg = CITY_CONFIG[city_key]
    df = DATASETS[city_key].copy()
    col = cfg["target_col"]

    df["month"] = df.index.to_period("M").astype(str)
    m_grp = df.groupby("month").agg(
        mean_val=(col, "mean"),
        max_val=(col, "max"),
        min_val=(col, "min"),
        mean_temp=("temp", "mean") if "temp" in df.columns else (col, "count")
    ).reset_index()

    weekday_prof = df[df["is_weekend"] == 0].groupby("hour")[col].mean()
    weekend_prof = df[df["is_weekend"] == 1].groupby("hour")[col].mean()

    return {
        "ville": cfg["name"],
        "unite": cfg["unit"],
        "months": m_grp["month"].tolist(),
        "monthly_mean": [round(float(v), 1) for v in m_grp["mean_val"]],
        "monthly_max": [round(float(v), 1) for v in m_grp["max_val"]],
        "monthly_min": [round(float(v), 1) for v in m_grp["min_val"]],
        "monthly_temp": [round(float(v), 1) for v in m_grp["mean_temp"]] if "temp" in df.columns else [],
        "hourly_weekday": [round(float(weekday_prof.get(h, 0.0)), 1) for h in range(24)],
        "hourly_weekend": [round(float(weekend_prof.get(h, 0.0)), 1) for h in range(24)],
    }


@app.get("/api/feature-importance")
def feature_importance(city: str = "tetouan"):
    """Importance des variables explicatives du modèle retenu pour la ville."""
    city_key = city.lower()
    if city_key not in MODELS:
        raise HTTPException(400, f"Modèle non trouvé pour : {city}")
    bundle = MODELS[city_key]
    model = bundle["model"]
    features = bundle["features"]
    base_model = getattr(model, "model", model)

    importances = {}
    if hasattr(base_model, "feature_importances_"):
        for f, imp in zip(features, base_model.feature_importances_):
            importances[f] = float(imp)
    elif hasattr(base_model, "named_steps"):
        # Pipeline (ColumnTransformer + Linear/Ridge)
        reg = list(base_model.named_steps.values())[-1]
        pre = base_model.named_steps.get("pre")
        if hasattr(reg, "coef_") and pre is not None:
            names = pre.get_feature_names_out()
            coefs = np.abs(reg.coef_)
            # Group one-hot hour/dow back into feature names
            for n, c in zip(names, coefs):
                clean = n.split("__")[-1]
                base_feat = "hour" if clean.startswith("hour_") else ("dow" if clean.startswith("dow_") else clean)
                importances[base_feat] = importances.get(base_feat, 0.0) + float(c)

    if not importances:
        from sklearn.inspection import permutation_importance
        df_sample = DATASETS[city_key].tail(300)
        target_col = CITY_CONFIG[city_key]["target_col"]
        perm = permutation_importance(model, df_sample[features], df_sample[target_col], scoring="neg_root_mean_squared_error", n_repeats=3, random_state=42)
        importances = {f: max(0.0, float(imp)) for f, imp in zip(features, perm.importances_mean)}

    total = sum(importances.values()) or 1.0
    sorted_items = sorted(importances.items(), key=lambda x: x[1], reverse=True)[:12]
    return {
        "ville": CITY_CONFIG[city_key]["name"],
        "modele": bundle["name"],
        "features": [k for k, _ in sorted_items],
        "importance_pct": [round(v / total * 100.0, 2) for _, v in sorted_items],
    }


@app.get("/api/morocco-cities")
def morocco_cities():
    """Synthèse comparative multi-territoires au Maroc."""
    return multi_city_utils.get_moroccan_cities_overview()


@app.get("/api/presets")
def presets(city: str = "tetouan"):
    """Scénarios types selon la ville."""
    if city == "marrakech":
        return [
            {"label": "Automne (Essai)", "date": "2023-11-15", "desc": "Semaine typique de test 2023"},
            {"label": "Pointe Canicule (Août)", "date": "2023-08-11", "desc": "Pointe diurne extrême à 15h00 (>44°C)"},
            {"label": "Hiver froid", "date": "2023-01-25", "desc": "Basses températures nocturnes"},
            {"label": "Ramadan 2023", "date": "2023-04-05", "desc": "Activité nocturne décalée"}
        ]
    elif city == "laayoune":
        return [
            {"label": "Été Saharien (Essai)", "date": "2023-07-15", "desc": "Période d'évaluation d'été"},
            {"label": "Pointe Soirée (21h)", "date": "2023-06-20", "desc": "Pic d'éclairage et ventilation"},
            {"label": "Hiver Océanique", "date": "2023-01-10", "desc": "Profil thermique modéré"}
        ]
    elif city == "fes":
        return [
            {"label": "15 Nov (Essai Hiver)", "date": "2023-11-15", "desc": "Semaine typique d'évaluation 2023"},
            {"label": "12 Août (Canicule 46°C)", "date": "2023-08-12", "desc": "Pointe de climatisation extrême à Fès"},
            {"label": "25 Jan (Gel nocturne -1°C)", "date": "2023-01-25", "desc": "Forte demande de chauffage"},
            {"label": "05 Avr (Ramadan 2023)", "date": "2023-04-05", "desc": "Activité nocturne et rupture du jeûne"}
        ]
    else:
        return [
            {"label": "15 Nov (Essai typique)", "date": "2017-11-15", "desc": "Période d'évaluation hivernale"},
            {"label": "04 Août (Canicule)", "date": "2017-08-04", "desc": "Pic de climatisation estivale"},
            {"label": "18 Jan (Hiver froid)", "date": "2017-01-18", "desc": "Températures < 4°C et chauffage"},
            {"label": "05 Juin (Ramadan)", "date": "2017-06-05", "desc": "Rupture du jeûne (iftar)"},
            {"label": "18 Nov (Fête Nationale)", "date": "2017-11-18", "desc": "Jour férié national"}
        ]


# ==============================================================================
# Endpoints MLOps (Détection de dérive, Ingestion & Réentraînement Continu)
# ==============================================================================

@app.get("/api/mlops/status")
def mlops_status():
    """État de dérive des données et historique des cycles Champion/Challenger."""
    drift_summary = {}
    for c_key, cfg in CITY_CONFIG.items():
        if c_key in DATASETS:
            drift_summary[c_key] = mlops_pipeline.compute_drift_report(DATASETS[c_key], cfg["target_col"])
    reg = mlops_pipeline.load_registry()
    return {
        "drift": drift_summary,
        "champions": reg.get("champions", {}),
        "recent_runs": reg.get("runs", [])[-10:],
    }


@app.post("/api/mlops/ingest")
def mlops_ingest(
    city: str = Query(..., description="tetouan, marrakech, laayoune, fes"),
    records: list[dict] = Body(..., description="Liste de mesures horaires {timestamp, load_kw/current_A, temp, humidity, wind}"),
):
    """Ingère de nouvelles mesures SCADA/compteurs et met à jour le dataset horaire en mémoire."""
    city_key = city.lower()
    if city_key not in CITY_CONFIG:
        raise HTTPException(400, f"Ville non reconnue : {city}")
    res = mlops_pipeline.ingest_observations(city_key, records)
    DATASETS[city_key] = pd.read_csv(CITY_CONFIG[city_key]["data_file"], index_col=0, parse_dates=True)
    return res


@app.post("/api/mlops/retrain")
def mlops_retrain(city: str = Query("tetouan")):
    """Déclenche un cycle Champion/Challenger et recharge le modèle s'il est promu."""
    city_key = city.lower()
    if city_key not in CITY_CONFIG:
        raise HTTPException(400, f"Ville non reconnue : {city}")
    run_res = mlops_pipeline.run_continuous_training(city_key)
    if run_res["promoted"]:
        MODELS[city_key] = joblib.load(CITY_CONFIG[city_key]["model_file"])
    return run_res


# ==============================================================================
# Interface Web Interactive (Dashboard HTML)
# ==============================================================================

@app.get("/", response_class=HTMLResponse)
@app.get("/dashboard", response_class=HTMLResponse)
def dashboard():
    """Application web interactive de pilotage énergétique multi-villes."""
    tpl = ROOT / "templates" / "dashboard.html"
    if not tpl.exists():
        raise HTTPException(500, "Template dashboard.html introuvable.")
    return HTMLResponse(content=tpl.read_text(encoding="utf-8"), status_code=200)
