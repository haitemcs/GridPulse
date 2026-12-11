# GridPulse

Intelligent electric-vehicle fleet, reservation and charging-management platform.

## Sprint 1 implementation

This increment implements the customer reservation workflow and the fleet-operator setup needed to supply vehicles and stations.

### Architecture

The backend follows a layered **Model–View–Presenter (MVP)** / Passive View design:

- **View:** FastAPI routes receive HTTP requests and return responses.
- **Presenter:** coordinates reservation requests.
- **Application services:** enforce account, fleet and reservation rules.
- **Repositories:** isolate persistence operations behind repository contracts.
- **Infrastructure:** SQLAlchemy and PostgreSQL provide persistence.

### Implemented features

- Customer and fleet-operator registration and login.
- Signed bearer access tokens and password hashing using PBKDF2.
- Public vehicle and station browsing.
- Fleet-operator-only station and vehicle creation/update.
- Reservation creation with vehicle eligibility and overlapping-period checks.
- Customer-only reservation listing and cancellation.
- Ownership checks and role-based authorization.
- Automated API tests.
- Docker Compose setup for FastAPI and PostgreSQL.

### Run locally with Python

```bash
python -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
uvicorn app.main:app --reload
```

The default local database is SQLite. Set `DATABASE_URL` to use PostgreSQL.

### Run with Docker

```bash
docker compose up --build
```

Frontend dashboard: http://127.0.0.1:8000/  
API documentation: http://127.0.0.1:8000/docs  
Health check: http://127.0.0.1:8000/health

### Run tests

```bash
pytest -q
```

## API overview

| Method | Endpoint | Access | Purpose |
|---|---|---|---|
| POST | `/auth/register` | Public | Register a customer or fleet operator |
| POST | `/auth/login` | Public | Obtain bearer token |
| GET | `/vehicles` | Public | Browse vehicles |
| GET | `/vehicles/{id}` | Public | View vehicle details |
| POST | `/vehicles` | Fleet operator | Add a vehicle |
| PATCH | `/vehicles/{id}` | Fleet operator | Update vehicle details/state |
| GET | `/stations` | Public | Browse stations |
| POST | `/stations` | Fleet operator | Add a station |
| POST | `/reservations` | Customer | Create reservation |
| GET | `/reservations/me` | Customer | List own reservations |
| POST | `/reservations/{id}/cancel` | Customer | Cancel own confirmed reservation |

## Important scope notes

- Charging optimization, maintenance tickets, billing, control-centre dashboards and a production frontend are future backlog items, not claimed as implemented.
- The reservation service locks the vehicle row before checking overlapping reservations. This serializes competing reservation attempts for the same vehicle on PostgreSQL.
- The included HMAC bearer-token implementation is a lightweight project baseline. Configure a strong `SECRET_KEY` and replace it with a standards-based OAuth2/JWT provider before production deployment.
- Database schema creation is automatic for this student-project increment. Use Alembic migrations before evolving a production database.
