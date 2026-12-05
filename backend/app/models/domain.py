from datetime import datetime, timezone
from sqlalchemy import Boolean, DateTime, Float, ForeignKey, Integer, String, Text
from sqlalchemy.orm import Mapped, mapped_column
from app.db.session import Base


def utcnow():
    return datetime.now(timezone.utc)


class Ward(Base):
    __tablename__ = "wards"
    id: Mapped[str] = mapped_column(String(32), primary_key=True)
    name: Mapped[str] = mapped_column(String(120), nullable=False)
    city: Mapped[str] = mapped_column(String(80), default="Bengaluru")
    population_density: Mapped[int] = mapped_column(Integer, default=18000)
    commercial_index: Mapped[float] = mapped_column(Float, default=0.5)


class Bin(Base):
    __tablename__ = "bins"
    id: Mapped[str] = mapped_column(String(32), primary_key=True)
    ward_id: Mapped[str] = mapped_column(String(32), ForeignKey("wards.id"))
    name: Mapped[str] = mapped_column(String(160), nullable=False)
    zone_type: Mapped[str] = mapped_column(String(40), nullable=False)
    capacity_liters: Mapped[int] = mapped_column(Integer, default=1100)
    current_fill_pct: Mapped[float] = mapped_column(Float, default=45.0)
    predicted_4h_pct: Mapped[float] = mapped_column(Float, default=60.0)
    predicted_8h_pct: Mapped[float] = mapped_column(Float, default=75.0)
    status: Mapped[str] = mapped_column(String(32), default="normal")
    priority_weight: Mapped[float] = mapped_column(Float, default=1.0)
    lat: Mapped[float] = mapped_column(Float, nullable=False)
    lng: Mapped[float] = mapped_column(Float, nullable=False)
    last_collected_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, onupdate=utcnow)


class Truck(Base):
    __tablename__ = "trucks"
    id: Mapped[str] = mapped_column(String(32), primary_key=True)
    registration_no: Mapped[str] = mapped_column(String(32), nullable=False)
    driver_name: Mapped[str] = mapped_column(String(80), nullable=False)
    ward_id: Mapped[str] = mapped_column(String(32), ForeignKey("wards.id"))
    capacity_kg: Mapped[int] = mapped_column(Integer, default=4000)
    current_load_kg: Mapped[int] = mapped_column(Integer, default=600)
    lat: Mapped[float] = mapped_column(Float, nullable=False)
    lng: Mapped[float] = mapped_column(Float, nullable=False)
    speed_kmh: Mapped[float] = mapped_column(Float, default=22.0)
    status: Mapped[str] = mapped_column(String(32), default="en_route")


class VisionEvent(Base):
    __tablename__ = "vision_events"
    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    event_type: Mapped[str] = mapped_column(String(40), nullable=False)
    ward_id: Mapped[str] = mapped_column(String(32), ForeignKey("wards.id"))
    bin_id: Mapped[str | None] = mapped_column(String(32), nullable=True)
    location_label: Mapped[str] = mapped_column(String(160), nullable=False)
    lat: Mapped[float] = mapped_column(Float, nullable=False)
    lng: Mapped[float] = mapped_column(Float, nullable=False)
    confidence: Mapped[float] = mapped_column(Float, nullable=False)
    wet_waste_pct: Mapped[float] = mapped_column(Float, default=52.0)
    dry_waste_pct: Mapped[float] = mapped_column(Float, default=38.0)
    hazardous_pct: Mapped[float] = mapped_column(Float, default=10.0)
    verified: Mapped[bool] = mapped_column(Boolean, default=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)


class AnomalyAlert(Base):
    __tablename__ = "anomaly_alerts"
    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    truck_id: Mapped[str] = mapped_column(String(32), ForeignKey("trucks.id"))
    bin_id: Mapped[str | None] = mapped_column(String(32), nullable=True)
    anomaly_type: Mapped[str] = mapped_column(String(64), nullable=False)
    severity: Mapped[str] = mapped_column(String(20), nullable=False)
    risk_score: Mapped[float] = mapped_column(Float, nullable=False)
    details: Mapped[str] = mapped_column(Text, nullable=False)
    resolved: Mapped[bool] = mapped_column(Boolean, default=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)
