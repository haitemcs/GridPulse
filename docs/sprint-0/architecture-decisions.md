# Sprint 0 — Initial Architecture Decisions

## Context

GridPulse is an intelligent electric fleet platform covering reservations, smart charging, maintenance, billing and monitoring. The project is developed backend-first.

## Decisions

| Area | Initial decision | Reason |
|---|---|---|
| Language | Python 3.11+ | Readable object-oriented implementation and ecosystem |
| HTTP framework | FastAPI | Typed REST APIs, validation and OpenAPI documentation |
| Architecture | Layered architecture with Passive View / MVP responsibilities | Separates HTTP handling, coordination and business rules |
| Database | PostgreSQL (planned) | Relational integrity and ACID transactions |
| ORM | SQLAlchemy (planned) | Persistence abstraction |
| Testing | Pytest (planned) | Unit and integration testing |
| UML | PlantUML source, import/render as needed | Versionable diagrams alongside code |

## MVP interpretation for a backend-first system

- **View:** FastAPI route functions and HTTP schemas. They translate HTTP requests into calls and serialize Presenter output.
- **Presenter:** Coordinates a user operation, invokes application/domain services, handles the result and prepares a View-facing response.
- **Model:** Domain entities, value objects, policies and business rules. The Model must not import FastAPI.

FastAPI is not itself the Presenter. Route handlers remain thin View adapters.

## Dependency rule

Dependencies should point toward the domain:

- Presentation depends on application interfaces.
- Application coordinates domain rules and repository ports.
- Infrastructure implements repository ports and external adapters.
- Domain code must not depend on FastAPI, SQLAlchemy or PostgreSQL.

## Required GoF patterns

- **Observer:** Publish terminal and battery telemetry updates to interested components.
- **Strategy:** Select charging schedules and dynamic pricing policies.
- **State:** Enforce valid vehicle lifecycle transitions.

## Important consistency constraints

1. A vehicle must not have overlapping confirmed reservations.
2. A station's total delivered charging power must not exceed its transformer limit.
3. A vehicle must not be allocated when its estimated range is below the requested journey range.
4. A vehicle under maintenance or out of service cannot be reserved.

These constraints will be formalized in domain logic, database protections and OCL in later design work.

## Status

These are initial Sprint 0 decisions. Database integration, concurrency mechanisms, deployment topology and detailed component interfaces remain to be designed and validated.
