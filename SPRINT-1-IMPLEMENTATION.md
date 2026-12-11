# Sprint 1 — Implementation notes

## Delivered in this branch

| Requirement | Implementation |
|---|---|
| Backend foundation | FastAPI application, SQLAlchemy session setup and environment configuration |
| Domain model | User roles, Station, Vehicle, Reservation and their enumerated states |
| Authentication | Registration, login, password hashing and signed bearer tokens |
| Fleet workflow | Fleet-operator-only station and vehicle creation/update |
| Vehicle browsing | Public list and detail endpoints |
| Reservation workflow | Presenter → service → repositories → SQLAlchemy persistence |
| Reservation rules | Timezone-aware periods, vehicle existence/state/condition and overlap checks |
| Customer reservation access | List and cancel only the authenticated customer's reservations |
| Persistence | PostgreSQL in Docker Compose; SQLite default for local development/tests |
| Verification | Pytest API tests and GitHub Actions test workflow |

## Reservation consistency

The reservation service locks the selected vehicle row with SELECT FOR UPDATE before checking for overlapping CONFIRMED or ACTIVE reservations. On PostgreSQL, competing requests for the same vehicle are serialized around that check-and-insert operation.

The overlap rule uses half-open time intervals: existing.start_at < requested.end_at and existing.end_at > requested.start_at. Therefore, a reservation ending exactly when another begins is allowed.

## HTTP behavior

- 201 Created: reservation created.
- 404 Not Found: requested vehicle does not exist.
- 409 Conflict: vehicle is not eligible or the time period overlaps.
- 401 Unauthorized: missing or invalid authentication.
- 403 Forbidden: authenticated user lacks the required role or ownership.

## Deliberate Sprint 1 boundaries

Charging optimization, maintenance tickets, billing, dynamic pricing, control-centre dashboards and a production frontend remain future backlog items. The current code is a testable backend increment, not a production-ready fleet platform.

## Follow-up hardening

Before production use:
- Replace the lightweight HMAC token implementation with a standards-based OAuth2/JWT solution.
- Restrict fleet-operator account provisioning to an administrator or trusted invitation process.
- Configure a strong secret key and production database credentials.
- Add Alembic migrations and database-level reservation exclusion constraints.
- Define explicit operational battery and range thresholds with the product owner.
