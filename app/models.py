from datetime import datetime, timezone
from enum import Enum
from uuid import uuid4

from sqlalchemy import (
    Boolean,
    DateTime,
    Enum as SAEnum,
    Float,
    Integer,
    ForeignKey,
    String,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db import Base


# Account roles control which parts of the application a user can access.
class UserRole(str, Enum):
    CUSTOMER = "CUSTOMER"
    FLEET_OPERATOR = "FLEET_OPERATOR"
    ADMIN = "ADMIN"


# Current operational state of a fleet vehicle.
class VehicleState(str, Enum):
    AVAILABLE = "AVAILABLE"
    IN_USE = "IN_USE"
    MAINTENANCE = "MAINTENANCE"
    OUT_OF_SERVICE = "OUT_OF_SERVICE"


# A reservation moves through these states during its lifetime.
class ReservationStatus(str, Enum):
    CONFIRMED = "CONFIRMED"
    CANCELLED = "CANCELLED"
    ACTIVE = "ACTIVE"
    COMPLETED = "COMPLETED"


# Progress states for a maintenance report.
class MaintenanceStatus(str, Enum):
    OPEN = "OPEN"
    SCHEDULED = "SCHEDULED"
    IN_PROGRESS = "IN_PROGRESS"
    COMPLETED = "COMPLETED"
    CANCELLED = "CANCELLED"


class MaintenancePriority(str, Enum):
    LOW = "LOW"
    MEDIUM = "MEDIUM"
    HIGH = "HIGH"
    URGENT = "URGENT"


# Database table for customer, fleet operator and administrator accounts.
class User(Base):
    __tablename__ = "users"

    id: Mapped[str] = mapped_column(
        String(36),
        primary_key=True,
        default=lambda: str(uuid4()),
    )
    full_name: Mapped[str] = mapped_column(String(120), nullable=False)
    email: Mapped[str] = mapped_column(
        String(255),
        unique=True,
        index=True,
        nullable=False,
    )
    password_hash: Mapped[str] = mapped_column(String(255), nullable=False)
    role: Mapped[UserRole] = mapped_column(SAEnum(UserRole), nullable=False)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    license_number: Mapped[str | None] = mapped_column(
        String(80),
        unique=True,
        nullable=True,
    )
    employee_id: Mapped[str | None] = mapped_column(
        String(80),
        unique=True,
        nullable=True,
    )
    reservations: Mapped[list["Reservation"]] = relationship(
        back_populates="customer"
    )
    maintenance_requests: Mapped[list["MaintenanceRequest"]] = relationship(
        back_populates="reported_by"
    )


# Charging stations can be physical locations or virtual demo locations.
class Station(Base):
    __tablename__ = "stations"

    id: Mapped[str] = mapped_column(
        String(36),
        primary_key=True,
        default=lambda: str(uuid4()),
    )
    name: Mapped[str] = mapped_column(String(120), nullable=False)
    location: Mapped[str] = mapped_column(String(255), nullable=False)
    latitude: Mapped[float | None] = mapped_column(Float, nullable=True)
    longitude: Mapped[float | None] = mapped_column(Float, nullable=True)
    is_virtual: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    status: Mapped[str] = mapped_column(String(24), default="ACTIVE", nullable=False)
    charger_count: Mapped[int] = mapped_column(Integer, default=8, nullable=False)
    available_chargers: Mapped[int] = mapped_column(Integer, default=8, nullable=False)
    charging_power_kw: Mapped[float] = mapped_column(Float, default=150.0, nullable=False)
    vehicles: Mapped[list["Vehicle"]] = relationship(
        back_populates="station"
    )


# Each vehicle belongs to a charging station and is managed by a staff user.
class Vehicle(Base):
    __tablename__ = "vehicles"

    id: Mapped[str] = mapped_column(
        String(36),
        primary_key=True,
        default=lambda: str(uuid4()),
    )
    model: Mapped[str] = mapped_column(String(120), nullable=False)
    plate_number: Mapped[str] = mapped_column(
        String(40),
        unique=True,
        index=True,
        nullable=False,
    )
    battery_level_percent: Mapped[float] = mapped_column(Float, nullable=False)
    estimated_range_km: Mapped[float] = mapped_column(Float, nullable=False)
    state: Mapped[VehicleState] = mapped_column(
        SAEnum(VehicleState),
        default=VehicleState.AVAILABLE,
        nullable=False,
    )
    station_id: Mapped[str] = mapped_column(
        ForeignKey("stations.id"),
        nullable=False,
    )
    managed_by_id: Mapped[str] = mapped_column(
        ForeignKey("users.id"),
        nullable=False,
    )
    station: Mapped[Station] = relationship(back_populates="vehicles")
    reservations: Mapped[list["Reservation"]] = relationship(
        back_populates="vehicle"
    )
    maintenance_requests: Mapped[list["MaintenanceRequest"]] = relationship(
        back_populates="vehicle"
    )


# A reservation connects one customer, one vehicle and a time period.
class Reservation(Base):
    __tablename__ = "reservations"

    id: Mapped[str] = mapped_column(
        String(36),
        primary_key=True,
        default=lambda: str(uuid4()),
    )
    customer_id: Mapped[str] = mapped_column(
        ForeignKey("users.id"),
        nullable=False,
        index=True,
    )
    vehicle_id: Mapped[str] = mapped_column(
        ForeignKey("vehicles.id"),
        nullable=False,
        index=True,
    )
    start_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
    )
    end_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
    )
    status: Mapped[ReservationStatus] = mapped_column(
        SAEnum(ReservationStatus),
        default=ReservationStatus.CONFIRMED,
        nullable=False,
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        default=lambda: datetime.now(timezone.utc),
        nullable=False,
    )
    customer: Mapped[User] = relationship(back_populates="reservations")
    vehicle: Mapped[Vehicle] = relationship(back_populates="reservations")


# Maintenance reports track problems found on fleet vehicles.
class MaintenanceRequest(Base):
    __tablename__ = "maintenance_requests"

    id: Mapped[str] = mapped_column(
        String(36),
        primary_key=True,
        default=lambda: str(uuid4()),
    )
    vehicle_id: Mapped[str] = mapped_column(
        ForeignKey("vehicles.id"),
        nullable=False,
        index=True,
    )
    reported_by_id: Mapped[str] = mapped_column(
        ForeignKey("users.id"),
        nullable=False,
        index=True,
    )
    description: Mapped[str] = mapped_column(String(1000), nullable=False)
    priority: Mapped[MaintenancePriority] = mapped_column(
        SAEnum(MaintenancePriority),
        default=MaintenancePriority.MEDIUM,
        nullable=False,
    )
    status: Mapped[MaintenanceStatus] = mapped_column(
        SAEnum(MaintenanceStatus),
        default=MaintenanceStatus.OPEN,
        nullable=False,
    )
    scheduled_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True),
        nullable=True,
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        default=lambda: datetime.now(timezone.utc),
        nullable=False,
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        default=lambda: datetime.now(timezone.utc),
        onupdate=lambda: datetime.now(timezone.utc),
        nullable=False,
    )
    vehicle: Mapped[Vehicle] = relationship(back_populates="maintenance_requests")
    reported_by: Mapped[User] = relationship(back_populates="maintenance_requests")
