# SwachhAI Command — Predictive Public Waste Collection & Street Intelligence System

Complete production system combining:
- **LightGBM** multi-horizon (+4h / +8h / +24h) bin fill-rate & overflow forecasting with festival/rain/zone signals
- **Google OR-Tools** Capacitated Vehicle Routing Problem (CVRP) solver with Guided Local Search & CO2/fuel savings
- **Street Vision & Segregation Analyzer** for overflow, illegal street-corner dumping, and wet/dry/hazardous breakdown
- **IsolationForest + Trajectory Anomaly Engine** for detecting ghost collections and drive-by pickups
- **FastAPI + SQLAlchemy Async + PostgreSQL/PostGIS/TimescaleDB + React/Vite Command UI**

## Quick Run (Docker Compose)
```bash
cp .env.example .env
docker compose up --build -d
```
- Frontend Command Center: `http://localhost:3000`
- Backend Swagger Docs: `http://localhost:8000/docs`
