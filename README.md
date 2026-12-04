# GridPulse

Intelligent electric fleet management and charging platform.

## Current stage

**Sprint 0 — Architecture and risk analysis**

The repository starts with a backend-first foundation using Python and FastAPI. The initial implementation is intentionally small; business modules will be added incrementally during the following sprints.

## Technology

- Python 3.11+
- FastAPI and Uvicorn
- Pydantic for request/response schemas
- PostgreSQL (planned)
- SQLAlchemy (planned)
- Pytest (planned)

## Run locally

```bash
python -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
uvicorn app.main:app --reload
```

Open:
- API documentation: http://127.0.0.1:8000/docs
- Health check: http://127.0.0.1:8000/health

## Initial architecture

The backend is organized around the required Passive View / MVP separation:

- **View:** FastAPI route adapters; they receive HTTP input and return HTTP output.
- **Presenter:** Coordinates a use case and prepares a response for the View.
- **Model:** Domain entities and business rules, independent of FastAPI.

Application services coordinate use cases. Repository interfaces belong to the domain/application boundary; concrete database adapters belong to infrastructure.

See `docs/architecture/` and `docs/sprint-0/` for the initial design.

## Project scope

1. Smart booking and vehicle allocation
2. Dynamic energy management (Smart Charging)
3. Incident management and preventive maintenance
4. Return, dynamic pricing and billing
5. Monitoring and decision-support reporting

## Status

This is an initial Sprint 0 scaffold, not a complete implementation. Database persistence, authentication, business workflows, telemetry simulation and automated tests will be introduced in later increments.
