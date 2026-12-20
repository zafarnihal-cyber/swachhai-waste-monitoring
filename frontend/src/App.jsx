import { useEffect, useMemo, useState } from "react";
import L from "leaflet";
import { MapContainer, TileLayer, CircleMarker, Marker, Polyline, Tooltip } from "react-leaflet";
import { AreaChart, Area, BarChart, Bar, XAxis, YAxis, Tooltip as RT, ResponsiveContainer, CartesianGrid, Legend } from "recharts";
import { Play, Pause, RotateCcw, LayoutDashboard, Truck, Database, Brain, X, Zap, Flame, Upload, Search, AlertTriangle } from "lucide-react";

// Production: VITE_API_URL must be set at build time. Localhost fallback is dev-only.
const API = (import.meta.env.VITE_API_URL || (import.meta.env.DEV ? "http://localhost:8000" : "")).replace(/\/$/, "");
const post = (p, body) => fetch(API + p, { method: "POST", headers: body ? { "Content-Type": "application/json" } : {}, body: body ? JSON.stringify(body) : undefined }).then(r => r.json());
const COL = { normal: "#22c55e", warning: "#f59e0b", critical: "#ef4444", offline: "#6b7280" };
const LBL = { normal: "Normal", warning: "Warning", critical: "Critical", offline: "Offline / Anomaly" };
const fmtEta = m => m == null ? "—" : m <= 0 ? "Overflow now" : `${Math.floor(m / 60)}h ${String(m % 60).padStart(2, "0")}m`;
const SAMPLES = ["KR Market – overflowing bin", "Indiranagar 100ft Rd – roadside dump", "Victoria Hospital – bio-waste area", "Jayanagar 4th Block – residential lane"];

function useLive() {
  const [s, setS] = useState(null), [err, setErr] = useState(false);
  useEffect(() => {
    let on = true;
    const f = () => fetch(API + "/api/state").then(r => r.json()).then(d => { if (on) { setS(d); setErr(false); } }).catch(() => on && setErr(true));
    f(); const id = setInterval(f, 1000); return () => { on = false; clearInterval(id); };
  }, []);
  return [s, err];
}

const Card = ({ title, right, children, className = "" }) => (
  <div className={`bg-white rounded-xl border border-slate-200 shadow-sm ${className}`}>
    {title && <div className="flex items-center justify-between px-4 pt-3 pb-1"><h3 className="font-semibold text-sm text-slate-700">{title}</h3>{right}</div>}
    <div className="p-4 pt-2">{children}</div>
  </div>
);
const Chip = ({ st }) => <span className="inline-flex items-center gap-1.5 text-xs font-medium px-2 py-0.5 rounded-full bg-slate-100"><i className="w-2 h-2 rounded-full" style={{ background: COL[st] }} />{LBL[st]}</span>;
const Bar2 = ({ pct, color = "#0f1b33" }) => <div className="h-2 bg-slate-100 rounded-full overflow-hidden"><div className="h-full rounded-full transition-all" style={{ width: `${Math.min(100, pct)}%`, background: color }} /></div>;

const iconCache = {};
const truckIcon = id => iconCache[id] ??= L.divIcon({ className: "truck-icon", iconSize: [34, 34], iconAnchor: [17, 17],
  html: `<div style="width:34px;height:34px;border-radius:10px;background:#0f1b33;border:2px solid #fff;display:flex;align-items:center;justify-content:center;font-size:18px;box-shadow:0 2px 8px #0008">🚛</div>` });

function LiveMap({ s, onBin, onTruck, showAI, showFixed }) {
  return (
    <MapContainer center={[12.9716, 77.5946]} zoom={11} className="h-full w-full rounded-xl z-0" scrollWheelZoom>
      <TileLayer url="https://{s}.basemaps.cartocdn.com/dark_all/{z}/{x}/{y}{r}.png" attribution="&copy; OpenStreetMap &copy; CARTO" />
      {showFixed && <Polyline positions={s.compare.fixed_pts} pathOptions={{ color: "#f97316", weight: 2, opacity: .6, dashArray: "6 6" }} />}
      {showAI && <Polyline positions={s.compare.ai_pts} pathOptions={{ color: "#22d3ee", weight: 3, opacity: .9 }} />}
      {s.bins.map(b => (
        <CircleMarker key={b.id} center={[b.lat, b.lng]} radius={b.status === "critical" ? 11 : 9} eventHandlers={{ click: () => onBin(b.id) }}
          pathOptions={{ color: "#fff", weight: 1.5, fillColor: COL[b.status], fillOpacity: .95 }}>
          <Tooltip>{b.name} · {b.fill == null ? "offline" : b.fill.toFixed(0) + "%"}</Tooltip>
        </CircleMarker>))}
      {s.trucks.map(t => (
        <Marker key={t.id} position={[t.lat, t.lng]} icon={truckIcon(t.id)} eventHandlers={{ click: () => onTruck(t.id) }}>
          <Tooltip>{t.plate} · {t.load_pct}% · {t.state}</Tooltip>
        </Marker>))}
    </MapContainer>
  );
}

function Drawer({ s, sel, close, toast }) {
  if (!sel) return null;
  const bin = sel.kind === "bin" ? s.bins.find(b => b.id === sel.id) : null;
  const tr = sel.kind === "truck" ? s.trucks.find(t => t.id === sel.id) : null;
  const act = async (p) => { const r = await post(p); toast(r.ok ? "Done" : r.reason); };
  return (
    <aside className="fixed right-0 top-0 h-full w-full sm:w-96 bg-white shadow-2xl z-[1000] overflow-y-auto border-l border-slate-200">
      <div className="flex items-center justify-between p-4 bg-[#0f1b33] text-white">
        <div><div className="text-xs opacity-70">{bin ? `${bin.id} · ${bin.zone} Zone` : tr?.id}</div><div className="font-semibold">{bin ? bin.name : tr?.plate}</div></div>
        <button onClick={close}><X /></button>
      </div>
      {bin && <div className="p-4 space-y-4">
        <div className="flex items-center justify-between"><Chip st={bin.status} /><span className="text-3xl font-bold">{bin.fill == null ? "—" : bin.fill.toFixed(0) + "%"}</span></div>
        {bin.anomaly && <div className="flex gap-2 text-sm bg-amber-50 text-amber-800 p-3 rounded-lg"><AlertTriangle size={16} />Sensor {bin.anomaly === "stuck" ? "stuck (frozen readings)" : "offline"} – dispatch blocked until verified.</div>}
        <div className="grid grid-cols-2 gap-3 text-sm">
          <div className="bg-slate-50 rounded-lg p-3"><div className="text-slate-500 text-xs">Time to 90%</div><b>{fmtEta(bin.eta)}</b></div>
          <div className="bg-slate-50 rounded-lg p-3"><div className="text-slate-500 text-xs">Assigned truck</div><b>{bin.assigned || "Unassigned"}</b></div>
          <div className="bg-slate-50 rounded-lg p-3"><div className="text-slate-500 text-xs">Temperature</div><b>{bin.temp} °C</b></div>
          <div className="bg-slate-50 rounded-lg p-3"><div className="text-slate-500 text-xs">Odor (NH₃/H₂S idx)</div><b>{bin.odor ?? "—"}</b></div>
        </div>
        <div><div className="text-xs text-slate-500 mb-1">Fill trend</div>
          <div className="h-28"><ResponsiveContainer><AreaChart data={bin.hist}><XAxis dataKey="t" hide /><YAxis domain={[0, 100]} hide /><RT /><Area dataKey="v" stroke="#0f1b33" fill="#0f1b3322" connectNulls /></AreaChart></ResponsiveContainer></div></div>
        <div className="flex gap-2">
          <button onClick={() => act(`/api/dispatch/${bin.id}`)} className="flex-1 bg-[#0f1b33] text-white rounded-lg py-2 text-sm font-medium flex items-center justify-center gap-1"><Truck size={15} />Dispatch Truck</button>
          <button onClick={() => act(`/api/overflow/${bin.id}`)} className="flex-1 border border-red-300 text-red-600 rounded-lg py-2 text-sm font-medium flex items-center justify-center gap-1"><Flame size={15} />Force Overflow</button>
        </div>
      </div>}
      {tr && <div className="p-4 space-y-3 text-sm">
        <div>Driver: <b>{tr.driver}</b></div><div>Status: <b className="capitalize">{tr.state}</b></div>
        <div>Load: <b>{tr.load_kg} / {tr.cap} kg ({tr.load_pct}%)</b><Bar2 pct={tr.load_pct} /></div>
        <div>Fuel: <b>{tr.fuel} L</b> · Distance: <b>{tr.km} km</b> · Trips: <b>{tr.trips}</b></div>
        <div className="font-medium pt-2">Assigned stops</div>
        {tr.route.length ? <ol className="list-decimal pl-5 space-y-1">{tr.route.map(r => <li key={r.id}>{r.name}</li>)}</ol> : <div className="text-slate-500">No active stops</div>}
      </div>}
    </aside>
  );
}

const Kpi = ({ label, value, sub, tone }) => (
  <Card><div className="text-xs text-slate-500">{label}</div><div className="text-2xl font-bold mt-1" style={{ color: tone }}>{value}</div><div className="text-xs text-slate-400">{sub}</div></Card>);

function AlertFeed({ alerts, h = "h-full" }) {
  const dot = { crit: "bg-red-500", warn: "bg-amber-500", ok: "bg-emerald-500", info: "bg-slate-400" };
  return <div className={`${h} overflow-y-auto space-y-2 pr-1`}>{alerts.map((a, i) => (
    <div key={i} className="flex gap-2 text-sm"><i className={`mt-1.5 w-2 h-2 rounded-full shrink-0 ${dot[a.level]}`} /><div><span className="text-xs text-slate-400 mr-1">{a.t}</span>{a.msg}</div></div>))}</div>;
}

function MapToggles({ a, b }) {
  const T = ({ on, set, label, c }) => <button onClick={() => set(!on)} className={`text-xs px-2.5 py-1 rounded-full border ${on ? "text-white" : "bg-white text-slate-600"}`} style={on ? { background: c, borderColor: c } : {}}>{label}</button>;
  return <div className="flex gap-2"><T on={a[0]} set={a[1]} label="AI CVRP route" c="#0891b2" /><T on={b[0]} set={b[1]} label="Fixed route" c="#ea580c" /></div>;
}

function Command({ s, open }) {
  const [ai, setAi] = useState(true), [fx, setFx] = useState(false);
  const k = s.kpi;
  return (<div className="space-y-4">
    <div className="grid grid-cols-2 lg:grid-cols-5 gap-3">
      <Kpi label="Active Bins" value={`${k.active}/${k.total}`} sub="sensors reporting" />
      <Kpi label="Critical Bins" value={k.critical} sub=">80% fill" tone="#dc2626" />
      <Kpi label="Trucks En Route" value={`${k.en_route}/${s.trucks.length}`} sub="live fleet" />
      <Kpi label="Collection Efficiency" value={`${k.efficiency}%`} sub={`${k.collected} pickups · ${k.kg} kg`} tone="#059669" />
      <Kpi label="CO₂ Saved (AI routing)" value={`${k.co2} kg`} sub="vs fixed route / shift" tone="#0891b2" />
    </div>
    <div className="grid lg:grid-cols-3 gap-4">
      <Card title="Live Bengaluru Map" className="lg:col-span-2" right={<MapToggles a={[ai, setAi]} b={[fx, setFx]} />}>
        <div className="h-[460px]"><LiveMap s={s} showAI={ai} showFixed={fx} onBin={id => open("bin", id)} onTruck={id => open("truck", id)} /></div>
        <div className="flex flex-wrap gap-3 mt-3 text-xs">{Object.keys(COL).map(c => <span key={c} className="flex items-center gap-1"><i className="w-2.5 h-2.5 rounded-full" style={{ background: COL[c] }} />{LBL[c]}</span>)}</div>
      </Card>
      <Card title="Real-time Alert Feed"><div className="h-[500px]"><AlertFeed alerts={s.alerts} /></div></Card>
    </div></div>);
}

function Fleet({ s, open }) {
  const c = s.compare;
  const data = [{ m: "Distance (km)", Fixed: c.fixed_km, AI: c.ai_km }, { m: "Fuel cost (₹)", Fixed: c.fixed_inr, AI: c.ai_inr }];
  return (<div className="space-y-4">
    <div className="grid grid-cols-2 lg:grid-cols-4 gap-3">
      <Kpi label="Distance Saved" value={`${c.saved_km} km`} sub={`${c.fixed_km} → ${c.ai_km} km`} tone="#059669" />
      <Kpi label="Fuel Saved" value={`₹${c.saved_inr}`} sub="diesel @ ₹94.3/L" tone="#059669" />
      <Kpi label="CO₂ Reduced" value={`${c.co2_saved} kg`} sub="2.68 kg per litre" tone="#0891b2" />
      <Kpi label="Bins Cleared" value={`${c.ai_stops} vs ${c.fixed_stops}`} sub="AI targeted vs fixed all-stops" />
    </div>
    <Card title="Traditional Fixed Route vs AI-Optimized CVRP"><div className="h-64"><ResponsiveContainer><BarChart data={data}><CartesianGrid strokeDasharray="3 3" vertical={false} /><XAxis dataKey="m" /><YAxis /><RT /><Legend /><Bar dataKey="Fixed" fill="#f97316" radius={[6, 6, 0, 0]} /><Bar dataKey="AI" fill="#0891b2" radius={[6, 6, 0, 0]} /></BarChart></ResponsiveContainer></div></Card>
    <div className="grid md:grid-cols-2 xl:grid-cols-3 gap-4">{s.trucks.map(t => (
      <Card key={t.id}>
        <div className="flex justify-between items-start"><div><div className="font-semibold">{t.plate}</div><div className="text-sm text-slate-500">{t.driver}</div></div>
          <span className={`text-xs px-2 py-0.5 rounded-full capitalize ${t.state === "idle" ? "bg-slate-100" : "bg-cyan-100 text-cyan-800"}`}>{t.state}</span></div>
        <div className="mt-3 text-xs text-slate-500 flex justify-between"><span>Load {t.load_kg}/{t.cap} kg</span><span>{t.load_pct}%</span></div>
        <Bar2 pct={t.load_pct} color={t.load_pct > 85 ? "#ef4444" : "#0f1b33"} />
        <div className="grid grid-cols-3 gap-2 text-xs mt-3 text-center"><div className="bg-slate-50 rounded p-2"><b>{t.fuel} L</b><br />fuel</div><div className="bg-slate-50 rounded p-2"><b>{t.km} km</b><br />driven</div><div className="bg-slate-50 rounded p-2"><b>{t.route.length}</b><br />stops</div></div>
        <div className="text-xs mt-3 text-slate-600 min-h-8">{t.route.length ? t.route.map(r => r.name).join(" → ") : "Awaiting critical bin assignment"}</div>
        <button onClick={() => open("truck", t.id)} className="mt-2 text-xs text-cyan-700 font-medium">Inspect →</button>
      </Card>))}</div></div>);
}

function Telemetry({ s, open, toast }) {
  const [q, setQ] = useState(""), [zone, setZone] = useState("All"), [st, setSt] = useState("All");
  const rows = s.bins.filter(b => (zone === "All" || b.zone === zone) && (st === "All" || b.status === st) && b.name.toLowerCase().includes(q.toLowerCase()));
  const Sel = ({ v, set, opts }) => <select value={v} onChange={e => set(e.target.value)} className="border border-slate-200 rounded-lg px-3 py-2 text-sm bg-white">{opts.map(o => <option key={o}>{o}</option>)}</select>;
  return (<Card title={`Bin Telemetry & Predictions (${rows.length})`}>
    <div className="flex flex-wrap gap-2 mb-3">
      <div className="relative flex-1 min-w-48"><Search size={15} className="absolute left-3 top-3 text-slate-400" /><input value={q} onChange={e => setQ(e.target.value)} placeholder="Search bins…" className="w-full border border-slate-200 rounded-lg pl-9 pr-3 py-2 text-sm" /></div>
      <Sel v={zone} set={setZone} opts={["All", "Market", "Commercial", "Hospital", "Residential"]} /><Sel v={st} set={setSt} opts={["All", "normal", "warning", "critical", "offline"]} />
    </div>
    <div className="overflow-x-auto"><table className="w-full text-sm min-w-[760px]">
      <thead><tr className="text-left text-xs text-slate-500 border-b"><th className="py-2">Bin</th><th>Zone</th><th>Fill</th><th>Status</th><th>Time to 90%</th><th>Truck</th><th></th></tr></thead>
      <tbody>{rows.map(b => (<tr key={b.id} className="border-b border-slate-100 hover:bg-slate-50">
        <td className="py-2 font-medium cursor-pointer" onClick={() => open("bin", b.id)}>{b.name}</td><td>{b.zone}{b.priority > 1 && <span className="ml-1 text-xs text-red-600">★ priority</span>}</td>
        <td className="w-36"><div className="flex items-center gap-2"><div className="flex-1"><Bar2 pct={b.fill ?? 0} color={COL[b.status]} /></div><span className="w-9 text-xs">{b.fill == null ? "—" : b.fill.toFixed(0) + "%"}</span></div></td>
        <td><Chip st={b.status} /></td><td>{fmtEta(b.eta)}</td><td>{b.assigned || "—"}</td>
        <td><button onClick={async () => { const r = await post(`/api/dispatch/${b.id}`); toast(r.ok ? `Dispatched for ${b.name}` : r.reason); }} className="text-xs bg-[#0f1b33] text-white px-3 py-1.5 rounded-lg">Dispatch Now</button></td></tr>))}</tbody>
    </table></div></Card>);
}

function Insights({ s }) {
  const [file, setFile] = useState(null), [sample, setSample] = useState(SAMPLES[0]), [res, setRes] = useState(null), [busy, setBusy] = useState(false);
  const preview = useMemo(() => file ? URL.createObjectURL(file) : null, [file]);
  const run = async () => {
    setBusy(true); const fd = new FormData(); file ? fd.append("file", file) : fd.append("sample", sample);
    const r = await fetch(API + "/api/triage", { method: "POST", body: fd }).then(r => r.json()); await new Promise(r => setTimeout(r, 700)); setRes(r); setBusy(false);
  };
  const sevC = { Low: "text-emerald-600", Moderate: "text-amber-600", High: "text-orange-600", Severe: "text-red-600" };
  return (<div className="grid lg:grid-cols-2 gap-4">
    <Card title="Waste Generated by BBMP Zone (kg, live)"><div className="h-64"><ResponsiveContainer><BarChart data={s.zone_kg}><CartesianGrid strokeDasharray="3 3" vertical={false} /><XAxis dataKey="zone" /><YAxis /><RT /><Bar dataKey="kg" fill="#0f1b33" radius={[6, 6, 0, 0]} /></BarChart></ResponsiveContainer></div></Card>
    <Card title="Hourly Generation Trend (kg)"><div className="h-64"><ResponsiveContainer><AreaChart data={s.hourly}><CartesianGrid strokeDasharray="3 3" vertical={false} /><XAxis dataKey="hour" interval={3} /><YAxis /><RT /><Area dataKey="kg" stroke="#0891b2" fill="#0891b233" /></AreaChart></ResponsiveContainer></div></Card>
    <Card title="Anomaly Detection Log"><div className="h-72"><AlertFeed alerts={s.alerts.filter(a => a.kind === "anomaly")} /></div></Card>
    <Card title="Street Vision Triage (Citizen Photo)">
      <div className="space-y-3 text-sm">
        <select value={sample} onChange={e => { setSample(e.target.value); setFile(null); }} className="w-full border border-slate-200 rounded-lg px-3 py-2">{SAMPLES.map(x => <option key={x}>{x}</option>)}</select>
        <label className="flex items-center justify-center gap-2 border-2 border-dashed border-slate-300 rounded-lg py-4 cursor-pointer text-slate-500"><Upload size={16} />{file ? file.name : "or upload a bin / street photo"}<input type="file" accept="image/*" hidden onChange={e => { setFile(e.target.files[0] || null); setRes(null); }} /></label>
        {preview && <img src={preview} alt="upload preview" className="h-32 rounded-lg object-cover" />}
        <button onClick={run} disabled={busy} className="w-full bg-[#0f1b33] text-white rounded-lg py-2 font-medium flex justify-center items-center gap-2"><Zap size={15} />{busy ? "Analyzing…" : "Analyze with AI"}</button>
        {res && <div className="bg-slate-50 rounded-lg p-3 space-y-1"><div>Overflow severity: <b className={sevC[res.severity]}>{res.severity}</b></div><div>Waste type: <b>{res.waste_type}</b> · Confidence {Math.round(res.confidence * 100)}%</div><div>Recommended: <b>{res.action}</b></div></div>}
      </div></Card></div>);
}

const NAV = [["command", "Command Center", LayoutDashboard], ["fleet", "Fleet & Routes", Truck], ["telemetry", "Bin Telemetry", Database], ["insights", "AI Insights", Brain]];

export default function App() {
  const [s, err] = useLive();
  const [view, setView] = useState("command"), [sel, setSel] = useState(null), [msg, setMsg] = useState(null), [now, setNow] = useState(new Date());
  useEffect(() => { const id = setInterval(() => setNow(new Date()), 1000); return () => clearInterval(id); }, []);
  const toast = m => { setMsg(m); setTimeout(() => setMsg(null), 3000); };
  const ist = now.toLocaleTimeString("en-IN", { timeZone: "Asia/Kolkata", hour12: false });
  const ctl = async b => { const r = await post("/api/control", b).catch(() => ({})); if (r.detail) toast(r.detail); };
  return (
    <div className="min-h-screen flex flex-col md:flex-row">
      <nav className="md:w-56 bg-[#0f1b33] text-white md:min-h-screen flex md:flex-col gap-1 p-2 md:p-4 overflow-x-auto shrink-0">
        <div className="hidden md:block mb-6"><div className="text-lg font-bold">SwachhAI Command</div><div className="text-xs opacity-60">BBMP · Bengaluru</div></div>
        {NAV.map(([k, l, I]) => <button key={k} onClick={() => setView(k)} className={`flex items-center gap-2 px-3 py-2 rounded-lg text-sm whitespace-nowrap ${view === k ? "bg-white/15" : "opacity-70 hover:bg-white/10"}`}><I size={16} />{l}</button>)}
      </nav>
      <main className="flex-1 min-w-0">
        <header className="sticky top-0 z-[900] bg-white/90 backdrop-blur border-b border-slate-200 px-4 py-2 flex flex-wrap items-center gap-3">
          <div className="text-sm"><b>{ist}</b> IST{s && <span className="text-slate-500"> · Sim {s.clock}</span>}</div>
          <div className="flex-1" />
          {s && <>
            <button onClick={() => ctl({ playing: !s.playing })} className="flex items-center gap-1 bg-[#0f1b33] text-white px-3 py-1.5 rounded-lg text-sm">{s.playing ? <Pause size={14} /> : <Play size={14} />}{s.playing ? "Pause" : "Play"}</button>
            <button onClick={() => ctl({ reset: true })} className="flex items-center gap-1 border px-3 py-1.5 rounded-lg text-sm"><RotateCcw size={14} />Reset</button>
            <div className="flex rounded-lg border overflow-hidden text-sm">{[1, 2, 5].map(v => <button key={v} onClick={() => ctl({ speed: v })} className={`px-3 py-1.5 ${s.speed === v ? "bg-cyan-600 text-white" : "bg-white"}`}>{v}x</button>)}</div></>}
        </header>
        <div className="p-4">
          {err && <div className="mb-3 bg-red-50 text-red-700 text-sm p-3 rounded-lg">Cannot reach backend at {API || "(VITE_API_URL is not set)"}. Retrying every second. Local dev: <code>uvicorn main:app --port 8000</code>.</div>}
          {!s ? <div className="text-slate-500">Connecting to telemetry…</div> : <>
            {view === "command" && <Command s={s} open={(kind, id) => setSel({ kind, id })} />}
            {view === "fleet" && <Fleet s={s} open={(kind, id) => setSel({ kind, id })} />}
            {view === "telemetry" && <Telemetry s={s} open={(kind, id) => setSel({ kind, id })} toast={toast} />}
            {view === "insights" && <Insights s={s} />}
            <Drawer s={s} sel={sel} close={() => setSel(null)} toast={toast} /></>}
        </div>
      </main>
      {msg && <div className="fixed bottom-4 left-1/2 -translate-x-1/2 z-[2000] bg-[#0f1b33] text-white text-sm px-4 py-2 rounded-lg shadow-lg">{msg}</div>}
    </div>);
}
