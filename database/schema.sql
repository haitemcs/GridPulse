-- GridPulse PostgreSQL schema
-- Source of truth for application fields: app/models.py.
-- SQLAlchemy also creates these tables automatically at application startup.

CREATE TYPE userrole AS ENUM ('CUSTOMER', 'FLEET_OPERATOR', 'ADMIN');
CREATE TYPE vehiclestate AS ENUM ('AVAILABLE', 'IN_USE', 'MAINTENANCE', 'OUT_OF_SERVICE');
CREATE TYPE reservationstatus AS ENUM ('CONFIRMED', 'CANCELLED', 'ACTIVE', 'COMPLETED');
CREATE TYPE maintenancestatus AS ENUM ('OPEN', 'SCHEDULED', 'IN_PROGRESS', 'COMPLETED', 'CANCELLED');
CREATE TYPE maintenancepriority AS ENUM ('LOW', 'MEDIUM', 'HIGH', 'URGENT');

CREATE TABLE users (
    id VARCHAR(36) PRIMARY KEY,
    full_name VARCHAR(120) NOT NULL,
    email VARCHAR(255) NOT NULL,
    password_hash VARCHAR(255) NOT NULL,
    role userrole NOT NULL,
    license_number VARCHAR(80) UNIQUE,
    employee_id VARCHAR(80) UNIQUE
);
CREATE UNIQUE INDEX ix_users_email ON users (email);

CREATE TABLE stations (
    id VARCHAR(36) PRIMARY KEY,
    name VARCHAR(120) NOT NULL,
    location VARCHAR(255) NOT NULL,
    latitude DOUBLE PRECISION,
    longitude DOUBLE PRECISION,
    is_virtual BOOLEAN NOT NULL DEFAULT TRUE,
    is_active BOOLEAN NOT NULL DEFAULT TRUE,
    status VARCHAR(24) NOT NULL DEFAULT 'ACTIVE',
    charger_count INTEGER NOT NULL DEFAULT 8 CHECK (charger_count >= 0),
    available_chargers INTEGER NOT NULL DEFAULT 8 CHECK (available_chargers >= 0 AND available_chargers <= charger_count),
    charging_power_kw DOUBLE PRECISION NOT NULL DEFAULT 150 CHECK (charging_power_kw > 0)
);

CREATE TABLE vehicles (
    id VARCHAR(36) PRIMARY KEY,
    model VARCHAR(120) NOT NULL,
    plate_number VARCHAR(40) NOT NULL,
    battery_level_percent DOUBLE PRECISION NOT NULL,
    estimated_range_km DOUBLE PRECISION NOT NULL,
    state vehiclestate NOT NULL,
    station_id VARCHAR(36) NOT NULL REFERENCES stations(id),
    managed_by_id VARCHAR(36) NOT NULL REFERENCES users(id)
);
CREATE UNIQUE INDEX ix_vehicles_plate_number ON vehicles (plate_number);

CREATE TABLE reservations (
    id VARCHAR(36) PRIMARY KEY,
    customer_id VARCHAR(36) NOT NULL REFERENCES users(id),
    vehicle_id VARCHAR(36) NOT NULL REFERENCES vehicles(id),
    start_at TIMESTAMP WITH TIME ZONE NOT NULL,
    end_at TIMESTAMP WITH TIME ZONE NOT NULL,
    status reservationstatus NOT NULL,
    created_at TIMESTAMP WITH TIME ZONE NOT NULL
);
CREATE INDEX ix_reservations_customer_id ON reservations (customer_id);
CREATE INDEX ix_reservations_vehicle_id ON reservations (vehicle_id);

CREATE TABLE maintenance_requests (
    id VARCHAR(36) PRIMARY KEY,
    vehicle_id VARCHAR(36) NOT NULL REFERENCES vehicles(id),
    reported_by_id VARCHAR(36) NOT NULL REFERENCES users(id),
    description VARCHAR(1000) NOT NULL,
    priority maintenancepriority NOT NULL,
    status maintenancestatus NOT NULL,
    scheduled_at TIMESTAMP WITH TIME ZONE,
    created_at TIMESTAMP WITH TIME ZONE NOT NULL,
    updated_at TIMESTAMP WITH TIME ZONE NOT NULL
);
CREATE INDEX ix_maintenance_requests_vehicle_id ON maintenance_requests (vehicle_id);
CREATE INDEX ix_maintenance_requests_reported_by_id ON maintenance_requests (reported_by_id);
