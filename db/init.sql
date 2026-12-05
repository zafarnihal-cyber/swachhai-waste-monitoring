CREATE EXTENSION IF NOT EXISTS postgis;
CREATE EXTENSION IF NOT EXISTS timescaledb;

CREATE TABLE IF NOT EXISTS wards (
    id VARCHAR(32) PRIMARY KEY,
    name VARCHAR(120) NOT NULL,
    city VARCHAR(80) NOT NULL DEFAULT 'Bengaluru',
    population_density INT NOT NULL DEFAULT 18000,
    commercial_index DOUBLE PRECISION NOT NULL DEFAULT 0.5
);

CREATE TABLE IF NOT EXISTS bins (
    id VARCHAR(32) PRIMARY KEY,
    ward_id VARCHAR(32) REFERENCES wards(id),
    name VARCHAR(160) NOT NULL,
    zone_type VARCHAR(40) NOT NULL,
    capacity_liters INT NOT NULL DEFAULT 1100,
    current_fill_pct DOUBLE PRECISION NOT NULL DEFAULT 45.0,
    predicted_4h_pct DOUBLE PRECISION NOT NULL DEFAULT 60.0,
    predicted_8h_pct DOUBLE PRECISION NOT NULL DEFAULT 75.0,
    status VARCHAR(32) NOT NULL DEFAULT 'normal',
    priority_weight DOUBLE PRECISION NOT NULL DEFAULT 1.0,
    lat DOUBLE PRECISION NOT NULL,
    lng DOUBLE PRECISION NOT NULL,
    geom GEOMETRY(Point, 4326),
    last_collected_at TIMESTAMPTZ DEFAULT NOW(),
    updated_at TIMESTAMPTZ DEFAULT NOW()
);

CREATE TABLE IF NOT EXISTS bin_telemetry (
    recorded_at TIMESTAMPTZ NOT NULL,
    bin_id VARCHAR(32) NOT NULL,
    fill_pct DOUBLE PRECISION NOT NULL,
    temperature_c DOUBLE PRECISION DEFAULT 28.0,
    methane_ppm DOUBLE PRECISION DEFAULT 12.0,
    source VARCHAR(32) DEFAULT 'sensor_vision_fusion'
);

SELECT create_hypertable('bin_telemetry', 'recorded_at', if_not_exists => TRUE);
