from datetime import datetime, timezone
from enum import Enum
from uuid import uuid4

from sqlalchemy import (
    Boolean,
    DateTime,
    Enum as SAEnum,
    Float,
    ForeignKey,
    String,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db import Base


class UserRole(str, Enum):
    CUSTOMER = "CUSTOMER"
    FLEET_OPERATOR = "FLEET_OPERATOR"
    ADMIN = "ADMIN"


class VehicleState(str, Enum):
    AVAILABLE = "AVAILABLE"
    IN_USE = "IN_USE"
    MAINTENANCE = "MAINTENANCE"
    OUT_OF_SERVICE = "OUT_OF_SERVICE"


class ReservationStatus(str, Enum):
    CONFIRMED = "CONFIRMED"
    CANCELLED = "CANCELLED"
    ACTIVE = "ACTIVE"
    COMPLETED = "COMPLETED"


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


class Station(Base):
    __tablename__ = "stations"

    id: Mapped[str] = mapped_column(
        String(36),
        primary_key=True,
        default=lambda: str(uuid4()),
    )
    name: Mapped[str] = mapped_column(String(120), nullable=False)
    location: Mapped[str] = mapped_column(String(255), nullable=False)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    vehicles: Mapped[list["Vehicle"]] = relationship(
        back_populates="station"
    )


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
