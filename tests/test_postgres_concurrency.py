"""Concurrency test for reservation creation on PostgreSQL.

SQLite ignores SELECT ... FOR UPDATE, and FastAPI's TestClient handles
requests one after another, so this test calls ReservationService directly
from several threads. Each thread has its own database session and all
threads start together at a barrier. It only runs when DATABASE_URL points
at PostgreSQL.

Run it with:
    DATABASE_URL=postgresql+psycopg://user:pass@localhost:5432/gp_test pytest tests/test_postgres_concurrency.py
"""
import os
import threading
from datetime import datetime, timedelta, timezone

import pytest

DATABASE_URL = os.getenv("DATABASE_URL", "")
pytestmark = pytest.mark.skipif(
    not DATABASE_URL.startswith("postgresql"),
    reason="Requires DATABASE_URL pointing at PostgreSQL",
)

ATTEMPTS = 20


def test_simultaneous_bookings_for_one_vehicle_admit_exactly_one():
    from fastapi import HTTPException
    from sqlalchemy import create_engine
    from sqlalchemy.orm import sessionmaker

    from app.db import Base, SessionLocal, engine
    from app.models import User, UserRole, Vehicle, Station
    from app.repositories import SqlAlchemyRepositories
    from app.schemas import ReservationCreate
    from app.security import hash_password
    from app.services import ReservationService

    Base.metadata.drop_all(bind=engine)
    Base.metadata.create_all(bind=engine)

    setup = SessionLocal()
    operator = User(full_name="Operator", email="op@example.com", password_hash=hash_password("StrongPass123"),
                    role=UserRole.FLEET_OPERATOR, employee_id="E-1", is_active=True)
    setup.add(operator)
    station = Station(name="Race Depot", location="Annaba", is_active=True, status="ACTIVE")
    setup.add(station)
    setup.flush()
    vehicle = Vehicle(model="Race EV", plate_number="RACE-1", battery_level_percent=90,
                      estimated_range_km=300, station_id=station.id, managed_by_id=operator.id,
                      state="AVAILABLE")
    setup.add(vehicle)
    customer_ids = []
    for i in range(ATTEMPTS):
        customer = User(full_name="Racer", email=f"racer{i}@example.com", password_hash=hash_password("StrongPass123"),
                        role=UserRole.CUSTOMER, license_number=f"LIC-{i}", is_active=True)
        setup.add(customer)
        setup.flush()
        customer_ids.append(customer.id)
    setup.commit()
    vehicle_id = vehicle.id
    setup.close()

    start = datetime.now(timezone.utc) + timedelta(days=2)
    request = ReservationCreate(vehicle_id=vehicle_id, start_at=start, end_at=start + timedelta(hours=3))

    barrier = threading.Barrier(ATTEMPTS)
    outcomes = [None] * ATTEMPTS

    # The default app pool holds 15 connections, fewer than the threads, so this test uses its
    # own engine sized for ATTEMPTS. Otherwise some threads would wait for a connection and
    # never reach the barrier.
    race_engine = create_engine(DATABASE_URL, pool_size=ATTEMPTS, max_overflow=0)
    RaceSession = sessionmaker(bind=race_engine, autoflush=False, autocommit=False)

    def attempt(index):
        db = RaceSession()
        try:
            repositories = SqlAlchemyRepositories(db)
            customer = repositories.get_user(customer_ids[index])
            barrier.wait(timeout=30)
            ReservationService(repositories).create(request, customer)
            outcomes[index] = 201
        except HTTPException as exc:
            outcomes[index] = exc.status_code
        except Exception as exc:  # record unexpected errors so the assertion shows them
            outcomes[index] = repr(exc)
        finally:
            db.close()

    threads = [threading.Thread(target=attempt, args=(i,)) for i in range(ATTEMPTS)]
    for thread in threads:
        thread.start()
    for thread in threads:
        thread.join(timeout=120)
    race_engine.dispose()

    assert outcomes.count(201) == 1, outcomes
    assert outcomes.count(409) == ATTEMPTS - 1, outcomes
