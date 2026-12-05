from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from app.models.domain import AnomalyAlert, Bin, Truck, VisionEvent, Ward


async def seed_initial_data(db: AsyncSession):
    existing = (await db.execute(select(Ward))).scalars().first()
    if existing:
        return

    wards = [
        Ward(id="WARD-01", name="Rajajinagar", city="Bengaluru", population_density=24500, commercial_index=0.78),
        Ward(id="WARD-02", name="Malleshwaram", city="Bengaluru", population_density=22100, commercial_index=0.84),
        Ward(id="WARD-03", name="Indiranagar", city="Bengaluru", population_density=19800, commercial_index=0.89),
        Ward(id="WARD-04", name="Koramangala", city="Bengaluru", population_density=21400, commercial_index=0.86),
    ]
    db.add_all(wards)

    bins = [
        Bin(id="BIN-101", ward_id="WARD-01", name="Rajajinagar 1st Block Market", zone_type="market", current_fill_pct=86.0, predicted_4h_pct=94.0, predicted_8h_pct=99.0, status="critical", priority_weight=1.6, lat=12.9982, lng=77.5530),
        Bin(id="BIN-102", ward_id="WARD-01", name="ESI Hospital Junction", zone_type="hospital", current_fill_pct=74.0, predicted_4h_pct=84.0, predicted_8h_pct=92.0, status="high", priority_weight=1.8, lat=12.9876, lng=77.5512),
        Bin(id="BIN-103", ward_id="WARD-01", name="Navrang Circle Metro", zone_type="transit", current_fill_pct=52.0, predicted_4h_pct=64.0, predicted_8h_pct=76.0, status="normal", priority_weight=1.2, lat=12.9998, lng=77.5558),
        Bin(id="BIN-201", ward_id="WARD-02", name="Malleshwaram 8th Cross Bazaar", zone_type="market", current_fill_pct=91.0, predicted_4h_pct=98.0, predicted_8h_pct=100.0, status="critical", priority_weight=1.6, lat=13.0031, lng=77.5698),
        Bin(id="BIN-202", ward_id="WARD-02", name="KC General Hospital Gate", zone_type="hospital", current_fill_pct=63.0, predicted_4h_pct=75.0, predicted_8h_pct=86.0, status="high", priority_weight=1.8, lat=12.9965, lng=77.5709),
        Bin(id="BIN-203", ward_id="WARD-02", name="Sadashivanagar Residential Park", zone_type="residential", current_fill_pct=31.0, predicted_4h_pct=38.0, predicted_8h_pct=46.0, status="normal", priority_weight=1.0, lat=13.0074, lng=77.5752),
        Bin(id="BIN-301", ward_id="WARD-03", name="Indiranagar 100ft Rd Commercial", zone_type="market", current_fill_pct=79.0, predicted_4h_pct=89.0, predicted_8h_pct=96.0, status="high", priority_weight=1.5, lat=12.9784, lng=77.6408),
        Bin(id="BIN-302", ward_id="WARD-03", name="CMH Metro Station East", zone_type="transit", current_fill_pct=41.0, predicted_4h_pct=51.0, predicted_8h_pct=61.0, status="normal", priority_weight=1.2, lat=12.9789, lng=77.6382),
        Bin(id="BIN-401", ward_id="WARD-04", name="Koramangala 4th Block Food Street", zone_type="market", current_fill_pct=88.0, predicted_4h_pct=96.0, predicted_8h_pct=100.0, status="critical", priority_weight=1.6, lat=12.9352, lng=77.6245),
        Bin(id="BIN-402", ward_id="WARD-04", name="St. John's Hospital Avenue", zone_type="hospital", current_fill_pct=58.0, predicted_4h_pct=69.0, predicted_8h_pct=80.0, status="normal", priority_weight=1.8, lat=12.9298, lng=77.6201),
    ]
    db.add_all(bins)

    trucks = [
        Truck(id="TRK-01", registration_no="KA-01-MG-4412", driver_name="Ramesh Kumar", ward_id="WARD-01", capacity_kg=4000, current_load_kg=850, lat=12.9910, lng=77.5540, speed_kmh=24.0, status="en_route"),
        Truck(id="TRK-02", registration_no="KA-01-MG-7821", driver_name="Suresh Gowda", ward_id="WARD-02", capacity_kg=4000, current_load_kg=1120, lat=13.0012, lng=77.5680, speed_kmh=19.5, status="en_route"),
        Truck(id="TRK-03", registration_no="KA-03-AB-9034", driver_name="Imran Pasha", ward_id="WARD-03", capacity_kg=4500, current_load_kg=640, lat=12.9760, lng=77.6350, speed_kmh=27.0, status="en_route"),
    ]
    db.add_all(trucks)

    events = [
        VisionEvent(event_type="illegal_dumping", ward_id="WARD-01", bin_id="BIN-101", location_label="Rajajinagar 2nd Stage Corner", lat=12.9945, lng=77.5518, confidence=0.94, wet_waste_pct=48.0, dry_waste_pct=41.0, hazardous_pct=11.0, verified=True),
        VisionEvent(event_type="overflow", ward_id="WARD-02", bin_id="BIN-201", location_label="Malleshwaram 8th Cross Bazaar", lat=13.0031, lng=77.5698, confidence=0.96, wet_waste_pct=61.0, dry_waste_pct=32.0, hazardous_pct=7.0, verified=True),
        VisionEvent(event_type="segregation_alert", ward_id="WARD-04", bin_id="BIN-401", location_label="Koramangala 4th Block", lat=12.9352, lng=77.6245, confidence=0.89, wet_waste_pct=44.0, dry_waste_pct=37.0, hazardous_pct=19.0, verified=False),
    ]
    db.add_all(events)

    alerts = [
        AnomalyAlert(truck_id="TRK-02", bin_id="BIN-203", anomaly_type="ghost_collection", severity="high", risk_score=0.92, details="Truck passed BIN-203 at 28 km/h without stopping; manual 'collected' status flagged."),
    ]
    db.add_all(alerts)
    await db.commit()
