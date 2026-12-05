import os
import joblib
import numpy as np
from app.core.config import get_settings
from app.ml.train_models import train_and_save_all


class GhostCollectionDetector:
    def __init__(self):
        settings = get_settings()
        model_path = os.path.join(settings.model_dir, "ghost_pickup_isoforest.pkl")
        if not os.path.exists(model_path):
            train_and_save_all()
        self.model = joblib.load(model_path)

    def evaluate_pickup(
        self,
        dwell_seconds: float,
        avg_speed_kmh: float,
        distance_to_bin_m: float,
        pre_fill: float,
        post_fill: float,
    ) -> dict:
        fill_drop = max(0.0, pre_fill - post_fill)
        features = np.array([[dwell_seconds, avg_speed_kmh, distance_to_bin_m, fill_drop]])
        pred = self.model.predict(features)[0]  # -1 anomaly, 1 normal
        raw_score = float(-self.model.score_samples(features)[0])

        # Explicit domain rules paired with IsolationForest
        if distance_to_bin_m > 45.0 or (dwell_seconds < 15.0 and avg_speed_kmh > 14.0):
            return {
                "is_anomaly": True,
                "anomaly_type": "ghost_collection",
                "anomaly_score": round(max(0.86, min(0.99, raw_score)), 3),
                "verdict": f"Drive-by without stop ({avg_speed_kmh:.1f} km/h, {distance_to_bin_m:.0f}m away). Pickup rejected.",
            }
        if fill_drop < 25.0 and pre_fill > 60.0:
            return {
                "is_anomaly": True,
                "anomaly_type": "incomplete_clearance",
                "anomaly_score": round(max(0.78, min(0.96, raw_score)), 3),
                "verdict": f"Bin fill only dropped from {pre_fill:.0f}% to {post_fill:.0f}%. Supervisor audit triggered.",
            }
        if pred == -1:
            return {
                "is_anomaly": True,
                "anomaly_type": "telemetry_outlier",
                "anomaly_score": round(min(0.95, raw_score), 3),
                "verdict": "Unusual dwell/movement pattern detected by IsolationForest.",
            }

        return {
            "is_anomaly": False,
            "anomaly_type": "verified_collection",
            "anomaly_score": round(min(0.35, raw_score * 0.4), 3),
            "verdict": f"Verified collection: dwell {dwell_seconds:.0f}s, fill reduced by {fill_drop:.0f}%.",
        }
