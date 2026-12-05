from datetime import datetime
from pydantic import BaseModel, Field


class BinOut(BaseModel):
    id: str
    ward_id: str
    name: str
    zone_type: str
    capacity_liters: int
    current_fill_pct: float
    predicted_4h_pct: float
    predicted_8h_pct: float
    status: str
    priority_weight: float
    lat: float
    lng: float
    last_collected_at: datetime

    class Config:
        from_attributes = True


class TelemetryIngest(BaseModel):
    bin_id: str
    fill_pct: float = Field(..., ge=0.0, le=100.0)
    temperature_c: float = 29.0
    methane_ppm: float = 14.0
    is_festival: bool = False
    is_rainy: bool = False


class ForecastRequest(BaseModel):
    horizon_hours: int = Field(default=8, ge=1, le=48)
    is_festival: bool = False
    is_rainy: bool = False


class ForecastItem(BaseModel):
    bin_id: str
    name: str
    ward_id: str
    zone_type: str
    current_fill_pct: float
    predicted_fill_pct: float
    hours_to_overflow: float
    overflow_risk: str


class RouteStop(BaseModel):
    sequence: int
    bin_id: str
    name: str
    zone_type: str
    predicted_fill_pct: float
    estimated_load_kg: int
    lat: float
    lng: float


class TruckRoute(BaseModel):
    truck_id: str
    registration_no: str
    driver_name: str
    total_distance_km: float
    total_load_kg: int
    stops: list[RouteStop]


class RouteOptimizationResponse(BaseModel):
    algorithm: str
    bins_selected: int
    bins_skipped_low_fill: int
    static_distance_km: float
    optimized_distance_km: float
    fuel_saved_pct: float
    co2_saved_kg: float
    routes: list[TruckRoute]


class VisionInferenceOut(BaseModel):
    event_type: str
    confidence: float
    overflow_detected: bool
    illegal_dumping_detected: bool
    wet_waste_pct: float
    dry_waste_pct: float
    hazardous_pct: float
    recommended_action: str


class GhostCheckRequest(BaseModel):
    truck_id: str
    bin_id: str
    dwell_seconds: float
    avg_speed_kmh: float
    distance_to_bin_m: float
    pre_pickup_fill_pct: float
    post_pickup_fill_pct: float


class GhostCheckResponse(BaseModel):
    is_anomaly: bool
    anomaly_type: str
    anomaly_score: float
    verdict: str
