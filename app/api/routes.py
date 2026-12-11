from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.exc import IntegrityError

from app.api.deps import get_current_user, get_repositories, require_admin, require_fleet_access, require_role
from app.models import MaintenanceRequest, ReservationStatus, Station, User, UserRole
from app.presenters import ReservationPresenter
from app.repositories import SqlAlchemyRepositories
from app.schemas import (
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
from app.security import create_access_token, verify_password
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

    if user is None:
        raise HTTPException(status_code=401, detail="Incorrect email or password")

    if not verify_password(data.password, user.password_hash):
        raise HTTPException(status_code=401, detail="Incorrect email or password")

    token = create_access_token(user.id)
    return TokenResponse(access_token=token)


@router.get("/vehicles", response_model=list[VehicleResponse], tags=["Vehicles"])
def list_vehicles(
    repositories: SqlAlchemyRepositories = Depends(get_repositories)
):
    return repositories.list_vehicles()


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
    for key, value in data.model_dump(exclude_unset=True).items():
        setattr(station, key, value)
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


@router.get("/reservations/me", response_model=list[ReservationResponse], tags=["Reservations"])
def my_reservations(
    repositories: SqlAlchemyRepositories = Depends(get_repositories),
    customer: User = Depends(require_role(UserRole.CUSTOMER))
):
    return repositories.list_for_customer(customer.id)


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

    if reservation.status != ReservationStatus.CONFIRMED:
        raise HTTPException(status_code=409, detail="Reservation cannot be cancelled")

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


@router.get("/admin/reservations", response_model=list[ReservationAdminResponse], tags=["Admin"])
def admin_reservations(
    repositories: SqlAlchemyRepositories = Depends(get_repositories),
    admin: User = Depends(require_admin),
):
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
    user: User = Depends(get_current_user),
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

    repositories.commit()
    repositories.db.refresh(request)
    return maintenance_response(request)
