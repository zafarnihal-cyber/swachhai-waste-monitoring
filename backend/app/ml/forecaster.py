import os
from datetime import datetime
import joblib
import numpy as np
import pandas as pd
from app.core.config import get_settings
from app.ml.train_models import train_and_save_all

ZONE_MAP = {
    "residential": 0,
    "school": 1,
    "transit": 2,
    "hospital": 3,
    "market": 4,
}


class FillRateForecaster:
    def __init__(self):
        settings = get_settings()
        model_path = os.path.join(settings.model_dir, "fill_forecaster_lgbm.pkl")
        if not os.path.exists(model_path):
            train_and_save_all()
        self.model = joblib.load(model_path)

    def predict_bins(
        self,
        bins: list,
        wards_by_id: dict,
        horizon_hours: int = 8,
        is_festival: bool = False,
        is_rainy: bool = False,
    ) -> list[dict]:
        if not bins:
            return []

        now = datetime.now()
        rows = []
        for b in bins:
            ward = wards_by_id.get(b.ward_id)
            comm_idx = ward.commercial_index if ward else 0.5
            rows.append({
                "zone_code": ZONE_MAP.get(b.zone_type, 0),
                "hour_of_day": now.hour,
                "is_weekend": 1 if now.weekday() >= 5 else 0,
                "is_festival": int(is_festival),
                "is_rainy": int(is_rainy),
                "commercial_idx": comm_idx,
                "horizon_h": horizon_hours,
            })

        df = pd.DataFrame(rows)
        deltas = self.model.predict(df)

        results = []
        for b, delta in zip(bins, deltas):
            pred_fill = float(np.clip(b.current_fill_pct + max(1.0, delta), 0.0, 100.0))
            hourly_rate = max(0.8, delta / max(1, horizon_hours))
            remaining_to_90 = max(0.0, 90.0 - b.current_fill_pct)
            hours_to_overflow = round(remaining_to_90 / hourly_rate, 1)

            if pred_fill >= 85.0:
                risk = "critical"
            elif pred_fill >= 70.0:
                risk = "high"
            elif pred_fill >= 50.0:
                risk = "moderate"
            else:
                risk = "low"

            results.append({
                "bin_id": b.id,
                "name": b.name,
                "ward_id": b.ward_id,
                "zone_type": b.zone_type,
                "current_fill_pct": round(b.current_fill_pct, 1),
                "predicted_fill_pct": round(pred_fill, 1),
                "hours_to_overflow": hours_to_overflow,
                "overflow_risk": risk,
            })

        results.sort(key=lambda x: x["predicted_fill_pct"], reverse=True)
        return results
