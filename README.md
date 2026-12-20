# SwachhAI Command – Bengaluru (BBMP)

AI/ML-style public waste-collection command center: live bin telemetry, overflow forecasting, anomaly detection, CVRP-style truck routing, and a live Bengaluru map. Zero paid APIs.

```
backend/   FastAPI – runs the simulation loop, serves REST (/api/*) + /healthz
frontend/  React + Vite + Tailwind v4 + Leaflet + Recharts – polls /api/state every 1 s
render.yaml  Render Blueprint (API web service + static site)
```

## Run locally
Requires Python 3.12 and Node 20+.
```bash
# terminal 1 – API
cd backend && python -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env        # optional; env vars are read from the shell, so `export` them if you change defaults
uvicorn main:app --port 8000

# terminal 2 – UI
cd frontend && npm ci && npm run dev      # http://localhost:5173
```
In dev the UI defaults to `http://localhost:8000`. Interactive API docs: http://localhost:8000/docs

## Configuration
| Variable | Where | Purpose |
|---|---|---|
| `VITE_API_URL` | frontend, **build time** | Public API URL, no trailing slash. **Required in production** (no localhost fallback in prod builds). |
| `CORS_ORIGINS` | backend | Comma-separated allowed frontend origins. Default `*` (dev only); set to your site in production. |
| `ALLOW_RESET` | backend | `false` blocks the Reset button (HTTP 403) on a public demo. |

## Deploy
**Render (recommended, one click):** push to GitHub → *New → Blueprint* → pick the repo. Then set the two `sync: false` values:
1. `swachhai-api` → `CORS_ORIGINS=https://<your-static-site>.onrender.com`
2. `swachhai-web` → `VITE_API_URL=https://<your-api>.onrender.com`, then redeploy the static site (Vite bakes the variable in at build time).

**Vercel (frontend only):** root `frontend`, build `npm run build`, output `dist`, env `VITE_API_URL`. Host the API on Render as above.

Health check: `GET /healthz` → `{"status":"ok","bins":26,"trucks":5,...}`.

## Runtime behaviour & persistence
- **State is in memory, by design.** Bins, trucks and alerts live in the API process; a restart (or Render free-tier spin-down after ~15 min idle) re-seeds the same Bengaluru scenario at 07:30 IST. No database is needed for a demo/viva.
- **Run exactly one worker** (`--workers 1`, already set in `render.yaml`); multiple workers would each hold a different simulation.
- The simulation advances while the API is awake, regardless of how many browsers are connected; all viewers see the same state.
- **Transport is polling** (1 s) over REST. There is no WebSocket; if the API is unreachable the UI keeps the last frame, shows a red banner, and recovers automatically when polling succeeds.
- Free-tier cold start can take ~30–60 s; open the API URL once before a demo.
- Reset guard: set `ALLOW_RESET=false` for public links. Uploads are limited to 5 MB.

## Assumptions (Bengaluru scenario)
- **Zones** are functional categories (Market, Commercial/IT, Hospital, Residential), *not* BBMP's administrative zones or ward numbers. Coordinates are approximate landmark locations; 11 landmarks have a second "(Gate 2)" bin offset ≈0.003° to reach 26 bins.
- **Trucks/drivers/plates** (KA-01-G-1042 …) and starting depots are illustrative, not real BBMP fleet data. All routes share a central reference depot (12.9716 N, 77.5946 E) for the comparison chart.
- Bin capacity 240 kg; truck capacity 3,000 kg; speed 30 km/h; road-winding factor 1.3 × straight-line distance.
- Fill rates (%/hour): Market 7, Commercial 5.5, Hospital 4, Residential 3, ±jitter; ×1.8 for Market/Commercial during 08–11 and 17–21 IST. Hospital bins get a 1.5× dispatch priority.
- Fuel 0.45 L/km, diesel ₹94.3/L, 2.68 kg CO₂ per litre. Savings = fixed route (all 26 bins in list order) minus AI route (bins ≥50 %, nearest-neighbour).
- Time: 1× = 2 simulated minutes per real second; the clock starts 07:30 IST. Anomalies (stuck/offline 90–180 simulated min, or +25 % dumping spike) occur randomly.

## Known limitations
- "ML" is rule-based: forecasting uses current fill rate × rush-hour factor; no trained model. Vision triage is a deterministic mock keyed to the image bytes, not a real classifier.
- Routing is greedy nearest-neighbour with capacity limits (CVRP-style), not an exact solver; trucks move in straight lines, not along the road network; no traffic model.
- The fixed-vs-AI comparison is one citywide tour, not per-truck.
- No authentication, no persistence, no multi-tenant isolation – do not expose real municipal data through it.
- Map tiles come from CARTO/OpenStreetMap and need internet access.

## API
`GET /api/state` · `POST /api/control {playing?, speed?(1|2|5), reset?}` · `POST /api/dispatch/{bin_id}` · `POST /api/overflow/{bin_id}` · `POST /api/triage` (multipart: `file` or `sample`) · `GET /healthz`
