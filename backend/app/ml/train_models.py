import os
import joblib
import numpy as np
import pandas as pd
import lightgbm as lgb
from sklearn.ensemble import IsolationForest
from app.core.config import get_settings


def train_and_save_all():
    settings = get_settings()
    os.makedirs(settings.model_dir, exist_ok=True)
    rng = np.random.default_rng(42)

    # 1. Train LightGBM Fill-Rate Delta Forecaster
    n_samples = 6000
    zone_code = rng.integers(0, 5, size=n_samples)  # 0:res, 1:school, 2:transit, 3:hospital, 4:market
    hour_of_day = rng.integers(0, 24, size=n_samples)
    is_weekend = rng.integers(0, 2, size=n_samples)
    is_festival = rng.binomial(1, 0.12, size=n_samples)
    is_rainy = rng.binomial(1, 0.18, size=n_samples)
    commercial_idx = rng.uniform(0.2, 0.98, size=n_samples)
    horizon_h = rng.choice([4, 8, 12, 24], size=n_samples)

    zone_base_rate = np.array([2.2, 3.1, 4.0, 4.5, 5.4])[zone_code]
    peak_factor = np.where((hour_of_day >= 8) & (hour_of_day <= 21), 1.25, 0.65)
    fill_delta = (
        zone_base_rate
        * (horizon_h / 4.0)
        * peak_factor
        * (1.0 + 0.35 * commercial_idx)
        * (1.0 + 0.18 * is_weekend)
        * (1.0 + 0.42 * is_festival)
        * (1.0 + 0.15 * is_rainy)
        + rng.normal(0, 1.8, size=n_samples)
    )
    fill_delta = np.clip(fill_delta, 1.0, 85.0)

    X_fill = pd.DataFrame({
        "zone_code": zone_code,
        "hour_of_day": hour_of_day,
        "is_weekend": is_weekend,
        "is_festival": is_festival,
        "is_rainy": is_rainy,
        "commercial_idx": commercial_idx,
        "horizon_h": horizon_h,
    })

    gbm = lgb.LGBMRegressor(
        n_estimators=160,
        learning_rate=0.06,
        num_leaves=31,
        random_state=42,
        verbose=-1,
    )
    gbm.fit(X_fill, fill_delta)
    joblib.dump(gbm, os.path.join(settings.model_dir, "fill_forecaster_lgbm.pkl"))

    # 2. Train IsolationForest for Ghost-Collection & Fleet Telemetry Anomalies
    # Normal pickups: dwell 45-240s, speed 0-6 km/h, dist 2-20m, fill_drop 55-95%
    n_norm = 2000
    normal_ops = np.column_stack([
        rng.uniform(45, 240, n_norm),
        rng.uniform(0.0, 6.0, n_norm),
        rng.uniform(2.0, 20.0, n_norm),
        rng.uniform(55.0, 95.0, n_norm),
    ])
    iso = IsolationForest(n_estimators=120, contamination=0.06, random_state=42)
    iso.fit(normal_ops)
    joblib.dump(iso, os.path.join(settings.model_dir, "ghost_pickup_isoforest.pkl"))
    print(f"[SwachhAI ML] Saved trained models to {settings.model_dir}")


if __name__ == "__main__":
    train_and_save_all()
