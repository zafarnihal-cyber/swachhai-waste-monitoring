import random
import time
import httpx

API_URL = "http://localhost:8000/api/v1"
BIN_IDS = ["BIN-101", "BIN-102", "BIN-103", "BIN-201", "BIN-202", "BIN-301", "BIN-401"]


def run_simulation(ticks: int = 5, delay_sec: float = 0.5):
    with httpx.Client(timeout=10.0) as client:
        for t in range(1, ticks + 1):
            bin_id = random.choice(BIN_IDS)
            fill_pct = round(random.uniform(35.0, 96.0), 1)
            payload = {
                "bin_id": bin_id,
                "fill_pct": fill_pct,
                "temperature_c": round(random.uniform(26.0, 35.0), 1),
                "methane_ppm": round(random.uniform(8.0, 42.0), 1),
                "is_festival": t % 3 == 0,
                "is_rainy": t % 4 == 0,
            }
            resp = client.post(f"{API_URL}/telemetry/ingest", json=payload)
            print(f"[Tick {t}] Ingested {bin_id} -> fill={fill_pct}% | status={resp.status_code}")
            time.sleep(delay_sec)


if __name__ == "__main__":
    run_simulation()
