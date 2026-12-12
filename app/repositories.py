from datetime import datetime
from typing import Protocol

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models import (
    Reservation,
    ReservationStatus,
    MaintenanceRequest,
    Station,
    User,
    Vehicle,
    VehicleState,
    MaintenanceStatus,
)


class VehicleRepository(Protocol):
    def get(self, vehicle_id: str, lock: bool = False) -> Vehicle | None:
        ...

    def list(self, eligible_only: bool = False) -> list[Vehicle]:
        ...

    def add(self, vehicle: Vehicle) -> Vehicle:
        ...


class ReservationRepository(Protocol):
    def find_overlapping(
        self,
        vehicle_id: str,
        start_at: datetime,
        end_at: datetime,
    ) -> list[Reservation]:
        ...

    def add(self, reservation: Reservation) -> Reservation:
        ...

    def list_for_customer(self, customer_id: str) -> list[Reservation]:
        ...


class SqlAlchemyRepositories:
    def __init__(self, db: Session):
        self.db = db

    def get_user_by_email(self, email: str) -> User | None:
        query = select(User).where(User.email == email.lower())
        return self.db.scalar(query)

    def get_user(self, user_id: str) -> User | None:
        return self.db.get(User, user_id)

    def list_users(self) -> list[User]:
        return list(self.db.scalars(select(User).order_by(User.role, User.full_name)))

    def add_user(self, user: User) -> User:
        self.db.add(user)
        self.db.commit()
        self.db.refresh(user)
        return user

    def get_station(self, station_id: str) -> Station | None:
        return self.db.get(Station, station_id)

    def list_stations(self) -> list[Station]:
        query = select(Station).order_by(Station.name)
        return list(self.db.scalars(query))

    def add_station(self, station: Station) -> Station:
        self.db.add(station)
        self.db.commit()
        self.db.refresh(station)
        return station

    def get_vehicle(self, vehicle_id: str, lock: bool = False) -> Vehicle | None:
        query = select(Vehicle).where(Vehicle.id == vehicle_id)

        if lock:
            query = query.with_for_update()

        return self.db.scalar(query)

    def list_vehicles(self, eligible_only: bool = False) -> list[Vehicle]:
        query = select(Vehicle).order_by(Vehicle.model)

        if eligible_only:
            query = query.where(Vehicle.state == VehicleState.AVAILABLE)

        return list(self.db.scalars(query))

    def list_available_vehicles(self, start_at: datetime, end_at: datetime) -> list[Vehicle]:
        active_reservations = (ReservationStatus.CONFIRMED, ReservationStatus.ACTIVE)
        active_maintenance = (MaintenanceStatus.OPEN, MaintenanceStatus.SCHEDULED, MaintenanceStatus.IN_PROGRESS)
        # A vehicle is not available if its booking overlaps the requested period.
        conflicts = (
            select(Reservation.vehicle_id)
            .where(
                Reservation.status.in_(active_reservations),
                Reservation.start_at < end_at,
                Reservation.end_at > start_at,
            )
        )

        # Vehicles with an active maintenance request cannot be booked.
        maintenance = (
            select(MaintenanceRequest.vehicle_id)
            .where(MaintenanceRequest.status.in_(active_maintenance))
        )

        # Return only healthy vehicles at active stations, with no conflicts.
        query = (
            select(Vehicle)
            .join(Station, Vehicle.station_id == Station.id)
            .where(
                Vehicle.state == VehicleState.AVAILABLE,
                Vehicle.battery_level_percent > 0,
                Vehicle.estimated_range_km > 0,
                Station.is_active.is_(True),
                Station.status == "ACTIVE",
                ~Vehicle.id.in_(conflicts),
                ~Vehicle.id.in_(maintenance),
            )
            .order_by(Vehicle.model, Vehicle.plate_number)
        )
        return list(self.db.scalars(query))

    def add_vehicle(self, vehicle: Vehicle) -> Vehicle:
        self.db.add(vehicle)
        self.db.commit()
        self.db.refresh(vehicle)
        return vehicle

    def find_overlapping(
        self,
        vehicle_id: str,
        start_at: datetime,
        end_at: datetime,
    ) -> list[Reservation]:
        active_statuses = (
            ReservationStatus.CONFIRMED,
            ReservationStatus.ACTIVE,
        )

        query = select(Reservation).where(
            Reservation.vehicle_id == vehicle_id,
            Reservation.status.in_(active_statuses),
            Reservation.start_at < end_at,
            Reservation.end_at > start_at,
        )

        return list(self.db.scalars(query))

    def add_reservation(self, reservation: Reservation) -> Reservation:
        self.db.add(reservation)
        self.db.commit()
        self.db.refresh(reservation)
        return reservation

    def list_for_customer(self, customer_id: str) -> list[Reservation]:
        query = (
            select(Reservation)
            .where(Reservation.customer_id == customer_id)
            .order_by(Reservation.start_at.desc())
        )

        return list(self.db.scalars(query))

    def get_reservation(self, reservation_id: str) -> Reservation | None:
        return self.db.get(Reservation, reservation_id)

    def commit(self) -> None:
        self.db.commit()

    def rollback(self) -> None:
        self.db.rollback()


    def list_all_reservations(self) -> list[Reservation]:
        query = (
            select(Reservation)
            .order_by(Reservation.created_at.desc())
        )
        return list(self.db.scalars(query))

    def add_maintenance_request(self, request: MaintenanceRequest) -> MaintenanceRequest:
        self.db.add(request)
        self.db.commit()
        self.db.refresh(request)
        return request

    def list_maintenance_for_user(self, user_id: str) -> list[MaintenanceRequest]:
        query = (
            select(MaintenanceRequest)
            .where(MaintenanceRequest.reported_by_id == user_id)
            .order_by(MaintenanceRequest.created_at.desc())
        )
        return list(self.db.scalars(query))

    def list_all_maintenance(self) -> list[MaintenanceRequest]:
        query = select(MaintenanceRequest).order_by(MaintenanceRequest.created_at.desc())
        return list(self.db.scalars(query))

    def get_maintenance_request(self, request_id: str) -> MaintenanceRequest | None:
        return self.db.get(MaintenanceRequest, request_id)
