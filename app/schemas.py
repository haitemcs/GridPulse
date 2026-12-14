from datetime import datetime, timezone

from pydantic import BaseModel, ConfigDict, EmailStr, Field, model_validator

from app.models import MaintenancePriority, MaintenanceStatus, ReservationStatus, UserRole, VehicleState


# Request and response schemas define the data accepted by the API.
# Public registration is limited to customer accounts.
class UserRegister(BaseModel):
    full_name: str = Field(min_length=2, max_length=120)
    email: EmailStr
    password: str = Field(min_length=8, max_length=128)
    role: UserRole = UserRole.CUSTOMER
    license_number: str | None = None
    employee_id: str | None = None


class LoginRequest(BaseModel):
    email: EmailStr
    password: str


class TokenResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"


class UserResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    full_name: str
    email: EmailStr
    role: UserRole
    is_active: bool


class AdminUserCreate(BaseModel):
    full_name: str = Field(min_length=2, max_length=120)
    email: EmailStr
    password: str = Field(min_length=8, max_length=128)
    role: UserRole
    license_number: str | None = Field(default=None, max_length=80)
    employee_id: str | None = Field(default=None, max_length=80)

    @model_validator(mode="after")
    def validate_account_fields(self):
        if self.role == UserRole.ADMIN:
            raise ValueError("Additional administrator accounts cannot be created here")
        if self.role == UserRole.CUSTOMER and not self.license_number:
            raise ValueError("A driving licence number is required for customer accounts")
        if self.role == UserRole.FLEET_OPERATOR and not self.employee_id:
            raise ValueError("An employee ID is required for fleet operator accounts")
        return self


class AdminUserStatusUpdate(BaseModel):
    is_active: bool


class AdminUserResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: str
    full_name: str
    email: str
    role: UserRole
    employee_id: str | None
    license_number: str | None
    is_active: bool


# Station data sent by fleet staff when creating or updating a station.
class StationCreate(BaseModel):
    name: str = Field(min_length=2, max_length=120)
    location: str = Field(min_length=2, max_length=255)
    latitude: float | None = Field(default=None, ge=-90, le=90)
    longitude: float | None = Field(default=None, ge=-180, le=180)
    is_virtual: bool = True
    status: str = Field(default="ACTIVE", pattern="^(ACTIVE|MAINTENANCE|OUT_OF_SERVICE)$")
    charger_count: int = Field(default=8, ge=0, le=500)
    available_chargers: int = Field(default=8, ge=0, le=500)
    charging_power_kw: float = Field(default=150, gt=0, le=1000)

    @model_validator(mode="after")
    def validate_chargers(self):
        if self.available_chargers > self.charger_count:
            raise ValueError("available_chargers cannot exceed charger_count")
        return self


class StationUpdate(BaseModel):
    name: str | None = Field(default=None, min_length=2, max_length=120)
    location: str | None = Field(default=None, min_length=2, max_length=255)
    latitude: float | None = Field(default=None, ge=-90, le=90)
    longitude: float | None = Field(default=None, ge=-180, le=180)
    is_virtual: bool | None = None
    is_active: bool | None = None
    status: str | None = Field(default=None, pattern="^(ACTIVE|MAINTENANCE|OUT_OF_SERVICE)$")
    charger_count: int | None = Field(default=None, ge=0, le=500)
    available_chargers: int | None = Field(default=None, ge=0, le=500)
    charging_power_kw: float | None = Field(default=None, gt=0, le=1000)


class StationResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    name: str
    location: str
    latitude: float | None
    longitude: float | None
    is_virtual: bool
    is_active: bool
    status: str
    charger_count: int
    available_chargers: int
    charging_power_kw: float


# Vehicle data sent by fleet staff when adding or editing a vehicle.
class VehicleCreate(BaseModel):
    model: str = Field(min_length=2, max_length=120)
    plate_number: str = Field(min_length=2, max_length=40)
    battery_level_percent: float = Field(ge=0, le=100)
    estimated_range_km: float = Field(ge=0)
    station_id: str


class VehicleUpdate(BaseModel):
    model: str | None = Field(default=None, min_length=2, max_length=120)
    battery_level_percent: float | None = Field(default=None, ge=0, le=100)
    estimated_range_km: float | None = Field(default=None, ge=0)
    state: VehicleState | None = None
    station_id: str | None = None


class VehicleResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    model: str
    plate_number: str
    battery_level_percent: float
    estimated_range_km: float
    state: VehicleState
    station_id: str


# A customer chooses a vehicle and the period they want to reserve it.
class ReservationCreate(BaseModel):
    vehicle_id: str
    start_at: datetime
    end_at: datetime

    @model_validator(mode="after")
    def validate_period(self):
        if self.end_at <= self.start_at:
            raise ValueError("end_at must be later than start_at")

        if self.start_at.tzinfo is None or self.end_at.tzinfo is None:
            raise ValueError("start_at and end_at must include a timezone")

        if self.start_at <= datetime.now(timezone.utc):
            raise ValueError("start_at must be in the future")

        return self


class ReservationResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    customer_id: str
    vehicle_id: str
    start_at: datetime
    end_at: datetime
    status: ReservationStatus
    created_at: datetime



class ReservationAdminResponse(BaseModel):
    id: str
    customer_id: str
    customer_name: str
    customer_email: str
    vehicle_id: str
    vehicle_model: str
    plate_number: str
    station_name: str
    start_at: datetime
    end_at: datetime
    status: ReservationStatus
    created_at: datetime


# Data required when a user reports a vehicle problem.
class MaintenanceCreate(BaseModel):
    vehicle_id: str
    description: str = Field(min_length=5, max_length=1000)
    priority: MaintenancePriority = MaintenancePriority.MEDIUM


class MaintenanceUpdate(BaseModel):
    status: MaintenanceStatus | None = None
    scheduled_at: datetime | None = None


class MaintenanceResponse(BaseModel):
    id: str
    vehicle_id: str
    vehicle_model: str
    plate_number: str
    reported_by_id: str
    reporter_name: str
    reporter_email: str
    description: str
    priority: MaintenancePriority
    status: MaintenanceStatus
    scheduled_at: datetime | None
    created_at: datetime
    updated_at: datetime
