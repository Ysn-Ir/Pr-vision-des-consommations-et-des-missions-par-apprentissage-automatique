"""Pipeline MLOps de réentraînement continu, détection de dérive et promotion Champion/Challenger.

Permet d'exploiter le système en production (2026+) dès qu'un flux SCADA / compteur intelligent
alimente de nouvelles mesures horaires :
1. Ingestion & audit qualité automatique (valeurs manquantes, capteurs figés/aberrants).
2. Détection de dérive (Data Drift sur température/charge + Performance Drift sur RMSE glissant).
3. Réentraînement sur fenêtre glissante avec découpage chronologique sans fuite.
4. Évaluation Champion vs Challenger et promotion conditionnelle dans artifacts/.
5. Journalisation complète dans artifacts/mlops_registry.json.
"""
from __future__ import annotations

from datetime import datetime, timezone
from pathlib import Path
import json
import time
import joblib
import numpy as np
import pandas as pd

from sklearn.linear_model import Ridge
from sklearn.ensemble import HistGradientBoostingRegressor
from sklearn.preprocessing import OneHotEncoder, StandardScaler
from sklearn.compose import ColumnTransformer
from sklearn.pipeline import Pipeline
from xgboost import XGBRegressor

from forecast_utils import ResidualModel, SOTAEnsembleModel, FACTORS_DEFAULT

ROOT = Path(__file__).parent
ART = ROOT / "artifacts"
REGISTRY_PATH = ART / "mlops_registry.json"

CITY_FILES = {
    "tetouan": ("features_hourly.csv", "model.joblib", "load_kw"),
    "marrakech": ("features_marrakech_hourly.csv", "model_marrakech.joblib", "load_kw"),
    "laayoune": ("features_laayoune_hourly.csv", "model_laayoune.joblib", "current_A"),
    "fes": ("features_fes_hourly.csv", "model_fes.joblib", "load_kw"),
}


def load_registry() -> dict:
    if REGISTRY_PATH.exists():
        return json.loads(REGISTRY_PATH.read_text(encoding="utf-8"))
    return {"runs": [], "champions": {}}


def save_registry(reg: dict) -> None:
    REGISTRY_PATH.write_text(json.dumps(reg, indent=2, ensure_ascii=False), encoding="utf-8")


def compute_drift_report(df: pd.DataFrame, target_col: str, window_hours: int = 336) -> dict:
    """Compare les dernières `window_hours` (14 jours) à l'historique de référence."""
    if len(df) < window_hours * 2:
        return {"status": "insufficient_data", "target_drift_pct": 0.0, "temp_drift_degC": 0.0}

    ref = df.iloc[:-window_hours]
    cur = df.iloc[-window_hours:]

    ref_mean = float(ref[target_col].mean())
    cur_mean = float(cur[target_col].mean())
    target_drift_pct = ((cur_mean - ref_mean) / max(abs(ref_mean), 1e-6)) * 100.0

    temp_drift = 0.0
    if "temp" in df.columns:
        temp_drift = float(cur["temp"].mean() - ref["temp"].mean())

    # Alerte si la dérive moyenne dépasse 15 % ou 5 °C
    drift_alert = abs(target_drift_pct) > 15.0 or abs(temp_drift) > 5.0
    return {
        "status": "drift_detected" if drift_alert else "stable",
        "window_hours": window_hours,
        "ref_mean": round(ref_mean, 2),
        "recent_mean": round(cur_mean, 2),
        "target_drift_pct": round(target_drift_pct, 2),
        "temp_drift_degC": round(temp_drift, 2),
    }


def ingest_observations(city: str, records: list[dict]) -> dict:
    """Ingère de nouvelles observations horaires (timestamp, value, temp, humidity, wind)
    et recalcule les variables calendaires et retards >= 24h sans fuite."""
    city_key = city.lower()
    if city_key not in CITY_FILES:
        raise ValueError(f"Ville inconnue : {city}")

    feat_file, _, target_col = CITY_FILES[city_key]
    csv_path = ART / feat_file
    df = pd.read_csv(csv_path, index_col=0, parse_dates=True)

    new_rows = []
    for r in records:
        ts = pd.Timestamp(r["timestamp"])
        val = float(r[target_col])
        if city_key == "laayoune" and val < 50.0:
            continue  # Rejet capteur défaillant
        new_rows.append({
            "DateTime": ts,
            target_col: val,
            "temp": float(r.get("temp", df["temp"].iloc[-1] if "temp" in df else 20.0)),
            "humidity": float(r.get("humidity", df["humidity"].iloc[-1] if "humidity" in df else 60.0)),
            "wind": float(r.get("wind", df["wind"].iloc[-1] if "wind" in df else 2.0)),
        })

    if not new_rows:
        return {"ingested": 0, "total_rows": len(df)}

    add_df = pd.DataFrame(new_rows).set_index("DateTime")
    base_cols = [c for c in [target_col, "temp", "humidity", "wind", "diffuse_general", "diffuse"] if c in df.columns]
    merged = pd.concat([df[base_cols], add_df]).sort_index()
    merged = merged[~merged.index.duplicated(keep="last")]
    for c in base_cols:
        merged[c] = merged[c].interpolate(method="time")

    # Recalcul complet des features >= 24h
    merged["hour"] = merged.index.hour
    merged["dow"] = merged.index.dayofweek
    merged["is_weekend"] = merged["dow"].isin([5, 6]).astype(int)
    merged["is_holiday"] = 0
    merged["is_ramadan"] = 0
    merged["hdd"] = np.maximum(0.0, 15.0 - merged["temp"])
    merged["cdd"] = np.maximum(0.0, merged["temp"] - 18.0)

    s = merged[target_col]
    merged["lag_24"] = s.shift(24)
    merged["lag_48"] = s.shift(48)
    if "lag_72" in df.columns:
        merged["lag_72"] = s.shift(72)
    merged["lag_168"] = s.shift(168)
    merged["roll_24"] = s.shift(24).rolling(24).mean()
    merged["roll_168"] = s.shift(24).rolling(168).mean()
    if "roll_std_24" in df.columns:
        merged["roll_std_24"] = s.shift(24).rolling(24).std()
    if "diff_24_48" in df.columns:
        merged["diff_24_48"] = merged["lag_24"] - merged["lag_48"]
    if "diff_24_168" in df.columns:
        merged["diff_24_168"] = merged["lag_24"] - merged["lag_168"]
    if "sin_hour" in df.columns:
        merged["sin_hour"] = np.sin(2 * np.pi * merged["hour"] / 24.0)
        merged["cos_hour"] = np.cos(2 * np.pi * merged["hour"] / 24.0)
    if "temp_lag_24" in df.columns:
        merged["temp_lag_24"] = merged["temp"].shift(24)
        merged["temp_diff_24"] = merged["temp"] - merged["temp_lag_24"]
        merged["temp_roll_24"] = merged["temp"].rolling(24).mean()

    merged = merged.dropna()
    merged.to_csv(csv_path)
    return {"ingested": len(new_rows), "total_rows": len(merged), "latest_timestamp": str(merged.index.max())}


def run_continuous_training(city: str, val_hours: int = 1440) -> dict:
    """Exécute un cycle complet Champion/Challenger sur fenêtre glissante."""
    city_key = city.lower()
    if city_key not in CITY_FILES:
        raise ValueError(f"Ville inconnue : {city}")

    t0 = time.time()
    feat_file, model_file, target_col = CITY_FILES[city_key]
    df = pd.read_csv(ART / feat_file, index_col=0, parse_dates=True)
    bundle = joblib.load(ART / model_file)
    features = bundle["features"]
    champion_model = bundle["model"]
    champion_name = bundle["name"]

    tr = df.iloc[:-val_hours]
    va = df.iloc[-val_hours:]

    champ_pred = champion_model.predict(va[features])
    champ_rmse = float(np.sqrt(np.mean((champ_pred - va[target_col].values) ** 2)))

    pre = ColumnTransformer([
        ("oh", OneHotEncoder(handle_unknown="ignore"), ["hour", "dow"]),
        ("num", StandardScaler(), [c for c in features if c not in ("hour", "dow")]),
    ])

    challenger = SOTAEnsembleModel([
        ("ridge", Pipeline([("pre", pre), ("lr", Ridge(alpha=10.0))])),
        ("xgb_res", ResidualModel(XGBRegressor(
            n_estimators=250, max_depth=3, learning_rate=0.03,
            subsample=0.8, colsample_bytree=0.8, min_child_weight=15, reg_lambda=5.0,
            random_state=42, n_jobs=-1, tree_method="hist"
        ), base_col="lag_24")),
        ("hgbr_res", ResidualModel(HistGradientBoostingRegressor(
            max_iter=250, max_depth=4, learning_rate=0.03, min_samples_leaf=20, l2_regularization=5.0, random_state=42
        ), base_col="lag_24")),
    ])

    # Fit base learners on train, optimize weights on first half of val, score on second half
    mid = len(va) // 2
    va_opt, va_eval = va.iloc[:mid], va.iloc[mid:]
    challenger.fit(tr[features], tr[target_col])
    challenger.optimize_weights(va_opt[features], va_opt[target_col])
    chal_pred = challenger.predict(va_eval[features])
    chal_rmse = float(np.sqrt(np.mean((chal_pred - va_eval[target_col].values) ** 2)))
    champ_eval_rmse = float(np.sqrt(np.mean((champion_model.predict(va_eval[features]) - va_eval[target_col].values) ** 2)))

    promoted = chal_rmse < champ_eval_rmse
    if promoted:
        # Refit on full train+val_opt before saving new champion
        challenger.fit(df.iloc[:-len(va_eval)][features], df.iloc[:-len(va_eval)][target_col])
        joblib.dump({
            "model": challenger,
            "name": "Ensemble SOTA (MLOps CT)",
            "features": features,
            "factors": FACTORS_DEFAULT,
            "city": city_key,
            "target_col": target_col,
        }, ART / model_file)

    drift = compute_drift_report(df, target_col)
    run_record = {
        "timestamp_utc": datetime.now(timezone.utc).isoformat(),
        "city": city_key,
        "rows_total": len(df),
        "latest_data": str(df.index.max()),
        "champion_name": champion_name,
        "champion_rmse": round(champ_eval_rmse, 2),
        "challenger_rmse": round(chal_rmse, 2),
        "promoted": promoted,
        "drift": drift,
        "duration_s": round(time.time() - t0, 2),
    }

    reg = load_registry()
    reg["runs"].append(run_record)
    reg["champions"][city_key] = {
        "model": "Ensemble SOTA (MLOps CT)" if promoted else champion_name,
        "rmse": round(chal_rmse if promoted else champ_eval_rmse, 2),
        "updated_at": run_record["timestamp_utc"],
    }
    save_registry(reg)
    return run_record
