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

## Hosted PostgreSQL and server deployment

### Architecture

- **Neon** hosts the managed PostgreSQL database.
- **Render** runs the FastAPI server and serves the frontend from the same origin.
- **GitHub** stores the application source and the Render deployment blueprint.

### Deploy

1. Create a PostgreSQL project in [Neon](https://neon.com/).
2. Copy its connection string from the Neon dashboard. Keep it private.
3. In Render, create a new Blueprint and connect this GitHub repository.
4. Select branch `main`.
5. When Render requests `DATABASE_URL`, paste the Neon connection string.
6. Render generates `SECRET_KEY` automatically and deploys the service.
7. Open the Render service URL. The frontend and API are served from the same domain; `/health` is the health-check endpoint and `/docs` contains the API documentation.

The application automatically converts standard `postgres://` and `postgresql://` connection strings to the installed psycopg 3 SQLAlchemy driver. Do not commit the Neon URL, database password, or production secrets to GitHub.

### Database schema

The SQL DDL for all current tables is in `database/schema.sql`. The SQLAlchemy models in `app/models.py` are the application's runtime model definitions. On startup, SQLAlchemy creates any missing tables. The SQL file is for inspecting or manually creating the schema in an empty database; do not run it after the tables already exist.

### Move existing local SQLite data to Neon

If your local `gridpulse.db` contains demo users, vehicles, stations, reservations, or maintenance requests, migrate it before using the hosted app:

```powershell
cd E:\\GridPulse
git pull origin feature/sprint-1-backend
.venv\\Scripts\\Activate.ps1

# Ensure the latest local SQLite schema is created and updated.
Remove-Item Env:DATABASE_URL -ErrorAction SilentlyContinue
python -c "from app.db import create_tables; create_tables()"

# Set the Neon connection string and copy the local records.
$env:SOURCE_DATABASE_URL = "sqlite:///./gridpulse.db"
$env:DATABASE_URL = "PASTE_YOUR_NEON_CONNECTION_STRING"
python scripts/migrate_sqlite_to_postgres.py
```

The migration script refuses to copy into a PostgreSQL database that already contains rows, so use a new empty Neon database. It copies all current application tables in foreign-key order and reports the row counts. Keep the local SQLite file as a backup until you verify the hosted data.

### Create the administrator in the hosted database

After deployment, set your hosted Neon URL as `DATABASE_URL` in your local PowerShell session, then run the admin setup script once:

```powershell
$env:DATABASE_URL = "PASTE_YOUR_NEON_CONNECTION_STRING"
python scripts/setup_admin.py
```

Enter the password in the hidden prompt. This creates or promotes the administrator in the hosted database. The setup script only writes the administrator password hash; it does not need the Render signing secret. Keep the database URL private and do not commit it. Do not run the script again unless you intend to reset the administrator password.

### Populate the hosted dashboard with demonstration data

The Neon database starts empty. After creating the administrator, run the demo seeder once from the project folder:

```powershell
$env:DATABASE_URL = "YOUR_NEON_CONNECTION_STRING"
python scripts/seed_demo_data.py
```

The script uses the existing administrator account and creates clearly labelled synthetic demonstration records: 12 virtual stations around Annaba, 100 vehicles, 20 demo customers, sample reservations, and maintenance requests. It is safe to rerun; it skips existing demo records. These are not real vehicles or real charging stations.

Demo customer login:
- Email: `demo.customer01@gridpulse.test` through `demo.customer20@gridpulse.test`
- Password: `DemoPass123!`

Change or remove these demo accounts before exposing the project to real customers.

### Local Docker PostgreSQL

Copy `.env.example` to `.env`, set a strong local `SECRET_KEY`, and run:

```powershell
docker compose up --build
```

The local Compose database is separate from the hosted Neon database.

### Free-tier limitations

Render's free web service can spin down after inactivity. Neon's free database can scale to zero and has monthly compute and storage limits. This setup is suitable for a student demonstration, not a production uptime guarantee. Review current provider limits before using it for real customers.
