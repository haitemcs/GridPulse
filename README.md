# GridPulse

Intelligent electric-vehicle fleet, reservation and charging-management platform.

## Project architecture

The consolidated project explanation, technology choices, layered architecture, Passive View / MVP responsibilities, business rules and UML catalogue are documented in **[architect.md](architect.md)**.

The seven PlantUML source diagrams are stored in the **[UML/](UML/)** directory:

1. [Use Case](UML/use-case.puml)
2. [Class](UML/class.puml)
3. [Object](UML/object.puml)
4. [Sequence](UML/sequence.puml)
5. [State Machine](UML/state-machine.puml)
6. [Component](UML/component.puml)
7. [Deployment](UML/deployment.puml)

## Technology

- Python and FastAPI
- Pydantic
- SQLAlchemy
- PostgreSQL
- Pytest
- Docker
- PlantUML

## Run locally

```bash
python -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
uvicorn app.main:app --reload
```

API documentation: http://127.0.0.1:8000/docs

Health check: http://127.0.0.1:8000/health

## Project scope

1. Smart booking and vehicle allocation
2. Smart charging and energy scheduling
3. Incident management and preventive maintenance
4. Vehicle return, dynamic pricing and billing
5. Monitoring and decision-support reporting

## Current status

The repository contains the initial backend scaffold and a consolidated UML architecture baseline. The UML diagrams describe the intended design; they do not imply that every feature or integration has already been implemented.
