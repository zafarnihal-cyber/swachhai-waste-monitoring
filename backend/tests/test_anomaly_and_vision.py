import io
from PIL import Image
from fastapi.testclient import TestClient
from app.main import app


def test_ghost_collection_and_vision_upload():
    with TestClient(app) as client:
        # 1. Ghost collection (truck drove past at 32 km/h, 60m away)
        ghost_res = client.post(
            "/api/v1/ml/anomaly/ghost-check",
            json={
                "truck_id": "TRK-02",
                "bin_id": "BIN-203",
                "dwell_seconds": 6.0,
                "avg_speed_kmh": 32.0,
                "distance_to_bin_m": 60.0,
                "pre_pickup_fill_pct": 85.0,
                "post_pickup_fill_pct": 85.0,
            },
        )
        assert ghost_res.status_code == 200
        assert ghost_res.json()["is_anomaly"] is True

        # 2. Vision upload endpoint with synthetic image
        img = Image.new("RGB", (256, 256), color=(65, 130, 55))
        buf = io.BytesIO()
        img.save(buf, format="JPEG")
        buf.seek(0)

        vis_res = client.post(
            "/api/v1/ml/vision/analyze",
            files={"file": ("street.jpg", buf.getvalue(), "image/jpeg")},
            data={"ward_id": "WARD-01", "location_label": "Test Junction", "context_hint": "street_cctv"},
        )
        assert vis_res.status_code == 200
        body = vis_res.json()
        assert "wet_waste_pct" in body and "dry_waste_pct" in body and "hazardous_pct" in body
