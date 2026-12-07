# GridPulse — Project and UML Architecture

## 1. Project overview

GridPulse is an intelligent electric-vehicle fleet and charging-management platform. It helps an operator manage a fleet of electric vehicles, stations, reservations, charging activity, maintenance incidents and operational information.

The system has four main actor groups:

- **Customer:** searches for vehicles, views vehicle details, creates and manages reservations, and returns a vehicle.
- **Fleet operator / control-centre operator:** manages fleet vehicles and stations, monitors operational activity and handles incidents.
- **Maintenance technician:** receives maintenance tickets, diagnoses faults and performs repairs.
- **Energy manager:** monitors energy consumption and configures charging schedules and priorities.

The first implementation increment focuses on the customer and fleet-operator workflow: vehicle browsing, vehicle/station management and reservations. Smart charging, maintenance workflows, billing and advanced monitoring are later capabilities.

## 2. Main business workflow

A customer requests a reservation. GridPulse authenticates the customer, validates the request, checks the vehicle and its operational state, checks for overlapping reservations, and stores the reservation if all rules are satisfied.

```text
Customer
   |
   | request a vehicle
   v
FastAPI (HTTP API / View)
   |
   v
Reservation Presenter
   |
   v
Reservation Service
   |             |
   |             +--> Vehicle Repository
   |             |
   |             +--> Reservation Repository
   v
PostgreSQL
   |
   v
201 Created / an appropriate error response
```

A reservation is not confirmed merely because the request has valid syntax. The business rules must also pass.

## 3. Technology choices

| Concern | Choice | Responsibility |
|---|---|---|
| Programming language | Python | Backend implementation |
| HTTP framework | FastAPI | Exposes REST endpoints and receives HTTP requests |
| Data validation | Pydantic | Validates and serializes request/response data |
| Relational database | PostgreSQL | Persists users, vehicles, stations and reservations |
| ORM | SQLAlchemy | Maps Python objects to relational database operations |
| Automated tests | Pytest | Runs unit and integration tests |
| Containers | Docker | Runs the backend and database in reproducible environments |
| UML source | PlantUML | Stores diagrams as text that can be rendered |

FastAPI is the HTTP framework. Pydantic validates data structures. SQLAlchemy performs database mapping and queries. PostgreSQL stores the data. These tools have different responsibilities.

## 4. Architecture: layered design and Passive View / MVP

GridPulse uses a layered backend architecture and applies the **Model–View–Presenter (MVP)** separation in the presentation boundary.

### Layered architecture

```text
+--------------------------------------+
| Presentation                         |
| FastAPI routes (View) + Presenters   |
+-------------------+------------------+
                    |
+-------------------v------------------+
| Application                         |
| Use cases and application services  |
+-------------------+------------------+
                    |
+-------------------v------------------+
| Domain                              |
| Entities, value objects, rules      |
| and repository interfaces           |
+-------------------+------------------+
                    |
          interfaces / ports
                    |
+-------------------v------------------+
| Infrastructure                      |
| SQLAlchemy repositories, PostgreSQL |
| authentication and external adapters|
+--------------------------------------+
```

### MVP responsibilities

- **View:** FastAPI route handlers and HTTP schemas. They receive HTTP input, call the Presenter and return an HTTP response. They should remain thin.
- **Presenter:** coordinates the requested use case, calls the application service and prepares a response suitable for the View.
- **Model:** domain entities and business rules. It represents the business and should not depend on FastAPI.

The **Reservation Presenter** and **Reservation Service** are not the same thing. The Presenter coordinates and formats the use-case result; the Service enforces business rules such as availability, vehicle eligibility and date conflicts.

### Example request flow

1. The customer sends `POST /reservations`.
2. FastAPI receives the HTTP request.
3. Pydantic validates the request's structure and data types.
4. The Presenter calls the Reservation Service.
5. The Service applies business rules and requests data through repository interfaces.
6. Repository implementations use SQLAlchemy to communicate with PostgreSQL.
7. The Presenter prepares the result and FastAPI returns the HTTP response.

## 5. Domain concepts and important distinctions

### Station

A **Station** is a physical fleet location or depot where vehicles are parked and may be charged. It has an identifier, a name and a location. A station can contain many vehicles; each vehicle is assigned to one station at a time in this initial model.

### Vehicle state versus reservation status

These represent two different things:

- **VehicleState** describes the operational condition of the physical vehicle: `AVAILABLE`, `IN_USE`, `MAINTENANCE` or `OUT_OF_SERVICE`.
- **ReservationStatus** describes the booking: `CONFIRMED`, `CANCELLED`, `ACTIVE` or `COMPLETED`.

They are not the same state machine. A vehicle may be physically `AVAILABLE` today while having a `CONFIRMED` reservation for tomorrow. The reservation service checks the requested time period separately.

### Enumerations and database storage

An enumeration is a predefined set of allowed values. It is not automatically a separate entity/table.

For example, `Vehicle.state` and `Reservation.status` are attributes whose values come from enumerations. They can be stored as constrained text values or PostgreSQL enum types. A separate lookup table is also possible if the design needs configurable values, but it is not required for this model.

### Reservation cardinality

- One customer can create zero or many reservations.
- Each reservation belongs to exactly one customer.
- One vehicle can appear in zero or many reservations over time.
- Each reservation is for exactly one vehicle.
- A vehicle must not have overlapping active/confirmed reservations.

### HTTP response codes

| Code | Meaning | Example |
|---|---|---|
| 200 | OK | A read or update operation succeeded |
| 201 | Created | A reservation was created |
| 400 | Bad Request | Request data or parameters are invalid |
| 401 | Unauthorized | The user is not authenticated |
| 403 | Forbidden | The authenticated user lacks permission |
| 404 | Not Found | The requested vehicle does not exist |
| 409 | Conflict | The vehicle is already booked for that period |
| 500 | Internal Server Error | An unexpected server-side failure occurred |

A successful creation normally returns **201 Created**. A conflict with another reservation is better represented by **409 Conflict** than by a generic 400 response.

## 6. UML diagram catalogue

The `UML/` folder contains seven PlantUML source files.

| File | Diagram | Question answered |
|---|---|---|
| `use-case.puml` | Use Case | Who uses the system, and what can they do? |
| `class.puml` | Class | What are the main domain classes and relationships? |
| `object.puml` | Object | What does one concrete example look like at a particular moment? |
| `sequence.puml` | Sequence | Which participants exchange messages during a reservation? |
| `state-machine.puml` | State machine | Which vehicle states and transitions are allowed? |
| `component.puml` | Component | Which software components exist, and which interfaces do they provide or require? |
| `deployment.puml` | Deployment | Where do the software artifacts execute, and how do nodes communicate? |

### 6.1 Use Case Diagram

Shows external actors and the services they request from GridPulse. The system boundary separates GridPulse functionality from people or external systems. `<<include>>` means required reused behavior; `<<extend>>` means optional conditional behavior.

### 6.2 Class Diagram

Shows the static domain structure: classes, attributes, enumerations, inheritance, associations and multiplicities. It guides the design of Python domain objects and database entities, but it is not a literal copy of the database schema.

### 6.3 Object Diagram

Shows concrete instances at one point in time. For example, one customer, one reservation and one vehicle. It is a snapshot, not a blueprint.

### 6.4 Sequence Diagram

Shows interactions in time order. Time moves from top to bottom; arrows represent messages. The `alt` fragment shows alternative outcomes, such as a successful booking or a rejected request.

### 6.5 State Machine Diagram

Shows the lifecycle of one vehicle. A state is a condition; a transition is a permitted move triggered by an event. This helps prevent invalid lifecycle changes.

### 6.6 Component Diagram

Shows software modules and their dependencies. A **provided interface** is a service a component offers. A **required interface** is a service it needs from another component. The repository abstraction is a boundary between application/domain code and database-specific infrastructure.

### 6.7 Deployment Diagram

Shows runtime nodes such as a user device, a host/server and Docker containers. It also shows deployed artifacts and communication paths. It answers where the application runs, not how its internal classes are organized.

## 7. Initial reservation rules

1. Only an authenticated customer can create a reservation.
2. The end time must be later than the start time.
3. The vehicle must exist and be operational.
4. A vehicle in maintenance or out of service cannot be reserved.
5. The vehicle must meet the required range/battery conditions.
6. The vehicle must not have an overlapping confirmed or active reservation.
7. A customer may cancel only their own reservation, subject to its status and cancellation policy.
8. Only an authorized fleet operator may create or update fleet vehicles and stations.

The database transaction must protect reservation creation against concurrent requests. A simple application-level availability check alone is not sufficient when two customers submit requests at the same time.

## 8. Project scope and future modules

1. Smart booking and vehicle allocation.
2. Smart charging and energy scheduling, respecting transformer capacity and tariffs.
3. Incident management and preventive maintenance.
4. Vehicle return, dynamic pricing and billing.
5. Fleet monitoring and decision-support reporting.

The UML diagrams are an initial coherent design baseline. They should be refined when detailed requirements, OCL constraints, concurrency decisions and later sprint functionality are agreed.

## 9. GoF design patterns planned

- **Observer:** distribute telemetry changes, such as battery or charger updates, to interested components.
- **Strategy:** exchange charging-schedule or pricing algorithms without changing the code that uses them.
- **State:** encapsulate vehicle lifecycle behavior and restrict invalid transitions.

These patterns are planned design choices; they should only be considered implemented once corresponding code and tests exist.

## 10. Rendering the diagrams

The files in `UML/` are PlantUML source files. They can be rendered with a PlantUML extension, a local PlantUML installation, or the PlantUML online renderer. Keep the source files in version control so changes to the diagrams can be reviewed alongside code.
