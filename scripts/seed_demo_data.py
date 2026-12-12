from datetime import datetime, timedelta, timezone
import random

from sqlalchemy import select

from app.config import ADMIN_EMAIL
from app.db import SessionLocal, create_tables
from app.models import (
    MaintenancePriority,
    MaintenanceRequest,
    MaintenanceStatus,
    Reservation,
    ReservationStatus,
    Station,
    User,
    UserRole,
    Vehicle,
    VehicleState,
)
from app.security import hash_password


# Synthetic demonstration locations around Annaba, Algeria.
# All stations are virtual; these are not claims about real charging infrastructure.
STATION_DATA = [
    ("Annaba Centre Demo Hub", "Annaba Centre", 36.9000, 7.7560),
    ("Sidi Amar Demo Point", "Sidi Amar", 36.8200, 7.7370),
    ("University Demo Station", "University of Badji Mokhtar", 36.8230, 7.7360),
    ("El Bouni Demo Hub", "El Bouni", 36.8660, 7.7420),
    ("Seraidi Demo Point", "Seraidi", 36.9220, 7.6630),
    ("Ain Achir Demo Station", "Ain Achir", 36.9400, 7.7900),
    ("Rizzi Amor Demo Hub", "Rizzi Amor", 36.9060, 7.7500),
    ("Oued Kouba Demo Point", "Oued Kouba", 36.8950, 7.7700),
    ("Berrahal Demo Station", "Berrahal", 36.8020, 7.4550),
    ("Drean Demo Hub", "Drean", 36.6850, 7.7500),
    ("Kharaza Demo Point", "Kharaza", 36.8500, 7.8000),
    ("La Caroube Demo Station", "La Caroube", 36.9250, 7.7800),
]

MODELS = [
    "Tesla Model 3", "Tesla Model Y", "Nissan Leaf",
    "Hyundai Kona Electric", "Kia EV6", "Volkswagen ID.3",
    "Volkswagen ID.4", "Renault Megane E-Tech", "BMW i4",
    "Peugeot e-208", "Fiat 500e", "Dacia Spring",
]

CUSTOMERS = [
    "Alex Martin", "Sarah Johnson", "Lucas Bernard", "Emma Wilson",
    "Noah Dubois", "Mia Laurent", "Adam Thomas", "Lina Garcia",
    "Ethan Petit", "Jade Moreau", "Leo Simon", "Chloe Michel",
    "Hugo Leroy", "Ines Roux", "Ryan David", "Nora Fontaine",
    "Yanis Muller", "Eva Andre", "Tom Lefebvre", "Aya Richard",
]


def main():
    random.seed(42)
    create_tables()

    with SessionLocal() as db:
        manager = db.scalar(select(User).where(User.email == ADMIN_EMAIL))
        if manager is None or manager.role != UserRole.ADMIN:
            raise SystemExit(
                f"Administrator {ADMIN_EMAIL} was not found. "
                "Run scripts/setup_admin.py first."
            )

        stations = list(db.scalars(select(Station)))
        if not stations:
            stations = [
                Station(
                    name=name,
                    location=location,
                    latitude=latitude,
                    longitude=longitude,
                    is_virtual=True,
                    is_active=True,
                )
                for name, location, latitude, longitude in STATION_DATA
            ]
            db.add_all(stations)
            db.flush()

        existing_plates = set(db.scalars(select(Vehicle.plate_number)))
        for number in range(1, 101):
            plate = f"GP-DEMO-{number:04d}"
            if plate in existing_plates:
                continue
            state = random.choices(
                [
                    VehicleState.AVAILABLE,
                    VehicleState.IN_USE,
                    VehicleState.MAINTENANCE,
                    VehicleState.OUT_OF_SERVICE,
                ],
                weights=[65, 20, 10, 5],
                k=1,
            )[0]
            db.add(Vehicle(
                model=random.choice(MODELS),
                plate_number=plate,
                battery_level_percent=round(random.uniform(8, 100), 1),
                estimated_range_km=round(random.uniform(35, 520), 1),
                state=state,
                station_id=random.choice(stations).id,
                managed_by_id=manager.id,
            ))
        db.flush()

        customers = []
        existing_emails = set(db.scalars(select(User.email)))
        for number, name in enumerate(CUSTOMERS, start=1):
            customer_email = f"demo.customer{number:02d}@gridpulse.test"
            customer = db.scalar(select(User).where(User.email == customer_email))
            if customer is None and customer_email not in existing_emails:
                customer = User(
                    full_name=name,
                    email=customer_email,
                    password_hash=hash_password("DemoPass123!"),
                    role=UserRole.CUSTOMER,
                    license_number=f"GP-LIC-{number:04d}",
                )
                db.add(customer)
                db.flush()
            if customer is not None:
                customers.append(customer)

        vehicles = list(db.scalars(select(Vehicle).order_by(Vehicle.plate_number)))
        if not db.scalar(select(Reservation.id).limit(1)):
            available = [vehicle for vehicle in vehicles if vehicle.state == VehicleState.AVAILABLE]
            now = datetime.now(timezone.utc)
            for index, vehicle in enumerate(available[:8]):
                start = now + timedelta(days=index + 1, hours=9)
                db.add(Reservation(
                    customer_id=customers[index % len(customers)].id,
                    vehicle_id=vehicle.id,
                    start_at=start,
                    end_at=start + timedelta(hours=3),
                    status=ReservationStatus.CONFIRMED,
                ))

        if not db.scalar(select(MaintenanceRequest.id).limit(1)):
            descriptions = [
                "Battery health inspection requested.",
                "Brake system inspection required.",
                "Tyre pressure warning reported.",
                "Charging port inspection required.",
                "Unusual noise reported during operation.",
                "Routine maintenance check requested.",
            ]
            for index, vehicle in enumerate(vehicles[:len(descriptions)]):
                db.add(MaintenanceRequest(
                    vehicle_id=vehicle.id,
                    reported_by_id=customers[index % len(customers)].id,
                    description=descriptions[index],
                    priority=[
                        MaintenancePriority.MEDIUM,
                        MaintenancePriority.HIGH,
                        MaintenancePriority.LOW,
                        MaintenancePriority.URGENT,
                        MaintenancePriority.MEDIUM,
                        MaintenancePriority.LOW,
                    ][index],
                    status=[
                        MaintenanceStatus.OPEN,
                        MaintenanceStatus.SCHEDULED,
                        MaintenanceStatus.IN_PROGRESS,
                        MaintenanceStatus.OPEN,
                        MaintenanceStatus.COMPLETED,
                        MaintenanceStatus.OPEN,
                    ][index],
                ))

        db.commit()

        print("GridPulse demonstration data is ready.")
        print("All generated stations and vehicles are DEMO records.")
        print(f"Administrator: {manager.email}")
        print(f"Stations: {db.scalar(select(Station.id).count()) if False else len(list(db.scalars(select(Station))))}")
        print(f"Vehicles: {len(list(db.scalars(select(Vehicle))))}")
        print(f"Customers: {len(customers)}")
        print(f"Reservations: {len(list(db.scalars(select(Reservation))))}")
        print(f"Maintenance requests: {len(list(db.scalars(select(MaintenanceRequest))))}")
        print("Demo customer password: DemoPass123!")


if __name__ == "__main__":
    main()
