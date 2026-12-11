from datetime import datetime, timedelta, timezone


def register(client, role="CUSTOMER", email="customer@example.com"):
    payload = {
        "full_name": "Test User",
        "email": email,
        "password": "StrongPass123",
        "role": role,
        "license_number": "DZ-TEST-001" if role == "CUSTOMER" else None,
        "employee_id": "EMP-001" if role == "FLEET_OPERATOR" else None,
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
