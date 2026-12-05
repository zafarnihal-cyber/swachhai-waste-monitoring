from fastapi import APIRouter, Depends, File, Form, HTTPException, UploadFile
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.db.session import get_db
from app.ml.anomaly import GhostCollectionDetector
from app.ml.forecaster import FillRateForecaster
from app.ml.optimizer import DynamicRouteOptimizer
from app.ml.vision import StreetWasteVisionEngine
from app.models.domain import AnomalyAlert, Bin, Truck, VisionEvent, Ward
from app.schemas.api import (
    BinOut,
    ForecastItem,
    ForecastRequest,
    GhostCheckRequest,
    GhostCheckResponse,
    RouteOptimizationResponse,
    TelemetryIngest,
    VisionInferenceOut,
)

router = APIRouter()

forecaster = FillRateForecaster()
optimizer = DynamicRouteOptimizer(fill_threshold_pct=65.0)
vision_engine = StreetWasteVisionEngine()
ghost_detector = GhostCollectionDetector()


@router.get("/health")
async def health_check():
    return {
        "status": "healthy",
        "service": "SwachhAI Command API",
        "models_loaded": {
            "lightgbm_forecaster": True,
            "ortools_cvrp_solver": True,
            "street_vision_engine": True,
            "isolation_forest_anomaly": True,
        },
    }


@router.get("/dashboard/overview")
async def get_dashboard_overview(db: AsyncSession = Depends(get_db)):
    bins = (await db.execute(select(Bin))).scalars().all()
    trucks = (await db.execute(select(Truck))).scalars().all()
    events = (await db.execute(select(VisionEvent).order_by(VisionEvent.created_at.desc()).limit(10))).scalars().all()
    alerts = (await db.execute(select(AnomalyAlert).order_by(AnomalyAlert.created_at.desc()).limit(10))).scalars().all()

    critical_bins = sum(1 for b in bins if b.current_fill_pct >= 80.0)
    avg_fill = round(sum(b.current_fill_pct for b in bins) / max(1, len(bins)), 1)

    return {
        "kpis": {
            "total_bins": len(bins),
            "critical_bins": critical_bins,
            "avg_fill_pct": avg_fill,
            "active_trucks": len(trucks),
            "open_anomalies": sum(1 for a in alerts if not a.resolved),
            "illegal_dumping_spots": sum(1 for e in events if e.event_type == "illegal_dumping"),
        },
        "bins": [BinOut.model_validate(b) for b in bins],
        "trucks": trucks,
        "vision_events": events,
        "anomaly_alerts": alerts,
    }


@router.post("/telemetry/ingest", response_model=BinOut)
async def ingest_telemetry(payload: TelemetryIngest, db: AsyncSession = Depends(get_db)):
    result = await db.execute(select(Bin).where(Bin.id == payload.bin_id))
    bin_obj = result.scalar_one_or_none()
    if not bin_obj:
        raise HTTPException(status_code=404, detail=f"Bin {payload.bin_id} not found")

    ward = (await db.execute(select(Ward).where(Ward.id == bin_obj.ward_id))).scalar_one_or_none()
    wards_map = {ward.id: ward} if ward else {}

    bin_obj.current_fill_pct = payload.fill_pct
    pred_4h = forecaster.predict_bins([bin_obj], wards_map, horizon_hours=4, is_festival=payload.is_festival, is_rainy=payload.is_rainy)[0]
    pred_8h = forecaster.predict_bins([bin_obj], wards_map, horizon_hours=8, is_festival=payload.is_festival, is_rainy=payload.is_rainy)[0]

    bin_obj.predicted_4h_pct = pred_4h["predicted_fill_pct"]
    bin_obj.predicted_8h_pct = pred_8h["predicted_fill_pct"]
    bin_obj.status = "critical" if payload.fill_pct >= 80 else ("high" if payload.fill_pct >= 65 else "normal")

    await db.flush()
    await db.refresh(bin_obj)
    return bin_obj


@router.post("/ml/forecast", response_model=list[ForecastItem])
async def run_fill_forecast(req: ForecastRequest, db: AsyncSession = Depends(get_db)):
    bins = (await db.execute(select(Bin))).scalars().all()
    wards = (await db.execute(select(Ward))).scalars().all()
    wards_map = {w.id: w for w in wards}
    return forecaster.predict_bins(
        bins=bins,
        wards_by_id=wards_map,
        horizon_hours=req.horizon_hours,
        is_festival=req.is_festival,
        is_rainy=req.is_rainy,
    )


@router.post("/ml/optimize-routes", response_model=RouteOptimizationResponse)
async def optimize_collection_routes(
    horizon_hours: int = 8,
    is_festival: bool = False,
    is_rainy: bool = False,
    db: AsyncSession = Depends(get_db),
):
    bins = (await db.execute(select(Bin))).scalars().all()
    trucks = (await db.execute(select(Truck))).scalars().all()
    wards = (await db.execute(select(Ward))).scalars().all()
    wards_map = {w.id: w for w in wards}

    forecasts = forecaster.predict_bins(
        bins=bins,
        wards_by_id=wards_map,
        horizon_hours=horizon_hours,
        is_festival=is_festival,
        is_rainy=is_rainy,
    )
    pred_map = {f["bin_id"]: f["predicted_fill_pct"] for f in forecasts}
    return optimizer.solve(bins=bins, trucks=trucks, predictions_map=pred_map)


@router.post("/ml/vision/analyze", response_model=VisionInferenceOut)
async def analyze_street_frame(
    file: UploadFile = File(...),
    ward_id: str = Form("WARD-01"),
    location_label: str = Form("Ward Street Camera Feed"),
    context_hint: str = Form("street_cctv"),
    db: AsyncSession = Depends(get_db),
):
    raw = await file.read()
    if not raw:
        raise HTTPException(status_code=400, detail="Empty image upload")

    result = vision_engine.analyze_image_bytes(raw, context_hint=context_hint)
    if result["overflow_detected"] or result["illegal_dumping_detected"]:
        event = VisionEvent(
            event_type=result["event_type"],
            ward_id=ward_id,
            location_label=location_label,
            lat=12.9950,
            lng=77.5545,
            confidence=result["confidence"],
            wet_waste_pct=result["wet_waste_pct"],
            dry_waste_pct=result["dry_waste_pct"],
            hazardous_pct=result["hazardous_pct"],
            verified=True,
        )
        db.add(event)
    return result


@router.post("/ml/anomaly/ghost-check", response_model=GhostCheckResponse)
async def check_ghost_collection(payload: GhostCheckRequest, db: AsyncSession = Depends(get_db)):
    verdict = ghost_detector.evaluate_pickup(
        dwell_seconds=payload.dwell_seconds,
        avg_speed_kmh=payload.avg_speed_kmh,
        distance_to_bin_m=payload.distance_to_bin_m,
        pre_fill=payload.pre_pickup_fill_pct,
        post_fill=payload.post_pickup_fill_pct,
    )
    if verdict["is_anomaly"]:
        alert = AnomalyAlert(
            truck_id=payload.truck_id,
            bin_id=payload.bin_id,
            anomaly_type=verdict["anomaly_type"],
            severity="high",
            risk_score=verdict["anomaly_score"],
            details=verdict["verdict"],
        )
        db.add(alert)
    return verdict
