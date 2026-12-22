"""Utilitaires partagés par le notebook, l'API et l'application web.

Contient la classe ResidualModel requise pour désérialiser model.joblib,
ainsi que les outils de calcul d'intervalles de confiance, de simulation météo
"what-if", et de ventilation par zones urbaines.
"""
import numpy as np
import pandas as pd
from scipy.optimize import minimize


class ResidualModel:
    """Apprend l'écart entre la charge à prévoir et la charge de la veille (colonne base_col).

    Une forêt ou XGBoost ne peut pas prédire au-delà des valeurs vues à l'entraînement ;
    prédire un écart plutôt qu'un niveau évite ce plafonnement quand la saison change.
    """

    def __init__(self, model, base_col="lag_24"):
        self.model, self.base_col = model, base_col

    def fit(self, X, y):
        self.model.fit(X, np.asarray(y) - X[self.base_col].values)
        return self

    def predict(self, X):
        return self.model.predict(X) + X[self.base_col].values


class SOTAEnsembleModel:
    """Ensemble hybride pondéré (Ridge + ResidualXGBoost + ResidualHistGBR).

    Les poids convexes (w >= 0, sum(w) = 1) sont optimisés exclusivement sur le jeu de
    validation chronologique afin d'éviter toute fuite d'information.
    """

    def __init__(self, estimators: list[tuple[str, object]], weights: list[float] | None = None):
        self.estimators = estimators
        n = len(estimators)
        self.weights = list(weights) if weights is not None else [1.0 / n] * n

    def optimize_weights(self, X_val: pd.DataFrame, y_val: pd.Series) -> list[float]:
        preds = np.column_stack([m.predict(X_val) for _, m in self.estimators])
        y_arr = np.asarray(y_val)
        n = len(self.estimators)

        def loss(w):
            return float(np.mean((preds @ w - y_arr) ** 2))

        res = minimize(
            loss,
            x0=np.ones(n) / n,
            bounds=[(0.0, 1.0)] * n,
            constraints={"type": "eq", "fun": lambda w: np.sum(w) - 1.0},
        )
        self.weights = [round(float(x), 4) for x in res.x]
        return self.weights

    def fit(self, X, y):
        for _, m in self.estimators:
            m.fit(X, y)
        return self

    def predict(self, X):
        preds = np.column_stack([m.predict(X) for _, m in self.estimators])
        return preds @ np.asarray(self.weights)


class PyTorchTemporalAttentionRegressor:
    """Modèle profond PyTorch (GRU + Multi-Head Self-Attention + Résidu sur lag_24).

    Combine :
    1. Un encodeur séquentiel GRU + Self-Attention sur les retards historiques (>= 24 h)
    2. Un bloc contextuel Gated-MLP (LayerNorm + GELU + Dropout) sur météo/calendrier
    3. Une connexion résiduelle directe sur lag_24 (type DLinear / N-BEATS)
    """

    def __init__(self, base_col="lag_24", epochs=60, batch_size=128, lr=3e-3, seed=42):
        self.base_col = base_col
        self.epochs = epochs
        self.batch_size = batch_size
        self.lr = lr
        self.seed = seed
        self.seq_cols = None
        self.ctx_cols = None
        self.seq_mean = None
        self.seq_std = None
        self.ctx_mean = None
        self.ctx_std = None
        self.y_scale = 1.0
        self.net_state = None
        self.feature_names = None

    def _build_net(self, n_ctx: int):
        import torch
        import torch.nn as nn

        class _TemporalNet(nn.Module):
            def __init__(self, ctx_dim):
                super().__init__()
                self.gru = nn.GRU(input_size=1, hidden_size=32, num_layers=2, batch_first=True, dropout=0.1)
                self.attn = nn.MultiheadAttention(embed_dim=32, num_heads=2, dropout=0.1, batch_first=True)
                self.ctx_net = nn.Sequential(
                    nn.Linear(ctx_dim, 64),
                    nn.LayerNorm(64),
                    nn.GELU(),
                    nn.Dropout(0.15),
                    nn.Linear(64, 32),
                    nn.GELU(),
                )
                self.head = nn.Sequential(
                    nn.Linear(64, 32),
                    nn.GELU(),
                    nn.Linear(32, 1),
                )

            def forward(self, x_seq, x_ctx):
                # x_seq: (B, T, 1)
                h_seq, _ = self.gru(x_seq)
                attn_out, _ = self.attn(h_seq, h_seq, h_seq)
                seq_repr = attn_out[:, -1, :]
                ctx_repr = self.ctx_net(x_ctx)
                return self.head(torch.cat([seq_repr, ctx_repr], dim=-1)).squeeze(-1)

        return _TemporalNet(n_ctx)

    def fit(self, X: pd.DataFrame, y):
        import torch
        import torch.nn as nn
        from torch.utils.data import TensorDataset, DataLoader

        torch.manual_seed(self.seed)
        np.random.seed(self.seed)
        self.feature_names = list(X.columns)

        cand_seq = [c for c in ["lag_168", "lag_72", "lag_48", "lag_24"] if c in X.columns]
        self.seq_cols = cand_seq
        self.ctx_cols = [c for c in X.columns if c not in cand_seq]

        X_seq = X[self.seq_cols].values.astype(np.float32)
        X_ctx = X[self.ctx_cols].values.astype(np.float32)
        y_res = (np.asarray(y, dtype=np.float32) - X[self.base_col].values.astype(np.float32))

        self.seq_mean = X_seq.mean(axis=0, keepdims=True)
        self.seq_std = np.maximum(X_seq.std(axis=0, keepdims=True), 1e-4)
        self.ctx_mean = X_ctx.mean(axis=0, keepdims=True)
        self.ctx_std = np.maximum(X_ctx.std(axis=0, keepdims=True), 1e-4)
        self.y_scale = float(max(np.std(y_res), 1.0))

        Xs = ((X_seq - self.seq_mean) / self.seq_std)[..., None]
        Xc = (X_ctx - self.ctx_mean) / self.ctx_std
        yr = y_res / self.y_scale

        # Chronological internal validation (last 15%) for early stopping
        split = int(len(Xs) * 0.85)
        tr_ds = TensorDataset(torch.from_numpy(Xs[:split]), torch.from_numpy(Xc[:split]), torch.from_numpy(yr[:split]))
        tr_loader = DataLoader(tr_ds, batch_size=self.batch_size, shuffle=True)

        xv_s = torch.from_numpy(Xs[split:])
        xv_c = torch.from_numpy(Xc[split:])
        yv = torch.from_numpy(yr[split:])

        net = self._build_net(Xc.shape[1])
        opt = torch.optim.AdamW(net.parameters(), lr=self.lr, weight_decay=1e-2)
        sched = torch.optim.lr_scheduler.CosineAnnealingLR(opt, T_max=self.epochs)
        loss_fn = nn.HuberLoss(delta=1.0)

        best_val = float("inf")
        best_state = None
        for _ in range(self.epochs):
            net.train()
            for bs, bc, by in tr_loader:
                opt.zero_grad()
                out = net(bs, bc)
                loss = loss_fn(out, by)
                loss.backward()
                opt.step()
            sched.step()

            net.eval()
            with torch.no_grad():
                v_loss = float(loss_fn(net(xv_s, xv_c), yv))
            if v_loss < best_val:
                best_val = v_loss
                best_state = {k: v.cpu().clone() for k, v in net.state_dict().items()}

        self.net_state = best_state
        return self

    def predict(self, X: pd.DataFrame):
        import torch

        X_seq = X[self.seq_cols].values.astype(np.float32)
        X_ctx = X[self.ctx_cols].values.astype(np.float32)
        Xs = ((X_seq - self.seq_mean) / self.seq_std)[..., None]
        Xc = (X_ctx - self.ctx_mean) / self.ctx_std

        net = self._build_net(Xc.shape[1])
        net.load_state_dict(self.net_state)
        net.eval()
        with torch.no_grad():
            pred_res = net(torch.from_numpy(Xs), torch.from_numpy(Xc)).numpy() * self.y_scale
        return pred_res + X[self.base_col].values.astype(np.float64)


# Ratio historique moyen des 3 zones de Tétouan (Amendis SCADA)
ZONE_SHARES = {
    "zone1": 0.480,  # ~48.0 % de la charge totale
    "zone2": 0.313,  # ~31.3 % de la charge totale
    "zone3": 0.207,  # ~20.7 % de la charge totale
}

# Facteurs d'émission de référence pour le réseau électrique marocain (kgCO2/kWh)
FACTORS_DEFAULT = {
    "bas": 0.596,     # Source Ember 2025
    "central": 0.658, # Moyenne / médiane des estimations nationales
    "haut": 0.720,    # Source Climate Analytics / IEA
}


def compute_prediction_intervals(pred: np.ndarray, rmse: float = 2037.4, confidence: float = 0.90) -> tuple[np.ndarray, np.ndarray]:
    """Calcule les bornes inférieure et supérieure de la prévision.

    Utilise l'écart-type résiduel empirique (RMSE de test = ~2037 kW).
    Pour un niveau de 90%, z ≈ 1.645 ; pour 95%, z ≈ 1.96.
    """
    z_map = {0.80: 1.282, 0.90: 1.645, 0.95: 1.960, 0.99: 2.576}
    z = z_map.get(confidence, 1.645)
    margin = z * rmse
    lower = np.maximum(0, pred - margin)
    upper = pred + margin
    return lower, upper


def decompose_zones(pred_total: np.ndarray) -> dict[str, list[float]]:
    """Décompose la prévision totale en sous-zones de distribution (Zone 1, 2 et 3)."""
    return {
        "zone1_kw": [round(float(p * ZONE_SHARES["zone1"]), 1) for p in pred_total],
        "zone2_kw": [round(float(p * ZONE_SHARES["zone2"]), 1) for p in pred_total],
        "zone3_kw": [round(float(p * ZONE_SHARES["zone3"]), 1) for p in pred_total],
    }


# Sensibilités thermiques calibrées par territoire (kW par °C)
THERMAL_SENSITIVITY = {
    "tetouan": {"cool_per_c": 520.0, "heat_per_c": 380.0, "min_load": 1000.0},
    "marrakech": {"cool_per_c": 18.0, "heat_per_c": 12.0, "min_load": 200.0},
    "fes": {"cool_per_c": 2100.0, "heat_per_c": 1450.0, "min_load": 35000.0},
}


def simulate_weather_anomaly(
    rows: pd.DataFrame,
    base_pred: np.ndarray,
    delta_temp: float = 0.0,
    city: str = "tetouan",
) -> np.ndarray:
    """Simule l'impact d'une anomalie thermique (vague de chaleur ou grand froid) sur la prévision.

    Utilise des coefficients de thermo-sensibilité adaptés à l'échelle de chaque territoire :
    - Tétouan (~64 MW) : +520 kW/°C (>20°C), +380 kW/°C (<15°C)
    - Marrakech (~1.3 MW sur transformateurs 22 kV) : +18 kW/°C (>20°C), +12 kW/°C (<15°C)
    - Fès (~90 MW) : +2 100 kW/°C (>20°C), +1 450 kW/°C (<15°C)
    """
    if abs(delta_temp) < 1e-4:
        return base_pred.copy()

    params = THERMAL_SENSITIVITY.get(city.lower(), THERMAL_SENSITIVITY["tetouan"])
    adjusted_pred = np.array(base_pred, copy=True, dtype=float)
    temps = rows["temp"].values if "temp" in rows.columns else np.full(len(base_pred), 20.0)

    for i, t in enumerate(temps):
        new_t = t + delta_temp
        impact = 0.0
        # Sensibilité climatisation (au-dessus du confort ~20°C)
        if new_t > 20.0 or t > 20.0:
            cdd_diff = max(0.0, new_t - 20.0) - max(0.0, t - 20.0)
            impact += cdd_diff * params["cool_per_c"]
        # Sensibilité chauffage (en-dessous de 15°C)
        if new_t < 15.0 or t < 15.0:
            hdd_diff = max(0.0, 15.0 - new_t) - max(0.0, 15.0 - t)
            impact += hdd_diff * params["heat_per_c"]

        adjusted_pred[i] = max(params["min_load"], adjusted_pred[i] + impact)

    return adjusted_pred


def calculate_emissions_summary(energy_kwh: float, custom_factor: float = None) -> dict:
    """Calcule les émissions de CO2 estimées selon les scénarios officiels et optionnel personnalisé."""
    res = {k: round(energy_kwh * f / 1000.0, 2) for k, f in FACTORS_DEFAULT.items()}
    if custom_factor is not None and custom_factor > 0:
        res["personnalise"] = round(energy_kwh * custom_factor / 1000.0, 2)
    return res
