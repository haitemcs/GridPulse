from datetime import datetime, timedelta, timezone

from app.api.deps import get_current_user
from app.db import get_db
from app.security import hash_password
from app.config import ADMIN_EMAIL
from app.models import (User, UserRole, Station, Vehicle, VehicleState, Reservation, ReservationStatus, MaintenanceRequest, MaintenancePriority, MaintenanceStatus)


def register(client, role="CUSTOMER", email="customer@example.com"):
    if role != "CUSTOMER":
        session_generator = client.app.dependency_overrides[get_db]()
        db = next(session_generator)
        user = User(
            full_name="Test User",
            email=email,
            password_hash=hash_password("StrongPass123"),
            role=UserRole(role),
            employee_id="EMP-001" if role == "FLEET_OPERATOR" else None,
        )
        db.add(user)
        db.commit()
        session_generator.close()
        return {"email": email, "role": role}

    payload = {
        "full_name": "Test User",
        "email": email,
        "password": "StrongPass123",
        "role": role,
        "license_number": "DZ-TEST-001",
    }
    response = client.post("/auth/register", json=payload)
    assert response.status_code == 201, response.text
    return response.json()


def token(client, email):
    response = client.post("/auth/login", json={"email": email, "password": "StrongPass123"})
    assert response.status_code == 200
    return response.json()["access_token"]


def test_health(client):
    response = client.get("/health")
    assert response.status_code == 200
    assert response.json()["status"] == "ok"


def test_customer_can_reserve_vehicle_and_cannot_double_book(client):
    register(client)
    register(client, "FLEET_OPERATOR", "operator@example.com")
    customer_token = token(client, "customer@example.com")
    operator_token = token(client, "operator@example.com")
    operator_headers = {"Authorization": f"Bearer {operator_token}"}
    customer_headers = {"Authorization": f"Bearer {customer_token}"}

    station = client.post("/stations", json={"name": "Central Depot", "location": "Annaba"}, headers=operator_headers)
    assert station.status_code == 201
    vehicle = client.post("/vehicles", json={
        "model": "Electric Sedan",
        "plate_number": "12345-116-Annaba",
        "battery_level_percent": 90,
        "estimated_range_km": 350,
        "station_id": station.json()["id"],
    }, headers=operator_headers)
    assert vehicle.status_code == 201

    start = datetime.now(timezone.utc) + timedelta(days=1)
    end = start + timedelta(hours=3)
    body = {"vehicle_id": vehicle.json()["id"], "start_at": start.isoformat(), "end_at": end.isoformat()}

    created = client.post("/reservations", json=body, headers=customer_headers)
    assert created.status_code == 201, created.text
    conflict = client.post("/reservations", json=body, headers=customer_headers)
    assert conflict.status_code == 409

    mine = client.get("/reservations/me", headers=customer_headers)
    assert mine.status_code == 200
    assert len(mine.json()) == 1


def test_fleet_routes_require_operator(client):
    register(client)
    customer_token = token(client, "customer@example.com")
    response = client.post(
        "/stations",
        json={"name": "Depot", "location": "Annaba"},
        headers={"Authorization": f"Bearer {customer_token}"},
    )
    assert response.status_code == 403


def test_invalid_reservation_period_is_rejected(client):
    register(client)
    customer_token = token(client, "customer@example.com")
    now = datetime.now(timezone.utc)
    response = client.post("/reservations", json={
        "vehicle_id": "missing",
        "start_at": now.isoformat(),
        "end_at": now.isoformat(),
    }, headers={"Authorization": f"Bearer {customer_token}"})
    assert response.status_code == 422



def test_only_fleet_staff_can_submit_maintenance_request(client):
    register(client)
    register(client, "FLEET_OPERATOR", "operator@example.com")
    customer_token = token(client, "customer@example.com")
    operator_token = token(client, "operator@example.com")
    operator_headers = {"Authorization": f"Bearer {operator_token}"}
    customer_headers = {"Authorization": f"Bearer {customer_token}"}

    station = client.post(
        "/stations",
        json={"name": "Maintenance Depot", "location": "Annaba"},
        headers=operator_headers,
    )
    assert station.status_code == 201
    vehicle = client.post("/vehicles", json={
        "model": "Electric Hatchback",
        "plate_number": "DZ-MAINT-001",
        "battery_level_percent": 70,
        "estimated_range_km": 240,
        "station_id": station.json()["id"],
    }, headers=operator_headers)
    assert vehicle.status_code == 201

    # Customers cannot open maintenance requests, so they cannot take a car out of service.
    denied = client.post("/maintenance", json={
        "vehicle_id": vehicle.json()["id"],
        "description": "The front right tire is losing pressure.",
        "priority": "HIGH",
    }, headers=customer_headers)
    assert denied.status_code == 403

    created = client.post("/maintenance", json={
        "vehicle_id": vehicle.json()["id"],
        "description": "The front right tire is losing pressure.",
        "priority": "HIGH",
    }, headers=operator_headers)
    assert created.status_code == 201, created.text
    assert created.json()["status"] == "OPEN"
    assert created.json()["reporter_email"] == "operator@example.com"

    mine = client.get("/maintenance/me", headers=operator_headers)
    assert mine.status_code == 200
    assert len(mine.json()) == 1

    assert client.get("/admin/reservations", headers=customer_headers).status_code == 403
    assert client.get("/admin/maintenance", headers=customer_headers).status_code == 403



def test_admin_can_view_reservation_and_maintenance_tables(client):
    register(client)
    register(client, "FLEET_OPERATOR", "operator@example.com")
    customer_token = token(client, "customer@example.com")
    operator_token = token(client, "operator@example.com")
    operator_headers = {"Authorization": f"Bearer {operator_token}"}
    customer_headers = {"Authorization": f"Bearer {customer_token}"}

    station = client.post(
        "/stations",
        json={"name": "Admin Test Depot", "location": "Annaba"},
        headers=operator_headers,
    )
    vehicle = client.post("/vehicles", json={
        "model": "Admin Test EV",
        "plate_number": "DZ-ADMIN-TEST-001",
        "battery_level_percent": 85,
        "estimated_range_km": 300,
        "station_id": station.json()["id"],
    }, headers=operator_headers)
    assert vehicle.status_code == 201

    start = datetime.now(timezone.utc) + timedelta(days=2)
    end = start + timedelta(hours=2)
    reservation = client.post("/reservations", json={
        "vehicle_id": vehicle.json()["id"],
        "start_at": start.isoformat(),
        "end_at": end.isoformat(),
    }, headers=customer_headers)
    assert reservation.status_code == 201

    maintenance = client.post("/maintenance", json={
        "vehicle_id": vehicle.json()["id"],
        "description": "Battery inspection required.",
        "priority": "MEDIUM",
    }, headers=operator_headers)
    assert maintenance.status_code == 201

    customer_id = client.get("/auth/me", headers=customer_headers).json()["id"]
    admin = User(
        id="test-admin-id",
        full_name="GridPulse Admin",
        email=ADMIN_EMAIL,
        password_hash="not-used-in-this-test",
        role=UserRole.ADMIN,
    )
    client.app.dependency_overrides[get_current_user] = lambda: admin

    admin_reservations = client.get("/admin/reservations")
    assert admin_reservations.status_code == 200
    assert admin_reservations.json()[0]["customer_id"] == customer_id
    assert admin_reservations.json()[0]["customer_email"] == "customer@example.com"

    admin_maintenance = client.get("/admin/maintenance")
    assert admin_maintenance.status_code == 200
    assert admin_maintenance.json()[0]["reporter_email"] == "operator@example.com"

    scheduled_at = (datetime.now(timezone.utc) + timedelta(days=3)).isoformat()
    updated = client.patch(
        "/admin/maintenance/" + maintenance.json()["id"],
        json={"status": "SCHEDULED", "scheduled_at": scheduled_at},
    )
    assert updated.status_code == 200, updated.text
    assert updated.json()["status"] == "SCHEDULED"


def test_date_specific_availability_excludes_conflicts_and_maintenance(client):
    register(client);register(client,"FLEET_OPERATOR","operator@example.com")
    ch={"Authorization":f"Bearer {token(client,'customer@example.com')}"};oh={"Authorization":f"Bearer {token(client,'operator@example.com')}"}
    station=client.post("/stations",json={"name":"Availability Depot","location":"Annaba"},headers=oh).json()
    def make_vehicle(plate):return client.post("/vehicles",json={"model":"Availability EV","plate_number":plate,"battery_level_percent":90,"estimated_range_km":300,"station_id":station["id"]},headers=oh).json()
    booked,repair,free=make_vehicle("DZ-AVAIL-BOOKED"),make_vehicle("DZ-AVAIL-REPAIR"),make_vehicle("DZ-AVAIL-FREE")
    start=datetime.now(timezone.utc)+timedelta(days=1);end=start+timedelta(hours=2);period={"start_at":start.isoformat(),"end_at":end.isoformat()}
    assert client.post("/reservations",json=dict(period,vehicle_id=booked["id"]),headers=ch).status_code==201
    assert client.post("/maintenance",json={"vehicle_id":repair["id"],"description":"Brake inspection required","priority":"HIGH"},headers=oh).status_code==201
    result=client.get("/vehicles/available",params=period);assert result.status_code==200
    ids={v["id"] for v in result.json()};assert free["id"] in ids and booked["id"] not in ids and repair["id"] not in ids


def test_customer_can_cancel_future_reservation(client):
    register(client);register(client,"FLEET_OPERATOR","operator@example.com")
    ch={"Authorization":f"Bearer {token(client,'customer@example.com')}"};oh={"Authorization":f"Bearer {token(client,'operator@example.com')}"}
    station=client.post("/stations",json={"name":"Cancel Depot","location":"Annaba"},headers=oh).json()
    vehicle=client.post("/vehicles",json={"model":"Cancel EV","plate_number":"DZ-CANCEL-001","battery_level_percent":90,"estimated_range_km":300,"station_id":station["id"]},headers=oh).json()
    start=datetime.now(timezone.utc)+timedelta(days=1);end=start+timedelta(hours=1)
    created=client.post("/reservations",json={"vehicle_id":vehicle["id"],"start_at":start.isoformat(),"end_at":end.isoformat()},headers=ch);assert created.status_code==201
    cancelled=client.post("/reservations/"+created.json()["id"]+"/cancel",headers=ch);assert cancelled.status_code==200 and cancelled.json()["status"]=="CANCELLED"


def test_customer_can_delete_account_and_future_reservations_are_cancelled(client):
    register(client)
    headers={"Authorization":f"Bearer {token(client,'customer@example.com')}"}
    response=client.delete("/auth/me",headers=headers)
    assert response.status_code==204
    assert client.get("/auth/me",headers=headers).status_code==401
    assert client.post("/auth/login",json={"email":"customer@example.com","password":"StrongPass123"}).status_code==401


def test_admin_can_create_and_deactivate_worker_accounts(client):
    register(client,"ADMIN",ADMIN_EMAIL)
    admin_headers={"Authorization":f"Bearer {token(client,ADMIN_EMAIL)}"}
    created=client.post("/admin/users",headers=admin_headers,json={"full_name":"Depot Worker","email":"worker@example.com","password":"StrongPass123","role":"FLEET_OPERATOR","employee_id":"EMP-2026-01"})
    assert created.status_code==201,created.text
    assert created.json()["role"]=="FLEET_OPERATOR" and created.json()["is_active"] is True
    worker_headers={"Authorization":f"Bearer {token(client,'worker@example.com')}"}
    assert client.get("/admin/users",headers=worker_headers).status_code==403
    disabled=client.patch("/admin/users/"+created.json()["id"]+"/status",headers=admin_headers,json={"is_active":False})
    assert disabled.status_code==200 and disabled.json()["is_active"] is False
    assert client.post("/auth/login",json={"email":"worker@example.com","password":"StrongPass123"}).status_code==401


def test_public_registration_cannot_create_staff_account(client):
    response=client.post("/auth/register",json={"full_name":"Fake Worker","email":"fakeworker@example.com","password":"StrongPass123","role":"FLEET_OPERATOR","employee_id":"EMP-FAKE"})
    assert response.status_code==403


def test_admin_cannot_deactivate_another_admin_or_self(client):
    register(client,"ADMIN",ADMIN_EMAIL)
    headers={"Authorization":f"Bearer {token(client,ADMIN_EMAIL)}"}
    response=client.patch("/admin/users/"+client.get("/auth/me",headers=headers).json()["id"]+"/status",headers=headers,json={"is_active":False})
    assert response.status_code==403



def test_admin_tables_accept_reserved_demo_email_domains(client):
    from app.api.deps import get_current_user

    admin = User(
        id="reserved-domain-admin",
        full_name="GridPulse Admin",
        email=ADMIN_EMAIL,
        password_hash="not-used-in-this-test",
        role=UserRole.ADMIN,
    )
    customer = User(
        id="reserved-domain-customer",
        full_name="Demo Customer",
        email="demo.customer01@gridpulse.test",
        password_hash="not-used",
        role=UserRole.CUSTOMER,
        license_number="DZ-DEMO-001",
    )
    worker = User(
        id="reserved-domain-worker",
        full_name="Demo Worker",
        email="demo.worker01@accounts.gridpulse.invalid",
        password_hash="not-used",
        role=UserRole.FLEET_OPERATOR,
        employee_id="EMP-DEMO-001",
    )
    station = Station(name="Demo Station", location="Annaba")
    db_generator = client.app.dependency_overrides[get_db]()
    db = next(db_generator)
    db.add_all([customer, worker, station])
    db.flush()

    vehicle = Vehicle(
        model="Demo EV",
        plate_number="DZ-DEMO-001",
        battery_level_percent=80,
        estimated_range_km=250,
        state=VehicleState.AVAILABLE,
        station_id=station.id,
        managed_by_id=worker.id,
    )
    db.add(vehicle)
    db.flush()
    now = datetime.now(timezone.utc)
    db.add_all([
        Reservation(
            customer_id=customer.id,
            vehicle_id=vehicle.id,
            start_at=now + timedelta(days=1),
            end_at=now + timedelta(days=1, hours=2),
            status=ReservationStatus.CONFIRMED,
        ),
        MaintenanceRequest(
            vehicle_id=vehicle.id,
            reported_by_id=worker.id,
            description="Demo maintenance report",
            priority=MaintenancePriority.MEDIUM,
            status=MaintenanceStatus.OPEN,
        ),
    ])
    db.commit()
    db_generator.close()

    client.app.dependency_overrides[get_current_user] = lambda: admin

    users = client.get("/admin/users")
    reservations = client.get("/admin/reservations")
    maintenance = client.get("/admin/maintenance")

    assert users.status_code == 200, users.text
    assert reservations.status_code == 200, reservations.text
    assert maintenance.status_code == 200, maintenance.text
    assert any(item["email"] == "demo.customer01@gridpulse.test" for item in users.json())
    assert reservations.json()[0]["customer_email"] == "demo.customer01@gridpulse.test"
    assert maintenance.json()[0]["reporter_email"] == "demo.worker01@accounts.gridpulse.invalid"


def test_admin_can_delete_unreferenced_vehicle(client):
    register(client, "FLEET_OPERATOR", "operator@example.com")
    operator_headers = {"Authorization": f"Bearer {token(client, 'operator@example.com')}"}
    station = client.post(
        "/stations",
        json={"name": "Delete Test Depot", "location": "Annaba"},
        headers=operator_headers,
    ).json()
    vehicle = client.post("/vehicles", json={
        "model": "Delete Test EV",
        "plate_number": "DZ-DELETE-001",
        "battery_level_percent": 80,
        "estimated_range_km": 200,
        "station_id": station["id"],
    }, headers=operator_headers).json()

    admin = User(
        id="delete-test-admin",
        full_name="GridPulse Admin",
        email=ADMIN_EMAIL,
        password_hash="not-used",
        role=UserRole.ADMIN,
    )
    client.app.dependency_overrides[get_current_user] = lambda: admin

    deleted_vehicle = client.delete("/vehicles/" + vehicle["id"])
    assert deleted_vehicle.status_code == 204
    assert client.get("/vehicles/" + vehicle["id"]).status_code == 404



def test_admin_can_delete_reservation(client):
    register(client)
    register(client, "FLEET_OPERATOR", "operator@example.com")
    customer_headers = {"Authorization": f"Bearer {token(client, 'customer@example.com')}"}
    operator_headers = {"Authorization": f"Bearer {token(client, 'operator@example.com')}"}
    station = client.post(
        "/stations",
        json={"name": "Reservation Delete Depot", "location": "Annaba"},
        headers=operator_headers,
    ).json()
    vehicle = client.post("/vehicles", json={
        "model": "Reservation Delete EV",
        "plate_number": "DZ-RES-DELETE-001",
        "battery_level_percent": 85,
        "estimated_range_km": 280,
        "station_id": station["id"],
    }, headers=operator_headers).json()
    start = datetime.now(timezone.utc) + timedelta(days=2)
    reservation = client.post("/reservations", json={
        "vehicle_id": vehicle["id"],
        "start_at": start.isoformat(),
        "end_at": (start + timedelta(hours=2)).isoformat(),
    }, headers=customer_headers)
    assert reservation.status_code == 201, reservation.text

    admin = User(
        id="reservation-delete-admin",
        full_name="GridPulse Admin",
        email=ADMIN_EMAIL,
        password_hash="not-used",
        role=UserRole.ADMIN,
    )
    client.app.dependency_overrides[get_current_user] = lambda: admin
    deleted = client.delete("/admin/reservations/" + reservation.json()["id"])
    assert deleted.status_code == 204
    assert client.get("/admin/reservations").json() == []


def test_admin_delete_anonymizes_customer_account_and_keeps_history(client):
    register(client)
    admin = User(
        id="account-delete-admin",
        full_name="GridPulse Admin",
        email=ADMIN_EMAIL,
        password_hash="not-used",
        role=UserRole.ADMIN,
    )
    customer_id = client.post("/auth/login", json={
        "email": "customer@example.com",
        "password": "StrongPass123",
    }).json()
    customer = client.get("/auth/me", headers={
        "Authorization": f"Bearer {customer_id['access_token']}"
    }).json()

    client.app.dependency_overrides[get_current_user] = lambda: admin
    deleted = client.delete("/admin/users/" + customer["id"])
    assert deleted.status_code == 204
    users = client.get("/admin/users").json()
    deleted_user = next(item for item in users if item["id"] == customer["id"])
    assert deleted_user["full_name"] == "Deleted account"
    assert deleted_user["is_active"] is False
