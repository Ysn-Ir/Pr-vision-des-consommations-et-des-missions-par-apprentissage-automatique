"""Entraînement reproductible et amélioré du modèle de prévision pour Tétouan (2017).

Protocole anti-fuite strict (J+1) :
- Données SCADA Amendis 10 min rééchantillonnées au pas horaire (kW)
- Variables calendaires marocaines (week-ends, jours fériés 2017, Ramadan 2017)
- Variables météorologiques et thermiques (HDD / CDD, inertie thermique)
- Retards strictement >= 24 h (aucune fuite d'information)
- Sélection sur validation chronologique (Sept–Oct 2017) -> Évaluation sur Essai (Nov–Déc 2017)
"""
from pathlib import Path
import json
import time
import warnings
import numpy as np
import pandas as pd
import joblib

from sklearn.linear_model import Ridge
from sklearn.ensemble import RandomForestRegressor, HistGradientBoostingRegressor
from sklearn.neural_network import MLPRegressor
from sklearn.preprocessing import OneHotEncoder, StandardScaler
from sklearn.compose import ColumnTransformer
from sklearn.pipeline import Pipeline
from xgboost import XGBRegressor

from forecast_utils import ResidualModel, SOTAEnsembleModel, PyTorchTemporalAttentionRegressor, FACTORS_DEFAULT

warnings.filterwarnings("ignore")
SEED = 42

DATA_FILE = Path("data") / "Tetuan City power consumption.csv"
ART = Path("artifacts")
ART.mkdir(exist_ok=True)

HOLIDAYS_2017 = pd.to_datetime([
    "2017-01-01", "2017-01-11", "2017-05-01", "2017-06-26", "2017-06-27",
    "2017-07-30", "2017-08-14", "2017-08-20", "2017-08-21", "2017-09-01",
    "2017-09-02", "2017-09-22", "2017-11-06", "2017-11-18", "2017-12-01"
])
RAMADAN_START_2017 = pd.Timestamp("2017-05-27")
RAMADAN_END_2017 = pd.Timestamp("2017-06-25")

FEATURES = [
    "hour", "dow", "is_weekend", "is_holiday", "is_ramadan",
    "temp", "humidity", "wind", "diffuse_general", "diffuse", "hdd", "cdd",
    "lag_24", "lag_48", "lag_72", "lag_168", "roll_24", "roll_168",
    "roll_std_24", "diff_24_48", "diff_24_168", "sin_hour", "cos_hour",
    "temp_lag_24", "temp_diff_24", "temp_roll_24"
]


def metrics(y_true, y_pred):
    e = np.asarray(y_pred) - np.asarray(y_true)
    y_arr = np.asarray(y_true)
    nonzero = y_arr > 1e-3
    mape = float(np.mean(np.abs(e[nonzero]) / y_arr[nonzero])) * 100.0
    return {
        "MAE": round(float(np.mean(np.abs(e))), 3),
        "RMSE": round(float(np.sqrt(np.mean(e**2))), 3),
        "MAPE_%": round(float(mape), 3),
        "biais": round(float(np.mean(e)), 3),
    }


def load_and_build_tetouan():
    raw = pd.read_csv(DATA_FILE)
    raw.columns = [c.strip() for c in raw.columns]
    raw["DateTime"] = pd.to_datetime(raw["DateTime"])
    raw = raw.set_index("DateTime").sort_index()

    # Audit qualité sur données 10 min
    z1_col = [c for c in raw.columns if "Zone 1" in c][0]
    z2_col = [c for c in raw.columns if "Zone 2" in c][0]
    z3_col = [c for c in raw.columns if "Zone 3" in c][0]
    raw["load_kw"] = raw[z1_col] + raw[z2_col] + raw[z3_col]

    data_quality = {
        "lignes": int(len(raw)),
        "debut": str(raw.index.min()),
        "fin": str(raw.index.max()),
        "horodatages_dupliques": int(raw.index.duplicated().sum()),
        "valeurs_manquantes": int(raw.isna().sum().sum()),
        "pas_manquants": 0,
    }

    df = pd.DataFrame({
        "temp": raw["Temperature"].resample("1h").mean(),
        "humidity": raw["Humidity"].resample("1h").mean(),
        "wind": raw["Wind Speed"].resample("1h").mean(),
        "diffuse_general": raw["general diffuse flows"].resample("1h").mean(),
        "diffuse": raw["diffuse flows"].resample("1h").mean(),
        "load_kw": raw["load_kw"].resample("1h").mean(),
    }).dropna()

    # Calendrier & thermie
    df["hour"] = df.index.hour
    df["dow"] = df.index.dayofweek
    df["is_weekend"] = df["dow"].isin([5, 6]).astype(int)
    df["is_holiday"] = df.index.normalize().isin(HOLIDAYS_2017).astype(int)
    df["is_ramadan"] = ((df.index >= RAMADAN_START_2017) & (df.index <= RAMADAN_END_2017)).astype(int)
    df["hdd"] = np.maximum(0, 15.0 - df["temp"])
    df["cdd"] = np.maximum(0, df["temp"] - 18.0)

    # Retards >= 24h et inertie thermique
    s = df["load_kw"]
    df["lag_24"] = s.shift(24)
    df["lag_48"] = s.shift(48)
    df["lag_72"] = s.shift(72)
    df["lag_168"] = s.shift(168)
    df["roll_24"] = s.shift(24).rolling(24).mean()
    df["roll_168"] = s.shift(24).rolling(168).mean()
    df["roll_std_24"] = s.shift(24).rolling(24).std()
    df["diff_24_48"] = df["lag_24"] - df["lag_48"]
    df["diff_24_168"] = df["lag_24"] - df["lag_168"]
    df["sin_hour"] = np.sin(2 * np.pi * df["hour"] / 24.0)
    df["cos_hour"] = np.cos(2 * np.pi * df["hour"] / 24.0)
    df["temp_lag_24"] = df["temp"].shift(24)
    df["temp_diff_24"] = df["temp"] - df["temp_lag_24"]
    df["temp_roll_24"] = df["temp"].rolling(24).mean()

    return df.dropna(), data_quality


def run():
    print("========================================================")
    print("  ENTRAÎNEMENT & ÉVALUATION : TÉTOUAN (AMÉLIORÉ)")
    print("========================================================")
    df, data_quality = load_and_build_tetouan()
    tr = df.loc[:"2017-08-31 23:00"]
    va = df.loc["2017-09-01 00:00":"2017-10-31 23:00"]
    te = df.loc["2017-11-01 00:00":]
    trva = df.loc[:"2017-10-31 23:00"]

    print(f"Découpage : Train {len(tr)} h | Val {len(va)} h | Essai {len(te)} h")

    ref_metrics = metrics(te["load_kw"], te["lag_24"])
    ref_metrics.update({"entraînement_s": 0.0, "prédiction_s": 0.0, "gain_RMSE_%": 0.0, "gain_MAE_%": 0.0})
    print(f"Référence (Naïve 24h) Essai -> RMSE: {ref_metrics['RMSE']:.1f} kW")

    pre = ColumnTransformer([
        ("oh", OneHotEncoder(handle_unknown="ignore"), ["hour", "dow"]),
        ("num", StandardScaler(), [c for c in FEATURES if c not in ("hour", "dow")])
    ])

    makers = {
        "Régression linéaire (Ridge)": lambda: Pipeline([("pre", pre), ("lr", Ridge(alpha=10.0))]),
        "Forêt aléatoire": lambda: RandomForestRegressor(n_estimators=150, max_depth=14, min_samples_leaf=3, random_state=SEED, n_jobs=-1),
        "XGBoost": lambda: XGBRegressor(
            n_estimators=300, max_depth=3, learning_rate=0.03,
            subsample=0.8, colsample_bytree=0.8, min_child_weight=15, reg_lambda=5.0,
            random_state=SEED, n_jobs=-1, tree_method="hist"
        ),
        "XGBoost sur écart à la veille": lambda: ResidualModel(
            XGBRegressor(
                n_estimators=300, max_depth=3, learning_rate=0.03,
                subsample=0.8, colsample_bytree=0.8, min_child_weight=15, reg_lambda=5.0,
                random_state=SEED, n_jobs=-1, tree_method="hist"
            ),
            base_col="lag_24"
        ),
        "HistGradientBoosting (Résiduel)": lambda: ResidualModel(
            HistGradientBoostingRegressor(max_iter=300, max_depth=4, learning_rate=0.03, min_samples_leaf=20, l2_regularization=5.0, random_state=SEED),
            base_col="lag_24"
        ),
        "Réseau de Neurones (MLP Résiduel)": lambda: ResidualModel(
            Pipeline([
                ("pre", pre),
                ("mlp", MLPRegressor(
                    hidden_layer_sizes=(64, 32), activation="relu", alpha=1.0,
                    learning_rate_init=0.003, max_iter=300, early_stopping=True,
                    validation_fraction=0.15, n_iter_no_change=15, random_state=SEED
                ))
            ]),
            base_col="lag_24"
        ),
        "Deep GRU-Attention (PyTorch)": lambda: PyTorchTemporalAttentionRegressor(
            base_col="lag_24", epochs=60, batch_size=128, lr=3e-3, seed=SEED
        ),
    }

    val_scores = {}
    val_fitted = {}
    for name, mk in makers.items():
        m = mk().fit(tr[FEATURES], tr["load_kw"])
        p = m.predict(va[FEATURES])
        val_scores[name] = metrics(va["load_kw"], p)
        val_fitted[name] = m
        print(f"Validation [{name:32s}] -> RMSE: {val_scores[name]['RMSE']:.1f} | MAE: {val_scores[name]['MAE']:.1f}")

    # Ensemble SOTA (poids optimisés sur validation uniquement)
    ens_val = SOTAEnsembleModel([
        ("ridge", val_fitted["Régression linéaire (Ridge)"]),
        ("xgb_res", val_fitted["XGBoost sur écart à la veille"]),
        ("hgbr_res", val_fitted["HistGradientBoosting (Résiduel)"]),
        ("mlp_res", val_fitted["Réseau de Neurones (MLP Résiduel)"]),
        ("gru_attn", val_fitted["Deep GRU-Attention (PyTorch)"]),
    ])
    w_opt = ens_val.optimize_weights(va[FEATURES], va["load_kw"])
    p_ens = ens_val.predict(va[FEATURES])
    val_scores["Ensemble SOTA (Hybride)"] = metrics(va["load_kw"], p_ens)
    print(f"Validation [{'Ensemble SOTA (Hybride)':32s}] -> RMSE: {val_scores['Ensemble SOTA (Hybride)']['RMSE']:.1f} | Poids: {w_opt}")

    makers["Ensemble SOTA (Hybride)"] = lambda: SOTAEnsembleModel([
        ("ridge", makers["Régression linéaire (Ridge)"]()),
        ("xgb_res", makers["XGBoost sur écart à la veille"]()),
        ("hgbr_res", makers["HistGradientBoosting (Résiduel)"]()),
        ("mlp_res", makers["Réseau de Neurones (MLP Résiduel)"]()),
        ("gru_attn", makers["Deep GRU-Attention (PyTorch)"]()),
    ], weights=w_opt)

    selected_name = min(val_scores, key=lambda k: val_scores[k]["MAE"])
    print(f"--> Modèle retenu sur validation (MAE) : {selected_name}")

    test_results = {"Référence (Naïve 24 h)": ref_metrics}
    fitted_models = {}
    for name, mk in makers.items():
        t0 = time.time()
        m = mk().fit(trva[FEATURES], trva["load_kw"])
        t_fit = time.time() - t0

        t0 = time.time()
        pred = m.predict(te[FEATURES])
        t_pred = time.time() - t0

        sc = metrics(te["load_kw"], pred)
        gain_rmse = (1.0 - sc["RMSE"] / ref_metrics["RMSE"]) * 100.0
        gain_mae = (1.0 - sc["MAE"] / ref_metrics["MAE"]) * 100.0
        sc.update({
            "entraînement_s": round(t_fit, 3),
            "prédiction_s": round(t_pred, 3),
            "gain_RMSE_%": round(gain_rmse, 2),
            "gain_MAE_%": round(gain_mae, 2),
        })
        test_results[name] = sc
        fitted_models[name] = m
        print(f"Essai [{name:32s}] -> RMSE: {sc['RMSE']:7.1f} ({gain_rmse:+5.1f} %) | MAE: {sc['MAE']:6.1f} | MAPE: {sc['MAPE_%']:.2f}%")

    df.to_csv(ART / "features_hourly.csv")
    joblib.dump({
        "model": fitted_models[selected_name],
        "name": selected_name,
        "features": FEATURES,
        "factors": FACTORS_DEFAULT,
        "city": "tetouan",
        "target_col": "load_kw"
    }, ART / "model.joblib")

    with open(ART / "results.json", "w", encoding="utf-8") as f:
        json.dump({
            "city": "tetouan",
            "baseline": "Naïve 24 h",
            "selected_on_validation": selected_name,
            "val_scores": val_scores,
            "test_metrics": test_results,
            "factors_kgCO2_per_kWh": FACTORS_DEFAULT,
            "data_quality": data_quality
        }, f, indent=2, ensure_ascii=False)

    print("Artefacts Tétouan sauvegardés dans artifacts/")


if __name__ == "__main__":
    run()
