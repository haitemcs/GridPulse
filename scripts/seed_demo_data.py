import getpass
import random

from sqlalchemy import select

from app.db import SessionLocal, create_tables
from app.models import Station, User, UserRole, Vehicle, VehicleState
from app.security import hash_password


STATION_DATA = [
    ("Central Charging Hub", "Brussels City Centre"),
    ("Northside Energy Point", "Schaerbeek"),
    ("South Station Chargers", "Saint-Gilles"),
    ("European Quarter Hub", "Etterbeek"),
    ("West End Charging", "Molenbeek"),
    ("Airport Mobility Hub", "Zaventem"),
    ("University Charging Point", "Ixelles"),
    ("Canal Side Station", "Anderlecht"),
    ("Green Park Chargers", "Woluwe-Saint-Lambert"),
    ("East Gate Energy Hub", "Auderghem"),
    ("Royal Park Charging", "Brussels"),
    ("Metro Link Charging", "Jette"),
]
MODELS = [
    "Tesla Model 3", "Tesla Model Y", "Nissan Leaf",
    "Hyundai Kona Electric", "Kia EV6", "Volkswagen ID.3",
    "Volkswagen ID.4", "Renault Megane E-Tech", "BMW i4",
    "Polestar 2", "Peugeot e-208", "Fiat 500e",
]
CUSTOMERS = [
    "Alex Martin", "Sarah Johnson", "Lucas Bernard", "Emma Wilson",
    "Noah Dubois", "Mia Laurent", "Adam Thomas", "Lina Garcia",
    "Ethan Petit", "Jade Moreau", "Leo Simon", "Chloe Michel",
    "Hugo Leroy", "Ines Roux", "Ryan David", "Nora Fontaine",
    "Yanis Muller", "Eva Andre", "Tom Lefebvre", "Aya Richard",
]


def main():
    email = input("Manager email: ").strip().lower()
    password = getpass.getpass("Manager password (minimum 8 characters): ")
    if len(password) < 8:
        raise SystemExit("Password must contain at least 8 characters.")

    random.seed(42)
    create_tables()

    with SessionLocal() as db:
        manager = db.scalar(select(User).where(User.email == email))
        if manager is None:
            manager = User(
                full_name="Project Manager",
                email=email,
                password_hash=hash_password(password),
                role=UserRole.FLEET_OPERATOR,
                employee_id="GP-MANAGER-001",
            )
            db.add(manager)
        else:
            manager.password_hash = hash_password(password)
            manager.role = UserRole.FLEET_OPERATOR
            manager.employee_id = manager.employee_id or "GP-MANAGER-001"
        db.flush()

        stations = list(db.scalars(select(Station)))
        if not stations:
            for name, location in STATION_DATA:
                stations.append(Station(
                    name=name,
                    location=location,
                    is_active=random.random() > 0.12,
                ))
            db.add_all(stations)
            db.flush()

        existing_plates = set(db.scalars(select(Vehicle.plate_number)))
        for number in range(1, 101):
            plate = f"GP-DEMO-{number:04d}"
            if plate in existing_plates:
                continue
            state = random.choices(
                [VehicleState.AVAILABLE, VehicleState.IN_USE,
                 VehicleState.MAINTENANCE, VehicleState.OUT_OF_SERVICE],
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

        existing_emails = set(db.scalars(select(User.email)))
        for number, name in enumerate(CUSTOMERS, start=1):
            customer_email = f"demo.customer{number:02d}@gridpulse.test"
            if customer_email in existing_emails:
                continue
            db.add(User(
                full_name=name,
                email=customer_email,
                password_hash=hash_password("DemoPass123!"),
                role=UserRole.CUSTOMER,
                license_number=f"GP-LIC-{number:04d}",
            ))

        db.commit()
        print("Demo database seeded successfully.")
        print(f"Manager account: {email}")
        print("Manager role: FLEET_OPERATOR (current fleet-management role)")
        print(f"Stations: {len(list(db.scalars(select(Station))))}")
        print(f"Vehicles: {len(list(db.scalars(select(Vehicle))))}")
        print(f"Users: {len(list(db.scalars(select(User))))}")
        print("Demo customer password: DemoPass123!")
        print("Safe to rerun: existing demo records are skipped.")


if __name__ == "__main__":
    main()
