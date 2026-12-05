import React, { useEffect, useState } from 'react';
import {
  Activity, AlertTriangle, Camera, CheckCircle2, Fuel, MapPin,
  RefreshCw, Route, ShieldAlert, Trash2, Truck, Upload
} from 'lucide-react';

const API_BASE = import.meta.env.VITE_API_URL || 'http://localhost:8000/api/v1';

export default function App() {
  const [overview, setOverview] = useState(null);
  const [forecasts, setForecasts] = useState([]);
  const [routePlan, setRoutePlan] = useState(null);
  const [horizon, setHorizon] = useState(8);
  const [isFestival, setIsFestival] = useState(false);
  const [isRainy, setIsRainy] = useState(false);
  const [visionResult, setVisionResult] = useState(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState('');

  const fetchAll = async () => {
    setLoading(true);
    setError('');
    try {
      const [ovRes, fcRes, rtRes] = await Promise.all([
        fetch(`${API_BASE}/dashboard/overview`),
        fetch(`${API_BASE}/ml/forecast`, {
          method: 'POST',
          headers: { 'Content-Type': 'application/json' },
          body: JSON.stringify({ horizon_hours: horizon, is_festival: isFestival, is_rainy: isRainy }),
        }),
        fetch(`${API_BASE}/ml/optimize-routes?horizon_hours=${horizon}&is_festival=${isFestival}&is_rainy=${isRainy}`, {
          method: 'POST',
        }),
      ]);
      if (!ovRes.ok) throw new Error('Backend API unreachable');
      setOverview(await ovRes.json());
      setForecasts(await fcRes.json());
      setRoutePlan(await rtRes.json());
    } catch (err) {
      setError('Connecting to FastAPI backend at ' + API_BASE + ' — start backend server to stream live ML predictions.');
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    fetchAll();
  }, [horizon, isFestival, isRainy]);

  const handleImageUpload = async (e) => {
    const file = e.target.files?.[0];
    if (!file) return;
    const form = new FormData();
    form.append('file', file);
    form.append('ward_id', 'WARD-01');
    form.append('location_label', 'Live Uploaded Street Frame');
    form.append('context_hint', 'street_cctv');

    const res = await fetch(`${API_BASE}/ml/vision/analyze`, { method: 'POST', body: form });
    if (res.ok) {
      setVisionResult(await res.json());
      fetchAll();
    }
  };

  return (
    <div className="min-h-screen bg-slate-950 text-slate-100 p-6 font-sans">
      <header className="max-w-7xl mx-auto flex flex-wrap items-center justify-between gap-4 border-b border-slate-800 pb-5 mb-6">
        <div>
          <div className="flex items-center gap-2.5">
            <span className="h-3 w-3 rounded-full bg-emerald-400 animate-pulse" />
            <h1 className="text-2xl font-bold tracking-tight">SwachhAI Command Center</h1>
            <span className="text-xs px-2.5 py-0.5 rounded-full bg-emerald-500/15 text-emerald-300 border border-emerald-500/30">
              Production API Connected
            </span>
          </div>
          <p className="text-sm text-slate-400 mt-1">
            LightGBM Fill Forecasting • Street Vision Intelligence • Google OR-Tools Dynamic CVRP
          </p>
        </div>

        <div className="flex flex-wrap items-center gap-3">
          <select
            value={horizon}
            onChange={(e) => setHorizon(Number(e.target.value))}
            className="bg-slate-900 border border-slate-700 rounded-lg px-3 py-2 text-sm"
          >
            <option value={4}>Forecast: +4 Hours</option>
            <option value={8}>Forecast: +8 Hours</option>
            <option value={24}>Forecast: +24 Hours</option>
          </select>
          <button
            onClick={() => setIsFestival(!isFestival)}
            className={`px-3 py-2 rounded-lg text-sm border ${isFestival ? 'bg-amber-500/20 border-amber-400 text-amber-200' : 'bg-slate-900 border-slate-700 text-slate-300'}`}
          >
            Festival Surge: {isFestival ? 'ON' : 'OFF'}
          </button>
          <button
            onClick={() => setIsRainy(!isRainy)}
            className={`px-3 py-2 rounded-lg text-sm border ${isRainy ? 'bg-sky-500/20 border-sky-400 text-sky-200' : 'bg-slate-900 border-slate-700 text-slate-300'}`}
          >
            Monsoon Rain: {isRainy ? 'ON' : 'OFF'}
          </button>
          <button
            onClick={fetchAll}
            className="flex items-center gap-1.5 bg-emerald-600 hover:bg-emerald-500 px-3.5 py-2 rounded-lg text-sm font-medium"
          >
            <RefreshCw className={`w-4 h-4 ${loading ? 'animate-spin' : ''}`} />
            Re-Solve
          </button>
        </div>
      </header>

      {error && (
        <div className="max-w-7xl mx-auto mb-6 p-4 rounded-xl bg-amber-950/50 border border-amber-500/40 text-amber-200 text-sm">
          {error}
        </div>
      )}

      {overview && (
        <main className="max-w-7xl mx-auto space-y-6">
          {/* KPI Strip */}
          <div className="grid grid-cols-2 md:grid-cols-4 gap-4">
            <div className="bg-slate-900/90 border border-slate-800 rounded-xl p-4">
              <div className="text-slate-400 text-xs uppercase flex items-center gap-1.5"><Trash2 className="w-4 h-4 text-rose-400" /> Critical Bins (&ge;80%)</div>
              <div className="text-2xl font-bold mt-1">{overview.kpis.critical_bins} / {overview.kpis.total_bins}</div>
            </div>
            <div className="bg-slate-900/90 border border-slate-800 rounded-xl p-4">
              <div className="text-slate-400 text-xs uppercase flex items-center gap-1.5"><Fuel className="w-4 h-4 text-emerald-400" /> OR-Tools Fuel Saved</div>
              <div className="text-2xl font-bold mt-1 text-emerald-400">{routePlan?.fuel_saved_pct ?? 0}%</div>
            </div>
            <div className="bg-slate-900/90 border border-slate-800 rounded-xl p-4">
              <div className="text-slate-400 text-xs uppercase flex items-center gap-1.5"><Camera className="w-4 h-4 text-amber-400" /> Dumping Blackspots</div>
              <div className="text-2xl font-bold mt-1">{overview.kpis.illegal_dumping_spots}</div>
            </div>
            <div className="bg-slate-900/90 border border-slate-800 rounded-xl p-4">
              <div className="text-slate-400 text-xs uppercase flex items-center gap-1.5"><ShieldAlert className="w-4 h-4 text-purple-400" /> Ghost-Pickup Flags</div>
              <div className="text-2xl font-bold mt-1">{overview.kpis.open_anomalies}</div>
            </div>
          </div>

          <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
            {/* Predictive Fill Forecast Table */}
            <div className="lg:col-span-2 bg-slate-900/80 border border-slate-800 rounded-xl p-5">
              <h2 className="font-semibold text-lg mb-3 flex items-center gap-2">
                <Activity className="w-5 h-5 text-emerald-400" />
                LightGBM Predictive Fill-Rate Queue (+{horizon}h)
              </h2>
              <div className="overflow-x-auto">
                <table className="w-full text-sm text-left">
                  <thead className="text-xs uppercase text-slate-400 border-b border-slate-800">
                    <tr>
                      <th className="py-2.5">Bin / Location</th>
                      <th className="py-2.5">Zone</th>
                      <th className="py-2.5">Now</th>
                      <th className="py-2.5">+{horizon}h Pred</th>
                      <th className="py-2.5">Time to 90%</th>
                      <th className="py-2.5">Risk</th>
                    </tr>
                  </thead>
                  <tbody className="divide-y divide-slate-800/70">
                    {forecasts.map((f) => (
                      <tr key={f.bin_id}>
                        <td className="py-2.5 font-medium">{f.name}</td>
                        <td className="py-2.5 capitalize text-slate-400">{f.zone_type}</td>
                        <td className="py-2.5">{f.current_fill_pct}%</td>
                        <td className="py-2.5 font-semibold text-emerald-300">{f.predicted_fill_pct}%</td>
                        <td className="py-2.5 text-slate-300">{f.hours_to_overflow} hrs</td>
                        <td className="py-2.5">
                          <span className={`px-2 py-0.5 rounded text-xs uppercase font-medium ${
                            f.overflow_risk === 'critical' ? 'bg-rose-500/20 text-rose-300' :
                            f.overflow_risk === 'high' ? 'bg-amber-500/20 text-amber-300' :
                            'bg-slate-800 text-slate-300'
                          }`}>
                            {f.overflow_risk}
                          </span>
                        </td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            </div>

            {/* Computer Vision Street Analyzer */}
            <div className="bg-slate-900/80 border border-slate-800 rounded-xl p-5 flex flex-col justify-between">
              <div>
                <h2 className="font-semibold text-lg mb-2 flex items-center gap-2">
                  <Camera className="w-5 h-5 text-amber-400" />
                  Live CCTV / Truck Vision Audit
                </h2>
                <p className="text-xs text-slate-400 mb-4">
                  Upload any street or bin image to run real backend inference for overflow, illegal dumping, and wet/dry/hazardous segregation.
                </p>
                <label className="flex flex-col items-center justify-center border-2 border-dashed border-slate-700 hover:border-emerald-500 rounded-xl p-5 cursor-pointer transition">
                  <Upload className="w-6 h-6 text-slate-400 mb-1" />
                  <span className="text-sm font-medium">Upload Street / Bin Frame</span>
                  <input type="file" accept="image/*" onChange={handleImageUpload} className="hidden" />
                </label>

                {visionResult && (
                  <div className="mt-4 p-3.5 rounded-lg bg-slate-950 border border-slate-800 text-xs space-y-1.5">
                    <div className="flex justify-between font-semibold text-sm">
                      <span className="uppercase text-emerald-400">{visionResult.event_type}</span>
                      <span>Conf: {(visionResult.confidence * 100).toFixed(1)}%</span>
                    </div>
                    <div>Wet: {visionResult.wet_waste_pct}% | Dry: {visionResult.dry_waste_pct}% | Haz: {visionResult.hazardous_pct}%</div>
                    <div className="text-slate-300 pt-1">{visionResult.recommended_action}</div>
                  </div>
                )}
              </div>

              <div className="mt-5 pt-4 border-t border-slate-800">
                <div className="text-xs font-semibold uppercase text-slate-400 mb-2">Recent Vision Detections</div>
                <div className="space-y-2 text-xs">
                  {overview.vision_events.slice(0, 3).map((ev) => (
                    <div key={ev.id} className="p-2.5 rounded bg-slate-950/80 border border-slate-800 flex justify-between">
                      <span>{ev.location_label}</span>
                      <span className="text-amber-300 font-medium">{ev.event_type}</span>
                    </div>
                  ))}
                </div>
              </div>
            </div>
          </div>

          {/* OR-Tools Dynamic Route Optimization */}
          {routePlan && (
            <div className="bg-slate-900/80 border border-slate-800 rounded-xl p-5">
              <div className="flex flex-wrap items-center justify-between gap-2 mb-4">
                <h2 className="font-semibold text-lg flex items-center gap-2">
                  <Route className="w-5 h-5 text-sky-400" />
                  Dynamic CVRP Dispatch Plan ({routePlan.algorithm})
                </h2>
                <div className="text-xs text-slate-300">
                  Static Route: <span className="line-through text-slate-500">{routePlan.static_distance_km} km</span> → Optimized: <span className="text-emerald-400 font-bold">{routePlan.optimized_distance_km} km</span> ({routePlan.co2_saved_kg} kg CO₂ saved)
                </div>
              </div>
              <div className="grid grid-cols-1 md:grid-cols-3 gap-4">
                {routePlan.routes.map((r) => (
                  <div key={r.truck_id} className="bg-slate-950 border border-slate-800 rounded-lg p-4">
                    <div className="flex items-center justify-between mb-2">
                      <span className="font-bold text-sky-300 flex items-center gap-1.5"><Truck className="w-4 h-4" /> {r.registration_no}</span>
                      <span className="text-xs text-slate-400">{r.total_distance_km} km • {r.total_load_kg} kg</span>
                    </div>
                    <div className="text-xs text-slate-400 mb-3">Driver: {r.driver_name}</div>
                    <ol className="space-y-1.5 text-xs">
                      {r.stops.map((s) => (
                        <li key={s.bin_id} className="flex justify-between items-center bg-slate-900 px-2.5 py-1.5 rounded">
                          <span>{s.sequence}. {s.name}</span>
                          <span className="text-emerald-400 font-medium">{s.predicted_fill_pct}%</span>
                        </li>
                      ))}
                    </ol>
                  </div>
                ))}
              </div>
            </div>
          )}
        </main>
      )}
    </div>
  );
}
