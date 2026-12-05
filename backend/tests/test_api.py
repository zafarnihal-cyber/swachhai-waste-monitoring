from fastapi.testclient import TestClient
from app.main import app


def test_health_and_forecast():
    with TestClient(app) as client:
        res = client.get("/api/v1/health")
        assert res.status_code == 200
        assert res.json()["status"] == "healthy"

        f_res = client.post("/api/v1/ml/forecast", json={"horizon_hours": 8, "is_festival": True, "is_rainy": False})
        assert f_res.status_code == 200
        data = f_res.json()
        assert len(data) > 0
        assert "predicted_fill_pct" in data[0]

        r_res = client.post("/api/v1/ml/optimize-routes?horizon_hours=8")
        assert r_res.status_code == 200
        r_data = r_res.json()
        assert "fuel_saved_pct" in r_data
        assert r_data["optimized_distance_km"] <= r_data["static_distance_km"]
