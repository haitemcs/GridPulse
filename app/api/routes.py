from datetime import datetime, timezone
from uuid import uuid4

from fastapi import APIRouter, Depends, HTTPException, Query, Response, status
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError

from app.api.deps import get_current_user, get_repositories, require_admin, require_fleet_access, require_role
from app.models import (
    MaintenanceRequest,
    MaintenanceStatus,
    Reservation,
    ReservationStatus,
    Station,
    User,
    UserRole,
    VehicleState,
)
from app.presenters import ReservationPresenter
from app.repositories import SqlAlchemyRepositories
from app.schemas import (
    AdminUserCreate,
    AdminUserResponse,
    AdminUserStatusUpdate,
    LoginRequest,
    MaintenanceCreate,
    MaintenanceResponse,
    MaintenanceUpdate,
    ReservationAdminResponse,
    ReservationCreate,
    ReservationResponse,
    StationCreate,
    StationResponse,
    StationUpdate,
    TokenResponse,
    UserRegister,
    UserResponse,
    VehicleCreate,
    VehicleResponse,
    VehicleUpdate,
)
from app.security import create_access_token, hash_password, verify_password
from app.services import AccountService, FleetService

router = APIRouter()


@router.post("/auth/register", response_model=UserResponse, status_code=201, tags=["Authentication"])
def register(
    data: UserRegister,
    repositories: SqlAlchemyRepositories = Depends(get_repositories)
):
    service = AccountService(repositories)
    return service.register(data)


@router.get("/auth/me", response_model=UserResponse, tags=["Authentication"])
def current_profile(user: User = Depends(get_current_user)):
    return user


@router.post("/auth/login", response_model=TokenResponse, tags=["Authentication"])
def login(
    data: LoginRequest,
    repositories: SqlAlchemyRepositories = Depends(get_repositories)
):
    email = str(data.email).lower()
    user = repositories.get_user_by_email(email)

    if user is None or not user.is_active:
        raise HTTPException(status_code=401, detail="Incorrect email or password")

    if not verify_password(data.password, user.password_hash):
        raise HTTPException(status_code=401, detail="Incorrect email or password")

    token = create_access_token(user.id)
    return TokenResponse(access_token=token)


@router.delete("/auth/me", status_code=status.HTTP_204_NO_CONTENT, tags=["Authentication"])
def delete_my_account(
    response: Response,
    customer: User = Depends(require_role(UserRole.CUSTOMER)),
    repositories: SqlAlchemyRepositories = Depends(get_repositories),
):
    now = datetime.now(timezone.utc)

    # Do not close an account while the customer is using a vehicle.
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
    active_booking = repositories.db.scalar(active_booking_query)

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
    future_bookings = repositories.db.scalars(future_bookings_query).all()
    for booking in future_bookings:
        booking.status = ReservationStatus.CANCELLED
    customer.full_name = "Deleted customer"
    customer.email = f"deleted+{customer.id}@accounts.gridpulse.invalid"
    customer.password_hash = hash_password(str(uuid4()))
    customer.license_number = None
    customer.is_active = False
    repositories.commit()
    response.status_code = status.HTTP_204_NO_CONTENT
    return response


@router.get("/vehicles", response_model=list[VehicleResponse], tags=["Vehicles"])
def list_vehicles(
    repositories: SqlAlchemyRepositories = Depends(get_repositories)
):
    return repositories.list_vehicles()


@router.get("/vehicles/available", response_model=list[VehicleResponse], tags=["Vehicles"])
def available_vehicles(
    start_at: datetime = Query(...),
    end_at: datetime = Query(...),
    repositories: SqlAlchemyRepositories = Depends(get_repositories),
):
    if start_at.tzinfo is None or end_at.tzinfo is None:
        raise HTTPException(status_code=422, detail="start_at and end_at must include a timezone")
    if start_at <= datetime.now(timezone.utc) or end_at <= start_at:
        raise HTTPException(status_code=422, detail="Choose a future period with end_at later than start_at")
    return repositories.list_available_vehicles(start_at, end_at)


@router.get("/vehicles/{vehicle_id}", response_model=VehicleResponse, tags=["Vehicles"])
def get_vehicle(
    vehicle_id: str,
    repositories: SqlAlchemyRepositories = Depends(get_repositories)
):
    vehicle = repositories.get_vehicle(vehicle_id)

    if vehicle is None:
        raise HTTPException(status_code=404, detail="Vehicle not found")

    return vehicle


@router.post("/vehicles", response_model=VehicleResponse, status_code=201, tags=["Fleet"])
def create_vehicle(
    data: VehicleCreate,
    repositories: SqlAlchemyRepositories = Depends(get_repositories),
    operator: User = Depends(require_fleet_access)
):
    service = FleetService(repositories)
    return service.create_vehicle(data, operator)


@router.patch("/vehicles/{vehicle_id}", response_model=VehicleResponse, tags=["Fleet"])
def update_vehicle(
    vehicle_id: str,
    data: VehicleUpdate,
    repositories: SqlAlchemyRepositories = Depends(get_repositories),
    operator: User = Depends(require_fleet_access)
):
    vehicle = repositories.get_vehicle(vehicle_id)

    if vehicle is None:
        raise HTTPException(status_code=404, detail="Vehicle not found")

    changes = data.model_dump(exclude_unset=True)

    if "station_id" in changes:
        station = repositories.get_station(changes["station_id"])

        if station is None:
            raise HTTPException(status_code=404, detail="Station not found")

    for key, value in changes.items():
        setattr(vehicle, key, value)

    try:
        repositories.db.commit()
        repositories.db.refresh(vehicle)
    except IntegrityError:
        repositories.rollback()
        raise HTTPException(
            status_code=409,
            detail="Vehicle update conflicts with existing data"
        )

    return vehicle


@router.get("/stations", response_model=list[StationResponse], tags=["Stations"])
def list_stations(
    repositories: SqlAlchemyRepositories = Depends(get_repositories)
):
    return repositories.list_stations()


@router.post("/stations", response_model=StationResponse, status_code=201, tags=["Fleet"])
def create_station(
    data: StationCreate,
    repositories: SqlAlchemyRepositories = Depends(get_repositories),
    operator: User = Depends(require_fleet_access)
):
    station = Station(
        name=data.name,
        location=data.location,
        latitude=data.latitude,
        longitude=data.longitude,
        is_virtual=data.is_virtual,
        status=data.status,
        charger_count=data.charger_count,
        available_chargers=data.available_chargers,
        charging_power_kw=data.charging_power_kw,
    )
    return repositories.add_station(station)


@router.patch("/stations/{station_id}", response_model=StationResponse, tags=["Fleet"])
def update_station(
    station_id: str,
    data: StationUpdate,
    repositories: SqlAlchemyRepositories = Depends(get_repositories),
    operator: User = Depends(require_fleet_access),
):
    station = repositories.get_station(station_id)
    if station is None:
        raise HTTPException(status_code=404, detail="Station not found")
    changes = data.model_dump(exclude_unset=True)
    if "charger_count" in changes and "available_chargers" not in changes:
        changes["available_chargers"] = min(station.available_chargers, changes["charger_count"])
    total_chargers = changes.get("charger_count", station.charger_count)
    available_chargers = changes.get("available_chargers", station.available_chargers)

    if available_chargers > total_chargers:
        raise HTTPException(
            status_code=422,
            detail="Available charging points cannot exceed total charging points",
        )
    for key, value in changes.items():
        setattr(station, key, value)
    if "status" in changes:
        station.is_active = station.status == "ACTIVE"
    repositories.db.commit()
    repositories.db.refresh(station)
    return station


@router.post("/reservations", response_model=ReservationResponse, status_code=201, tags=["Reservations"])
def create_reservation(
    data: ReservationCreate,
    repositories: SqlAlchemyRepositories = Depends(get_repositories),
    customer: User = Depends(require_role(UserRole.CUSTOMER))
):
    presenter = ReservationPresenter(repositories)
    return presenter.create_reservation(data, customer)


def complete_expired_reservations(repositories: SqlAlchemyRepositories) -> None:
    now = datetime.now(timezone.utc)
    expired = repositories.db.scalars(select(Reservation).where(
        Reservation.status.in_((ReservationStatus.CONFIRMED, ReservationStatus.ACTIVE)),
        Reservation.end_at <= now,
    )).all()
    if expired:
        for reservation in expired:
            reservation.status = ReservationStatus.COMPLETED
        repositories.commit()


@router.get("/reservations/me", response_model=list[ReservationResponse], tags=["Reservations"])
def my_reservations(
    repositories: SqlAlchemyRepositories = Depends(get_repositories),
    user: User = Depends(get_current_user)
):
    complete_expired_reservations(repositories)
    return repositories.list_for_customer(user.id)


@router.post("/reservations/{reservation_id}/cancel", response_model=ReservationResponse, tags=["Reservations"])
def cancel_reservation(
    reservation_id: str,
    repositories: SqlAlchemyRepositories = Depends(get_repositories),
    customer: User = Depends(require_role(UserRole.CUSTOMER))
):
    reservation = repositories.get_reservation(reservation_id)

    if reservation is None:
        raise HTTPException(status_code=404, detail="Reservation not found")

    if reservation.customer_id != customer.id:
        raise HTTPException(
            status_code=403,
            detail="You cannot cancel another customer's reservation"
        )

    reservation_start = reservation.start_at
    if reservation_start.tzinfo is None:
        reservation_start = reservation_start.replace(tzinfo=timezone.utc)
    if reservation.status != ReservationStatus.CONFIRMED or reservation_start <= datetime.now(timezone.utc):
        raise HTTPException(status_code=409, detail="Only future confirmed reservations can be cancelled")

    reservation.status = ReservationStatus.CANCELLED
    repositories.commit()
    repositories.db.refresh(reservation)

    return reservation



def maintenance_response(request: MaintenanceRequest) -> dict:
    return {
        "id": request.id,
        "vehicle_id": request.vehicle_id,
        "vehicle_model": request.vehicle.model,
        "plate_number": request.vehicle.plate_number,
        "reported_by_id": request.reported_by_id,
        "reporter_name": request.reported_by.full_name,
        "reporter_email": request.reported_by.email,
        "description": request.description,
        "priority": request.priority,
        "status": request.status,
        "scheduled_at": request.scheduled_at,
        "created_at": request.created_at,
        "updated_at": request.updated_at,
    }


@router.get("/admin/users", response_model=list[AdminUserResponse], tags=["Admin"])
def admin_list_users(
    admin: User = Depends(require_admin),
    repositories: SqlAlchemyRepositories = Depends(get_repositories),
):
    return repositories.list_users()


@router.post("/admin/users", response_model=AdminUserResponse, status_code=201, tags=["Admin"])
def admin_create_user(
    data: AdminUserCreate,
    admin: User = Depends(require_admin),
    repositories: SqlAlchemyRepositories = Depends(get_repositories),
):
    return AccountService(repositories).create_by_admin(data)


@router.patch("/admin/users/{user_id}/status", response_model=AdminUserResponse, tags=["Admin"])
def admin_update_user_status(
    user_id: str,
    data: AdminUserStatusUpdate,
    admin: User = Depends(require_admin),
    repositories: SqlAlchemyRepositories = Depends(get_repositories),
):
    user = repositories.get_user(user_id)
    if user is None:
        raise HTTPException(status_code=404, detail="Account not found")
    if user.id == admin.id or user.role == UserRole.ADMIN:
        raise HTTPException(status_code=403, detail="Administrator accounts cannot be changed here")
    user.is_active = data.is_active
    repositories.commit()
    repositories.db.refresh(user)
    return user


@router.get("/admin/reservations", response_model=list[ReservationAdminResponse], tags=["Admin"])
def admin_reservations(
    repositories: SqlAlchemyRepositories = Depends(get_repositories),
    admin: User = Depends(require_admin),
):
    complete_expired_reservations(repositories)
    records = []
    for reservation in repositories.list_all_reservations():
        records.append({
            "id": reservation.id,
            "customer_id": reservation.customer_id,
            "customer_name": reservation.customer.full_name,
            "customer_email": reservation.customer.email,
            "vehicle_id": reservation.vehicle_id,
            "vehicle_model": reservation.vehicle.model,
            "plate_number": reservation.vehicle.plate_number,
            "station_name": reservation.vehicle.station.name,
            "start_at": reservation.start_at,
            "end_at": reservation.end_at,
            "status": reservation.status,
            "created_at": reservation.created_at,
        })
    return records


@router.post("/maintenance", response_model=MaintenanceResponse, status_code=201, tags=["Maintenance"])
def create_maintenance_request(
    data: MaintenanceCreate,
    repositories: SqlAlchemyRepositories = Depends(get_repositories),
    user: User = Depends(require_fleet_access),
):
    vehicle = repositories.get_vehicle(data.vehicle_id)
    if vehicle is None:
        raise HTTPException(status_code=404, detail="Vehicle not found")

    request = MaintenanceRequest(
        vehicle_id=vehicle.id,
        reported_by_id=user.id,
        description=data.description,
        priority=data.priority,
    )
    if vehicle.state != VehicleState.OUT_OF_SERVICE:
        vehicle.state = VehicleState.MAINTENANCE
    created = repositories.add_maintenance_request(request)
    return maintenance_response(created)


@router.get("/maintenance/me", response_model=list[MaintenanceResponse], tags=["Maintenance"])
def my_maintenance_requests(
    repositories: SqlAlchemyRepositories = Depends(get_repositories),
    user: User = Depends(get_current_user),
):
    return [maintenance_response(item) for item in repositories.list_maintenance_for_user(user.id)]


@router.get("/admin/maintenance", response_model=list[MaintenanceResponse], tags=["Admin"])
def admin_maintenance_requests(
    repositories: SqlAlchemyRepositories = Depends(get_repositories),
    admin: User = Depends(require_admin),
):
    return [maintenance_response(item) for item in repositories.list_all_maintenance()]


@router.patch("/admin/maintenance/{request_id}", response_model=MaintenanceResponse, tags=["Admin"])
def update_maintenance_request(
    request_id: str,
    data: MaintenanceUpdate,
    repositories: SqlAlchemyRepositories = Depends(get_repositories),
    admin: User = Depends(require_admin),
):
    request = repositories.get_maintenance_request(request_id)
    if request is None:
        raise HTTPException(status_code=404, detail="Maintenance request not found")

    changes = data.model_dump(exclude_unset=True)
    if "scheduled_at" in changes and changes["scheduled_at"] is not None:
        if changes["scheduled_at"].tzinfo is None:
            raise HTTPException(status_code=422, detail="scheduled_at must include a timezone")

    for key, value in changes.items():
        setattr(request, key, value)
    active_statuses = (MaintenanceStatus.OPEN, MaintenanceStatus.SCHEDULED, MaintenanceStatus.IN_PROGRESS)
    # Check whether another open maintenance request still affects this vehicle.
    other_active_query = (
        select(MaintenanceRequest.id)
        .where(
            MaintenanceRequest.vehicle_id == request.vehicle_id,
            MaintenanceRequest.id != request.id,
            MaintenanceRequest.status.in_(active_statuses),
        )
        .limit(1)
    )
    other_active = repositories.db.scalar(other_active_query)
    if request.status in active_statuses and request.vehicle.state != VehicleState.OUT_OF_SERVICE:
        request.vehicle.state = VehicleState.MAINTENANCE
    elif not other_active and request.vehicle.state == VehicleState.MAINTENANCE:
        request.vehicle.state = VehicleState.AVAILABLE

    repositories.commit()
    repositories.db.refresh(request)
    return maintenance_response(request)
