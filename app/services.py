"""Business rules for accounts, fleet and reservations.

Routes call these classes. The rules are enforced here, not in the HTTP layer.
"""
from datetime import datetime, timezone
from uuid import uuid4

from fastapi import HTTPException
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError

from app.models import (
    MaintenanceRequest,
    MaintenanceStatus,
    Reservation,
    ReservationStatus,
    User,
    UserRole,
    Vehicle,
    VehicleState,
)
from app.repositories import SqlAlchemyRepositories
from app.schemas import AdminUserCreate, ReservationCreate, UserRegister, VehicleCreate
from app.security import hash_password


class ReservationService:
    def __init__(self, repositories: SqlAlchemyRepositories):
        self.repositories = repositories

    def create(self, data: ReservationCreate, customer: User) -> Reservation:
        vehicle = self.repositories.get_vehicle(data.vehicle_id, lock=True)

        if vehicle is None:
            raise HTTPException(status_code=404, detail="Vehicle not found")

        if vehicle.state != VehicleState.AVAILABLE:
            raise HTTPException(status_code=409, detail="Vehicle is not eligible for reservation")
        if not vehicle.station.is_active or vehicle.station.status != "ACTIVE":
            raise HTTPException(status_code=409, detail="The vehicle's charging station is not active")
        # A vehicle with an unfinished maintenance request cannot be reserved.
        active_maintenance_query = (
            select(MaintenanceRequest.id)
            .where(
                MaintenanceRequest.vehicle_id == vehicle.id,
                MaintenanceRequest.status.in_(
                    (
                        MaintenanceStatus.OPEN,
                        MaintenanceStatus.SCHEDULED,
                        MaintenanceStatus.IN_PROGRESS,
                    )
                ),
            )
            .limit(1)
        )
        active_maintenance = self.repositories.db.scalar(active_maintenance_query)
        if active_maintenance:
            raise HTTPException(status_code=409, detail="Vehicle is unavailable because it has an active maintenance request")

        if vehicle.battery_level_percent <= 0 or vehicle.estimated_range_km <= 0:
            raise HTTPException(
                status_code=409,
                detail="Vehicle does not meet minimum battery/range requirements"
            )

        conflicts = self.repositories.find_overlapping(
            vehicle.id,
            data.start_at,
            data.end_at
        )

        if conflicts:
            raise HTTPException(
                status_code=409,
                detail="Vehicle already has a reservation during this period"
            )

        reservation = Reservation(
            customer_id=customer.id,
            vehicle_id=vehicle.id,
            start_at=data.start_at,
            end_at=data.end_at,
            status=ReservationStatus.CONFIRMED
        )

        try:
            return self.repositories.add_reservation(reservation)
        except IntegrityError:
            self.repositories.rollback()
            raise HTTPException(
                status_code=409,
                detail="Reservation conflicts with another request"
            )


    # Mark confirmed or active bookings whose end time has passed as COMPLETED.
    def complete_expired(self) -> None:
        now = datetime.now(timezone.utc)
        expired = self.repositories.db.scalars(select(Reservation).where(
            Reservation.status.in_((ReservationStatus.CONFIRMED, ReservationStatus.ACTIVE)),
            Reservation.end_at <= now,
        )).all()
        if expired:
            for reservation in expired:
                reservation.status = ReservationStatus.COMPLETED
            self.repositories.commit()

    # Cancel a customer's own future confirmed booking. Ownership and timing are checked here,
    # not in the route, so every caller gets the same rules.
    def cancel(self, reservation_id: str, customer: User) -> Reservation:
        reservation = self.repositories.get_reservation(reservation_id)

        if reservation is None:
            raise HTTPException(status_code=404, detail="Reservation not found")

        if reservation.customer_id != customer.id:
            raise HTTPException(
                status_code=403,
                detail="You cannot cancel another customer's reservation"
            )

        # SQLite can return naive datetimes. Treat them as UTC before comparing.
        reservation_start = reservation.start_at
        if reservation_start.tzinfo is None:
            reservation_start = reservation_start.replace(tzinfo=timezone.utc)
        if reservation.status != ReservationStatus.CONFIRMED or reservation_start <= datetime.now(timezone.utc):
            raise HTTPException(status_code=409, detail="Only future confirmed reservations can be cancelled")

        reservation.status = ReservationStatus.CANCELLED
        self.repositories.commit()
        self.repositories.db.refresh(reservation)
        return reservation


class AccountService:
    def __init__(self, repositories: SqlAlchemyRepositories):
        self.repositories = repositories

    # Close a customer account. Blocked while a booking is in progress. Future bookings are
    # cancelled, and the personal details are replaced so the record no longer identifies the person.
    def delete_customer(self, customer: User) -> None:
        now = datetime.now(timezone.utc)

        active_booking_query = (
            select(Reservation.id)
            .where(
                Reservation.customer_id == customer.id,
                Reservation.status.in_(
                    (ReservationStatus.ACTIVE, ReservationStatus.CONFIRMED)
                ),
                Reservation.start_at <= now,
                Reservation.end_at > now,
            )
            .limit(1)
        )
        active_booking = self.repositories.db.scalar(active_booking_query)

        if active_booking:
            raise HTTPException(
                status_code=409,
                detail="You cannot close your account while a reservation is currently active. Contact the fleet administrator first.",
            )

        # Cancel future bookings before anonymising the customer account.
        future_bookings_query = (
            select(Reservation)
            .where(
                Reservation.customer_id == customer.id,
                Reservation.status == ReservationStatus.CONFIRMED,
                Reservation.start_at > now,
            )
        )
        future_bookings = self.repositories.db.scalars(future_bookings_query).all()
        for booking in future_bookings:
            booking.status = ReservationStatus.CANCELLED

        # Random password hash so the old password can never be used again.
        customer.full_name = "Deleted customer"
        customer.email = f"deleted+{customer.id}@accounts.gridpulse.invalid"
        customer.password_hash = hash_password(str(uuid4()))
        customer.license_number = None
        customer.is_active = False
        self.repositories.commit()

    def create_by_admin(self, data: AdminUserCreate) -> User:
        email = str(data.email).lower()
        if self.repositories.get_user_by_email(email):
            raise HTTPException(status_code=409, detail="Email is already registered")
        # Save only the identifier that belongs to the selected account role.
        license_number = data.license_number if data.role == UserRole.CUSTOMER else None
        employee_id = (
            data.employee_id if data.role == UserRole.FLEET_OPERATOR else None
        )

        user = User(
            full_name=data.full_name.strip(),
            email=email,
            password_hash=hash_password(data.password),
            role=data.role,
            is_active=True,
            license_number=license_number,
            employee_id=employee_id,
        )
        try:
            return self.repositories.add_user(user)
        except IntegrityError:
            self.repositories.rollback()
            raise HTTPException(status_code=409, detail="Email, licence or employee ID is already in use")

    def delete_managed_account(self, user: User, admin: User) -> None:
        """Anonymize and deactivate an account while preserving linked fleet history."""
        if user.id == admin.id or user.role == UserRole.ADMIN:
            raise HTTPException(
                status_code=403,
                detail="Administrator accounts cannot be deleted here",
            )

        now = datetime.now(timezone.utc)
        active_booking = self.repositories.db.scalar(
            select(Reservation.id).where(
                Reservation.customer_id == user.id,
                Reservation.status.in_((ReservationStatus.ACTIVE, ReservationStatus.CONFIRMED)),
                Reservation.start_at <= now,
                Reservation.end_at > now,
            ).limit(1)
        )
        if active_booking:
            raise HTTPException(
                status_code=409,
                detail="This account has an active reservation and cannot be deleted yet",
            )

        future_bookings = self.repositories.db.scalars(
            select(Reservation).where(
                Reservation.customer_id == user.id,
                Reservation.status == ReservationStatus.CONFIRMED,
                Reservation.start_at > now,
            )
        ).all()
        for booking in future_bookings:
            booking.status = ReservationStatus.CANCELLED

        user.full_name = "Deleted account"
        user.email = f"deleted+{user.id}@accounts.gridpulse.invalid"
        user.password_hash = hash_password(str(uuid4()))
        user.license_number = None
        user.employee_id = None
        user.is_active = False
        self.repositories.commit()

    def register(self, data: UserRegister) -> User:
        # Public self-registration is customer-only. Staff accounts are provisioned privately.
        if data.role != UserRole.CUSTOMER:
            raise HTTPException(
                status_code=403,
                detail="Only customer accounts can be created through public registration"
            )

        if not data.license_number:
            raise HTTPException(
                status_code=422,
                detail="license_number is required for customers"
            )

        email = str(data.email).lower()

        if self.repositories.get_user_by_email(email):
            raise HTTPException(status_code=409, detail="Email is already registered")

        user = User(
            full_name=data.full_name,
            email=email,
            password_hash=hash_password(data.password),
            role=UserRole.CUSTOMER,
            license_number=data.license_number,
            employee_id=None
        )

        try:
            return self.repositories.add_user(user)
        except IntegrityError:
            self.repositories.rollback()
            raise HTTPException(
                status_code=409,
                detail="Account details are already in use"
            )


class FleetService:
    def __init__(self, repositories: SqlAlchemyRepositories):
        self.repositories = repositories

    def create_vehicle(self, data: VehicleCreate, operator: User) -> Vehicle:
        station = self.repositories.get_station(data.station_id)

        if station is None:
            raise HTTPException(status_code=404, detail="Station not found")

        vehicle = Vehicle(
            model=data.model,
            plate_number=data.plate_number,
            battery_level_percent=data.battery_level_percent,
            estimated_range_km=data.estimated_range_km,
            station_id=data.station_id,
            managed_by_id=operator.id,
            state=VehicleState.AVAILABLE
        )

        try:
            return self.repositories.add_vehicle(vehicle)
        except IntegrityError:
            self.repositories.rollback()
            raise HTTPException(
                status_code=409,
                detail="Plate number is already registered"
            )
