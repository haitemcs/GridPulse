# GridPulse

**GridPulse** is an electric-vehicle fleet and charging-station management platform. It brings vehicle management, reservations, maintenance tracking, user accounts and station locations into one web application.

The project uses a FastAPI backend, a browser-based frontend and PostgreSQL for hosted data.

## Features

### Fleet and charging stations
- Browse vehicles and charging stations.
- View vehicle battery level, estimated range and operational status.
- View charging-station locations on an interactive map.
- See station details, charger capacity, availability and charging power.
- Fleet operators and administrators can add and update vehicles and stations.

### Reservations
- Customers can check vehicle availability for a selected time period.
- Availability checks exclude vehicles that are not ready or already reserved during the requested period.
- The server checks availability again when a reservation is submitted.
- Customers can view their reservation history and cancel eligible reservations.
- Reservation statuses include confirmed, active, completed and cancelled.

### Accounts and profiles
- Register and sign in as a customer.
- Access is controlled by account roles: **Customer**, **Fleet Operator** and **Administrator**.
- Administrators can create customer and fleet-operator accounts, and activate or deactivate accounts.
- Users can view their profile, reservation history, vehicles they have used and maintenance activity.
- Customers can request deletion of their own account, subject to the application's reservation rules.

### Maintenance
- Fleet operators and administrators can submit maintenance requests for vehicles.
- Administrators can review requests, update their status and schedule maintenance.
- Active maintenance prevents a vehicle from being offered for reservations.

### Administration
- Manage user accounts.
- Review reservations and maintenance requests.
- View fleet and station information in the administration dashboard.

## Technology

| Part | Technology |
|---|---|
| Backend | Python, FastAPI |
| Frontend | HTML, CSS, JavaScript |
| Database | PostgreSQL (hosted on Neon); SQLite for a simple local setup |
| ORM | SQLAlchemy |
| Database migrations | Alembic |
| Authentication | JWT bearer tokens and PBKDF2 password hashing |
| Map | Leaflet |
| Hosting | Render |
| Tests | Pytest and HTTPX |

## Project structure

```text
GridPulse/
├── app/
│   ├── api/             # API routes and authentication dependencies
│   ├── main.py          # FastAPI application and frontend hosting
│   ├── models.py        # Database models and status values
│   ├── schemas.py       # API input and output schemas
│   ├── repositories.py  # Database queries
│   ├── services.py      # Application rules and operations
│   ├── presenters.py   # Reservation presentation logic
│   └── security.py      # Password hashing and access tokens
├── frontend/
│   ├── index.html
│   ├── css/
│   └── js/
├── migrations/          # Alembic database migrations
├── scripts/             # Admin setup, demo data and data migration scripts
├── tests/               # Automated tests
├── database/            # Database reference files
├── Dockerfile
├── docker-compose.yml
├── render.yaml
├── requirements.txt
└── README.md
```

## Run locally

### 1. Get the project

```bash
git clone https://github.com/haitemcs/GridPulse.git
cd GridPulse
```

### 2. Create and activate a virtual environment

**Linux / macOS**
```bash
python -m venv .venv
source .venv/bin/activate
```

**Windows PowerShell**
```powershell
python -m venv .venv
.venv\\Scripts\\Activate.ps1
```

### 3. Install dependencies

```bash
pip install -r requirements.txt
```

### 4. Configure environment variables

The application needs a secret key and the email address assigned to the administrator account.

**Linux / macOS**
```bash
export SECRET_KEY="replace-with-a-long-random-secret"
export GRIDPULSE_ADMIN_EMAIL="admin@example.com"
```

**Windows PowerShell**
```powershell
$env:SECRET_KEY = "replace-with-a-long-random-secret"
$env:GRIDPULSE_ADMIN_EMAIL = "admin@example.com"
```

For a local SQLite database, no `DATABASE_URL` is required. To use PostgreSQL, set `DATABASE_URL` to your database connection string.

Do not commit real passwords, database URLs or secret keys to GitHub.

### 5. Apply database migrations and start the app

```bash
alembic upgrade head
uvicorn app.main:app --reload
```

Open the application at:

- **Web application:** http://127.0.0.1:8000/
- **API documentation:** http://127.0.0.1:8000/docs
- **Health check:** http://127.0.0.1:8000/health

The FastAPI server serves the frontend and API from the same address.

## Run with Docker

Copy `.env.example` to `.env`, set the required values, then run:

```bash
docker compose up --build
```

The Compose setup runs the application with its local database. It is separate from the hosted Neon database.

## Administrator setup

Set `DATABASE_URL` to the database you want to manage and set `GRIDPULSE_ADMIN_EMAIL` to the administrator's email. Then run:

```bash
python scripts/setup_admin.py
```

Follow the prompt to set the administrator password. Keep the database connection string private.

## Demo data (optional)

After creating the administrator, you can add synthetic demonstration data:

```bash
python scripts/seed_demo_data.py
```

The seeder creates demo stations around Annaba, vehicles, customer accounts, reservations and maintenance requests. The station locations are **virtual demonstration locations**, not claims about real charging infrastructure. The script is designed to skip existing demo records when run again.

Demo customer accounts use these details:

- **Email:** `demo.customer01@gridpulse.test` through `demo.customer20@gridpulse.test`
- **Password:** `DemoPass123!`

These accounts are for demonstration only. Change or remove them before allowing real users to access the application. Never use the demo password for a real account.

## Run tests

```bash
pytest -q
```

The tests use their own test configuration. The PostgreSQL concurrency test must be run against a separate, empty PostgreSQL test database because it recreates database tables.

```bash
DATABASE_URL="postgresql+psycopg://user:password@localhost:5432/gridpulse_test" pytest tests/test_postgres_concurrency.py -v
```

That test sends simultaneous reservation requests for the same vehicle and checks that only one booking succeeds. **Do not point it at a database containing data you need to keep.**

## API overview

All protected endpoints require a bearer access token unless otherwise stated.

| Method | Endpoint | Access | Description |
|---|---|---|---|
| POST | `/auth/register` | Public | Register a customer |
| POST | `/auth/login` | Public | Sign in and receive an access token |
| GET | `/auth/me` | Signed-in user | Get the current account |
| DELETE | `/auth/me` | Customer | Request deletion of own account |
| GET | `/vehicles` | Public | List vehicles |
| GET | `/vehicles/available` | Public | Find vehicles available for a time period |
| GET | `/vehicles/{vehicle_id}` | Public | Get vehicle details |
| POST | `/vehicles` | Fleet Operator / Admin | Add a vehicle |
| PATCH | `/vehicles/{vehicle_id}` | Fleet Operator / Admin | Update a vehicle |
| GET | `/stations` | Public | List charging stations |
| POST | `/stations` | Fleet Operator / Admin | Add a station |
| PATCH | `/stations/{station_id}` | Fleet Operator / Admin | Update a station |
| POST | `/reservations` | Customer | Create a reservation |
| GET | `/reservations/me` | Signed-in user | View own reservations |
| POST | `/reservations/{reservation_id}/cancel` | Customer | Cancel an eligible reservation |
| POST | `/maintenance` | Fleet Operator / Admin | Create a maintenance request |
| GET | `/maintenance/me` | Signed-in user | View own maintenance activity |
| GET | `/admin/users` | Admin | List accounts |
| POST | `/admin/users` | Admin | Create a customer or fleet-operator account |
| PATCH | `/admin/users/{user_id}/status` | Admin | Activate or deactivate an account |
| GET | `/admin/reservations` | Admin | Review all reservations |
| GET | `/admin/maintenance` | Admin | Review all maintenance requests |
| PATCH | `/admin/maintenance/{request_id}` | Admin | Update a maintenance request |

The interactive API reference is available at `/docs` when the application is running.

## Deployment

The repository includes a `render.yaml` Blueprint for deploying the web service on **Render**.

1. Create a PostgreSQL database in **Neon**.
2. In Render, create a Blueprint and connect this repository.
3. Deploy the `main` branch.
4. Set `DATABASE_URL` to the Neon connection string.
5. Set `GRIDPULSE_ADMIN_EMAIL` to the administrator email.
6. Render generates `SECRET_KEY` from the Blueprint configuration.
7. After deployment, open the Render service URL. The frontend, API and API documentation are served from that service.

The Render start command applies Alembic migrations before starting FastAPI. For an existing database that was created before migrations were introduced, check its schema carefully before using `alembic stamp head`; stamping marks migrations as applied and does not create missing tables.

### Free-tier notes

Render free services may sleep after inactivity, and free database plans have usage limits. This deployment is intended for development and demonstration, not as a production uptime guarantee. Check the providers' current limits before using the application with real customers.

## Security notes

- Keep `SECRET_KEY`, database connection strings and administrator credentials private.
- Do not commit `.env` files or production secrets.
- Change or remove demonstration accounts before public use.
- Use a separate, disposable database for destructive database tests.
