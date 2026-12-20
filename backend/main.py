"""SwachhAI Command - FastAPI backend with a live server-side simulation loop."""
import asyncio, math, os, random, hashlib, datetime as dt
from contextlib import asynccontextmanager
from typing import Optional
from fastapi import FastAPI, UploadFile, File, Form, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel

# --- runtime config (see backend/.env.example) ---
CORS_ORIGINS = [o.strip() for o in os.getenv("CORS_ORIGINS", "*").split(",") if o.strip()]
ALLOW_RESET = os.getenv("ALLOW_RESET", "true").lower() == "true"   # set false on a public demo to stop strangers resetting it
MAX_UPLOAD = 5 * 1024 * 1024


@asynccontextmanager
async def lifespan(_):
    reset()
    task = asyncio.create_task(loop())
    yield
    task.cancel()


app = FastAPI(title="SwachhAI Command", lifespan=lifespan)
app.add_middleware(CORSMiddleware, allow_origins=CORS_ORIGINS, allow_methods=["*"], allow_headers=["*"])

# name, zone, lat, lng, base fill-rate (% per hour)
RATE = {"Market": 7.0, "Commercial": 5.5, "Hospital": 4.0, "Residential": 3.0}
RAW = [
    ("KR Market", "Market", 12.9648, 77.5775), ("Russell Market", "Market", 12.9857, 77.6044),
    ("Yeshwanthpur APMC", "Market", 13.0285, 77.5409), ("Indiranagar 100ft Rd", "Commercial", 12.9784, 77.6408),
    ("Koramangala 4th Block", "Commercial", 12.9352, 77.6245), ("MG Road", "Commercial", 12.9756, 77.6068),
    ("Whitefield (ITPL)", "Commercial", 12.9855, 77.7370), ("Electronic City Ph 1", "Commercial", 12.8456, 77.6603),
    ("Victoria Hospital", "Hospital", 12.9625, 77.5742), ("Manipal Hospital, Old Airport Rd", "Hospital", 12.9585, 77.6489),
    ("NIMHANS", "Hospital", 12.9391, 77.5963), ("Jayanagar 4th Block", "Residential", 12.9250, 77.5938),
    ("Malleshwaram 8th Cross", "Residential", 13.0035, 77.5703), ("HSR Layout Sector 2", "Residential", 12.9116, 77.6389),
    ("Basavanagudi", "Residential", 12.9422, 77.5738),
]
RAW += [(n + " (Gate 2)", z, la + 0.003, ln + 0.003) for n, z, la, ln in RAW[:11]]  # 26 bins

TRUCKS = [
    ("KA-01-G-1042", "Manjunath Gowda", 12.9790, 77.5700), ("KA-01-G-2088", "Basavaraj Hiremath", 12.9300, 77.5800),
    ("KA-03-G-4419", "Shivakumar Naik", 12.9900, 77.6300), ("KA-04-G-5521", "Lakshmi Devi", 12.9500, 77.6500),
    ("KA-05-G-7830", "Ramesh Kumar M", 13.0100, 77.5500),
]
DEPOT = (12.9716, 77.5946)
CAP_BIN, CAP_TRUCK, L_PER_KM, DIESEL, CO2_L = 240.0, 3000.0, 0.45, 94.3, 2.68
BASE_HOURLY = [20, 15, 12, 10, 10, 18, 45, 90, 130, 120, 95, 85, 80, 75, 70, 80, 100, 140, 150, 120, 80, 50, 35, 25]
G: dict = {}


def km(a, b):  # haversine x 1.3 road-winding factor
    p1, p2 = math.radians(a[0]), math.radians(b[0])
    h = math.sin((p2 - p1) / 2) ** 2 + math.cos(p1) * math.cos(p2) * math.sin(math.radians(b[1] - a[1]) / 2) ** 2
    return 2 * 6371 * math.asin(math.sqrt(h)) * 1.3


def log(kind, level, msg):
    G["alerts"].insert(0, {"t": G["clock"].strftime("%H:%M"), "kind": kind, "level": level, "msg": msg})
    del G["alerts"][60:]


def reset():
    random.seed(11)
    G.update(clock=dt.datetime(2026, 12, 20, 7, 30), playing=True, speed=1, alerts=[],
             zone_kg={z: 0.0 for z in RATE}, hourly={h: float(BASE_HOURLY[h]) if h < 7 else 0.0 for h in range(24)},
             collected=0, kg_collected=0.0, bins=[], trucks=[])
    for i, (n, z, la, ln) in enumerate(RAW):
        f = random.uniform(15, 78)
        G["bins"].append(dict(id=f"B{i+1:02d}", name=n, zone=z, lat=la, lng=ln, fill=f, shown=round(f, 1), an=None, an_until=None,
                              rate=RATE[z] * random.uniform(0.85, 1.2), rf=1.0, pri=1.5 if z == "Hospital" else 1.0,
                              asg=None, hist=[], hist_t=G["clock"]))
    for i, (p, d, la, ln) in enumerate(TRUCKS):
        G["trucks"].append(dict(id=f"T{i+1}", plate=p, driver=d, lat=la, lng=ln, depot=(la, ln), load=0.0, cap=CAP_TRUCK,
                                fuel=120.0, km=0.0, state="idle", route=[], trips=0))
    log("info", "info", "Simulation reset - shift starts 07:30 IST")


def bin_by(i):
    return next(b for b in G["bins"] if b["id"] == i)


def tick(dm):
    G["clock"] += dt.timedelta(minutes=dm)
    hr = G["clock"].hour + G["clock"].minute / 60
    rush = 8 <= hr < 11 or 17 <= hr < 21
    for b in G["bins"]:
        b["rf"] = 1.8 if rush and b["zone"] in ("Market", "Commercial") else 1.0
        if b["an"] in ("stuck", "offline") and G["clock"] >= b["an_until"]:
            log("anomaly", "info", f"{b['name']}: sensor recovered"); b["an"] = None
        d = b["rate"] * b["rf"] * dm / 60 * random.uniform(0.8, 1.2)
        b["fill"] = min(100.0, b["fill"] + d)
        G["zone_kg"][b["zone"]] += d * CAP_BIN / 100
        G["hourly"][G["clock"].hour] += d * CAP_BIN / 100
        if b["an"] == "offline": b["shown"] = None
        elif b["an"] != "stuck": b["shown"] = round(b["fill"], 1)
        if not b["an"] and random.random() < 0.0008 * dm:
            k = random.choice(["stuck", "offline", "spike"])
            if k == "spike":
                b["fill"] = min(100.0, b["fill"] + 25)
                log("anomaly", "warn", f"{b['name']}: sudden +25% spike - possible illegal dumping")
            else:
                b["an"], b["an_until"] = k, G["clock"] + dt.timedelta(minutes=random.randint(90, 180))
                if b["asg"]:  # drop false dispatch
                    t = next(t for t in G["trucks"] if t["id"] == b["asg"]); t["route"].remove(b["id"]); b["asg"] = None
                log("anomaly", "warn", f"{b['name']}: " + ("ultrasonic sensor stuck - readings frozen" if k == "stuck" else "node offline") + "; excluded from dispatch")
        if (G["clock"] - b["hist_t"]).total_seconds() >= 900:
            b["hist"] = (b["hist"] + [{"t": G["clock"].strftime("%H:%M"), "v": b["shown"]}])[-40:]; b["hist_t"] = G["clock"]
        if b["fill"] >= 80 and not b["an"] and not b["asg"] and not b.get("crit"):
            b["crit"] = True; log("critical", "crit", f"{b['name']} crossed 80% - overflow risk")
        if b["fill"] < 80: b["crit"] = False


def assign(t, b):
    b["asg"] = t["id"]; t["route"].append(b["id"]); t["state"] = "enroute"
    log("dispatch", "info", f"{t['plate']} dispatched to {b['name']}")


def auto_dispatch():
    free = [b for b in G["bins"] if b["fill"] >= 80 and not b["an"] and not b["asg"]]
    for t in G["trucks"]:
        if t["state"] != "idle" or not free: continue
        pos, load = (t["lat"], t["lng"]), 0.0
        while free and len(t["route"]) < 5:
            b = min(free, key=lambda x: km(pos, (x["lat"], x["lng"])) / x["pri"])
            kg = b["fill"] * CAP_BIN / 100
            if load + kg > t["cap"]: break
            free.remove(b); load += kg; pos = (b["lat"], b["lng"]); assign(t, b)


def move(dm):
    for t in G["trucks"]:
        budget = 0.5 * dm  # 30 km/h
        while budget > 1e-9 and t["state"] != "idle":
            if t["route"]:
                tb = bin_by(t["route"][0]); tgt = (tb["lat"], tb["lng"])
            else:
                tb, tgt = None, t["depot"]; t["state"] = "returning"
            d = km((t["lat"], t["lng"]), tgt)
            step = min(d, budget); budget -= step; t["km"] += step; t["fuel"] -= step * L_PER_KM
            if d > 1e-6 and step < d:
                f = step / d; t["lat"] += (tgt[0] - t["lat"]) * f; t["lng"] += (tgt[1] - t["lng"]) * f
                continue
            t["lat"], t["lng"] = tgt
            if tb:
                kg = tb["fill"] * CAP_BIN / 100; t["load"] += kg; G["kg_collected"] += kg; G["collected"] += 1
                tb["fill"], tb["shown"], tb["asg"] = 0.0, 0.0, None; t["route"].pop(0)
                log("pickup", "ok", f"{t['plate']} cleared {tb['name']} ({kg:.0f} kg)")
            else:
                t["state"], t["load"], t["fuel"], t["trips"] = "idle", 0.0, 120.0, t["trips"] + 1
                log("info", "info", f"{t['plate']} returned to depot and unloaded")


def eta(b):
    if b["an"] in ("stuck", "offline"): return None
    return 0 if b["fill"] >= 90 else round((90 - b["fill"]) / (b["rate"] * b["rf"]) * 60)


def status(b):
    if b["an"] in ("stuck", "offline"): return "offline"
    return "critical" if b["fill"] > 80 else "warning" if b["fill"] >= 50 else "normal"


def compare():
    def tour(bs):
        pos, d, pts = DEPOT, 0.0, [DEPOT]
        for b in bs:
            p = (b["lat"], b["lng"]); d += km(pos, p); pos = p; pts.append(p)
        return d + km(pos, DEPOT), pts + [DEPOT]
    fd, fp = tour(G["bins"])
    need = [b for b in G["bins"] if b["fill"] >= 50 and not b["an"]]
    order, pos = [], DEPOT
    while need:  # nearest-neighbour with hospital priority weighting, 3-tonne capacity split ignored for display
        b = min(need, key=lambda x: km(pos, (x["lat"], x["lng"])) / x["pri"]); need.remove(b); order.append(b); pos = (b["lat"], b["lng"])
    ad, ap = tour(order)
    fl, al = fd * L_PER_KM, ad * L_PER_KM
    return dict(fixed_km=round(fd, 1), ai_km=round(ad, 1), saved_km=round(fd - ad, 1), fixed_inr=round(fl * DIESEL),
                ai_inr=round(al * DIESEL), saved_inr=round((fl - al) * DIESEL), co2_saved=round((fl - al) * CO2_L, 1),
                fixed_stops=len(G["bins"]), ai_stops=len(order), fixed_pts=fp, ai_pts=ap)


def snapshot():
    bins = []
    for b in G["bins"]:
        s = status(b)
        bins.append(dict(id=b["id"], name=b["name"], zone=b["zone"], lat=b["lat"], lng=b["lng"], fill=b["shown"], status=s,
                         anomaly=b["an"], eta=eta(b), assigned=b["asg"], priority=b["pri"], hist=b["hist"][-24:],
                         temp=round(27 + b["fill"] / 9 + random.uniform(-.4, .4), 1),
                         odor=round(b["fill"] * 0.85 + random.uniform(-2, 2), 1) if b["an"] != "offline" else None))
    act = [b for b in bins if b["status"] != "offline"]
    cmp = compare()
    trucks = [dict(id=t["id"], plate=t["plate"], driver=t["driver"], lat=t["lat"], lng=t["lng"], state=t["state"], load_kg=round(t["load"]),
                   cap=t["cap"], load_pct=round(t["load"] / t["cap"] * 100), fuel=round(t["fuel"], 1), km=round(t["km"], 1),
                   route=[dict(id=i, name=bin_by(i)["name"]) for i in t["route"]], trips=t["trips"]) for t in G["trucks"]]
    crit = sum(1 for b in act if b["status"] == "critical")
    return dict(clock=G["clock"].strftime("%a %H:%M"), playing=G["playing"], speed=G["speed"], bins=bins, trucks=trucks,
                alerts=G["alerts"][:40], compare=cmp,
                kpi=dict(active=len(act), total=len(bins), critical=crit, en_route=sum(1 for t in trucks if t["state"] != "idle"),
                         efficiency=round(100 * (len(act) - crit) / max(1, len(act)), 1), co2=cmp["co2_saved"],
                         collected=G["collected"], kg=round(G["kg_collected"])),
                zone_kg=[dict(zone=z, kg=round(v)) for z, v in G["zone_kg"].items()],
                hourly=[dict(hour=f"{h:02d}h", kg=round(G["hourly"][h])) for h in range(24)])


async def loop():
    while True:
        await asyncio.sleep(1)
        if G["playing"]:
            try:
                for _ in range(G["speed"]):
                    tick(2); move(2); auto_dispatch()
            except Exception as e:  # never let the sim loop die silently
                print("sim error:", repr(e))


@app.get("/")
def root(): return {"service": "SwachhAI Command API", "docs": "/docs", "health": "/healthz"}


@app.get("/healthz")
def healthz(): return {"status": "ok", "bins": len(G["bins"]), "trucks": len(G["trucks"]), "playing": G["playing"]}


class Control(BaseModel):
    playing: Optional[bool] = None
    speed: Optional[int] = None
    reset: bool = False


@app.get("/api/state")
def state(): return snapshot()


@app.post("/api/control")
def control(c: Control):
    if c.reset:
        if not ALLOW_RESET: raise HTTPException(403, "Reset is disabled on this deployment")
        reset()
    if c.playing is not None: G["playing"] = c.playing
    if c.speed in (1, 2, 5): G["speed"] = c.speed
    return {"ok": True}


@app.post("/api/dispatch/{bin_id}")
def dispatch(bin_id: str):
    b = bin_by(bin_id)
    if b["an"] in ("stuck", "offline"): return {"ok": False, "reason": "Sensor anomaly - send field crew to verify, truck dispatch blocked"}
    if b["asg"]: return {"ok": False, "reason": f"Already assigned to {b['asg']}"}
    ok = [t for t in G["trucks"] if t["state"] != "returning" and t["load"] + b["fill"] * 2.4 <= t["cap"]]
    if not ok: return {"ok": False, "reason": "No truck with spare capacity"}
    assign(min(ok, key=lambda t: km((t["lat"], t["lng"]), (b["lat"], b["lng"]))), b)
    return {"ok": True}


@app.post("/api/overflow/{bin_id}")
def overflow(bin_id: str):
    b = bin_by(bin_id); b["fill"] = 100.0
    if not b["an"]: b["shown"] = 100.0
    log("critical", "crit", f"{b['name']}: overflow event forced (demo)")
    return {"ok": True}


@app.post("/api/triage")
async def triage(file: Optional[UploadFile] = File(None), sample: str = Form("")):
    data = (await file.read(MAX_UPLOAD + 1)) if file else sample.encode()
    if len(data) > MAX_UPLOAD: raise HTTPException(413, "Image too large (max 5 MB)")
    h = int(hashlib.sha256(data).hexdigest(), 16)
    sev, wt = ["Low", "Moderate", "High", "Severe"][h % 4], ["Wet", "Dry", "Mixed"][(h >> 3) % 3]
    act = {"Low": "No action - include in next scheduled round", "Moderate": "Schedule pickup within 6 hours",
           "High": "Dispatch nearest truck within 2 hours", "Severe": "Immediate dispatch + notify ward health inspector"}[sev]
    if wt == "Wet" and sev in ("High", "Severe"): act += "; prioritise wet-waste compactor (odour/vector risk)"
    return dict(severity=sev, waste_type=wt, confidence=round(0.82 + ((h >> 7) % 15) / 100, 2), action=act)
