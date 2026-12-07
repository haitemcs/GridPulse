# GridPulse — Architecture

## 1. Project overview

GridPulse is an intelligent electric-vehicle fleet and charging-management platform. It helps an operator manage electric vehicles, stations, reservations, charging activity, maintenance incidents and fleet operations.

The main actors are:

- **Customer:** searches for vehicles, views details, creates and manages reservations, and returns vehicles.
- **Fleet Operator:** manages vehicles and stations and monitors fleet activity.
- **Maintenance Technician:** receives maintenance tickets, diagnoses faults and performs repairs.
- **Control Centre Operator:** monitors fleet activity, stations and incidents.
- **Energy Manager:** monitors energy consumption and manages charging schedules and priorities.

The initial implementation focuses on the **Customer and Fleet Operator workflows**. The other roles represent the wider GridPulse system.

## 2. Technology choices

| Concern | Technology | Responsibility |
|---|---|---|
| Programming language | Python | Backend implementation |
| HTTP framework | FastAPI | Receives HTTP requests and exposes API endpoints |
| Data validation | Pydantic | Validates request and response data |
| Relational database | PostgreSQL | Stores application data |
| ORM | SQLAlchemy | Maps Python objects and operations to SQL |
| Testing | Pytest | Runs automated tests |
| Containers | Docker | Runs the backend and database |
| UML | PlantUML | Defines and renders UML diagrams |

## 3. Main business workflow

A customer requests a vehicle reservation. GridPulse authenticates the customer, validates the request, checks the vehicle's condition and availability, checks for conflicting reservations, and saves the reservation if all rules pass.

```text
Customer
   |
   | POST /reservations
   v
FastAPI (View)
   |
   v
Reservation Presenter
   |
   v
Reservation Service
   |                  |
   |                  +--> Vehicle Repository
   |                  |
   |                  +--> Reservation Repository
   v
PostgreSQL
   |
   v
201 Created / appropriate error response
```

## 4. Architecture: layered design and Passive View / MVP

GridPulse uses a layered backend architecture and the **Model–View–Presenter (MVP)** pattern, with a Passive View approach.

### MVP responsibilities

- **View:** FastAPI route handlers receive HTTP input and return HTTP responses. The View stays thin and does not contain business rules.
- **Presenter:** coordinates the use case, calls the application service and prepares the result for the View.
- **Model:** contains domain entities and business rules. It should not depend on FastAPI.

The **Reservation Presenter** and **Reservation Service** have different jobs: the Presenter coordinates the request and response; the Service enforces rules such as vehicle eligibility, availability and reservation conflicts.

### Layered request flow

```text
+--------------------------------------+
| Presentation                         |
| FastAPI routes (Passive View)        |
| Presenters                           |
+-------------------+------------------+
                    |
+-------------------v------------------+
| Application                         |
| Use cases and application services  |
+-------------------+------------------+
                    |
+-------------------v------------------+
| Domain                              |
| Entities and business rules         |
| Repository interfaces               |
+-------------------+------------------+
                    |
+-------------------v------------------+
| Infrastructure                      |
| SQLAlchemy repositories              |
| PostgreSQL and external adapters     |
+--------------------------------------+
```

### Example reservation request

1. The customer sends `POST /reservations`.
2. FastAPI receives the request.
3. Pydantic validates its structure and data types.
4. The Presenter calls the Reservation Service.
5. The Service applies business rules and uses repository interfaces.
6. SQLAlchemy repository implementations communicate with PostgreSQL.
7. The Presenter prepares the result and FastAPI returns the HTTP response.

## 5. Initial reservation rules

1. Only an authenticated customer can create a reservation.
2. The end time must be later than the start time.
3. The vehicle must exist and be operational.
4. A vehicle in maintenance or out of service cannot be reserved.
5. The vehicle must meet the required battery and range conditions.
6. The vehicle must not have an overlapping confirmed or active reservation.
7. A customer may cancel only their own eligible reservation.
8. Only an authorized fleet operator may create or update vehicles and stations.

Reservation creation must be protected by a database transaction so concurrent requests cannot both successfully reserve the same vehicle for overlapping periods.

## 6. UML diagrams

The following diagrams are embedded in this document. Each image is rendered from PlantUML source; the matching editable `.puml` file is linked below each diagram.

### Use Case Diagram

![Use Case Diagram](<https://www.plantuml.com/plantuml/svg/RLN1RjmW4BtxAqPxpqgzHj4grRPD3uqIPQFS9tZMfik22tYZgEg_Tp3O67jFXZVFy63U3FVEe_NzMLMAZXwy0IkRraCjBGalZQxSIUeEBPwXGt72XWx-Kn64CEf6KON26mlxtdbp9fkccn-AoCDJHnPvlW5qqsIaFABKdZHgGV1AejLIIDG3DKz7ydTDjlc4HzGi8QuNeOIClBtHtXe5U-8lbG9IRD8ndG4s3rRMpxroj86_LUz8e6FqXHhfF5b08Kol_R3A26RQBzE0ZC9vA7ME70YjQE52hHIAt429MEQyIVeO6L2JHwaYyLiSP-OZdiB5Ex8N3BaPM05yoLXcxriI9y0Bhu7lKad_EV2_pe0bULGXZAxbjCD-d2qqpvH4mG6TIPaftuSagvNs25zL7zDQtbp4tXAquhALivQ87VnIoK_KDP_mFFEUb-94FlqrmQy3cdzy9diqzindw53Qv8GmdEamMWOJ7WVlyqRi2Y5hTcBI5EChuQ95oxPfm8cMwbvHl9o4hjUdM0kS9TUVk-asKpsaJVvLOqd2pSqkkxP0erqBADcpm4Od5k3IU4LmPOKYkixxM9CpLGMqIFsLs9JgCfPk8pUKsGuBS9ty1I7bUz56vXTv9J8gABhLx9yrFYL-7IfJlCW0RBUxehpX5kxks8AghsctkqgVQdl1rSPJUWhCSPNgP-wSuu_kjhgPkZz81zZxbYql1NggEVP2VtfYwzN0ro9D7JWNL3B4KaBvQN6E792IZKpQHUX8hYAkeY0cAdetdlU9aWf373hBoOClS3IY3qlnYVAJn6kKxn5y67iwAlFXjjKJomqTle01RL1bVSLxCG7UhS6QUPqrl_dPu58r7Mspl7iUyJFw7m00>)

[Open PlantUML source: `UML/use-case.puml`](<https://github.com/haitemcs/GridPulse/blob/main/UML/use-case.puml>)

<details>
<summary>Show PlantUML code</summary>

```plantuml
@startuml
title GridPulse - Use Case Diagram
left to right direction
skinparam packageStyle rectangle

actor Customer
actor "Fleet Operator" as Operator
actor "Maintenance Technician" as Technician
actor "Energy Manager" as EnergyManager
actor "Control Centre Operator" as ControlOperator

rectangle "GridPulse" {
  usecase "Register account" as Register
  usecase "Log in" as Login
  usecase "Search vehicles" as Search
  usecase "View vehicle details" as Details
  usecase "Make reservation" as MakeReservation
  usecase "Check availability" as Availability
  usecase "Check vehicle condition" as Condition
  usecase "View reservations" as ViewReservations
  usecase "Cancel reservation" as CancelReservation
  usecase "Manage vehicles" as ManageVehicles
  usecase "Manage stations" as ManageStations
  usecase "Handle maintenance ticket" as MaintenanceTicket
  usecase "Perform repair" as Repair
  usecase "Monitor fleet and incidents" as Monitor
  usecase "Manage charging schedule" as Charging
  usecase "Monitor energy consumption" as EnergyMonitor
}

Customer --> Register
Customer --> Login
Customer --> Search
Customer --> Details
Customer --> MakeReservation
Customer --> ViewReservations
Customer --> CancelReservation

Operator --> Login
Operator --> ManageVehicles
Operator --> ManageStations
Operator --> Monitor

Technician --> Login
Technician --> MaintenanceTicket
Technician --> Repair

ControlOperator --> Login
ControlOperator --> Monitor

EnergyManager --> Login
EnergyManager --> Charging
EnergyManager --> EnergyMonitor

MakeReservation ..> Availability : <<include>>
MakeReservation ..> Condition : <<include>>

note right of MakeReservation
  Preconditions:
  - Customer is authenticated
  - Requested period is valid
  - Vehicle passes eligibility checks
end note

note bottom of ManageVehicles
  Sprint 1 focuses on Customer
  and Fleet Operator workflows.
  Other actor workflows are part
  of the broader project scope.
end note
@enduml
```

</details>

### Class Diagram

![Class Diagram](<https://www.plantuml.com/plantuml/svg/VLHDRzim3BthLn2v35ZMjBkcGr4lTJ5ZQLBawreeDfC8bIL3eZDa7_zzbEquzZhqP5acttjy97tlIJegSotygpA5T3A7L4ll8oAdjYLXabgpL3yHRiH1PGYO5tI27FCjEY_arfEJATL9iFReu9SOgcmCwtNo88QxKkkPp74C72Y6c4kbw_DLmHa_hCk-IN-eh_w86cPIUh9vW8AXLYaQZxCo45PXS0vxr8WqBz19ibKiQzFsX9Xa_S0bILBMz9MPYofjqogWULK-IaaT-UlMMjsgsk11fHhxABdDi2beM6X9NQ5Yk9L4w4vJFA9-HiULq1XssafYApofd1EoXJHx_9wt7xWbnDmDNT2EhOO5iiF7_rHJzJ5Yz8p36HYPm6JzYm1S-d4NP5bTYM7gC4ZfnVyHQCgyfuDDZZPHCes-JkDRI6OlwoK_dw9ajefdqMp2B_FrwcN--BAC5vja4aC3yeQIaIRpsMEoU8eVRc4ISgVJS8mcgsJ3E9Fvq_CqNiKF356DrPVVLrVjP7IkUbCWpgqUV1w0vQ-3cz7euw3jtHXunbyzNCF1UlAYdRGGVmdlsZo6sXmlpY3lnIeFhhh039GH_H7j9ruqvTB8VOTWDBhhsnx6AJoFKfSekemXzAsvTJmVwWHZETUf_O70xixR8A9sBrYqXE9myYgLciUGDOlpJh1L6HQMHX31iT6dUF6zLtl3HP85Qx3Y2z6I62gCpuWRdq5WhkctbjZfmDyRx9Yd8xXJRL_XCCET2h2LSFyfv39WPlc_OO3NHz7fckHMluFViKDKEm1tqAo7cB7Q8pejYqAP_MK4WRjJJvvmbtGFExwd0vV7Fujp-VyojyQ-tQjkfvgEiDVAiAECmUM8dMFHWQ41_-0lZQXwtc6xvnF_gly2>)

[Open PlantUML source: `UML/class.puml`](<https://github.com/haitemcs/GridPulse/blob/main/UML/class.puml>)

<details>
<summary>Show PlantUML code</summary>

```plantuml
@startuml
title GridPulse - Domain Class Diagram
skinparam classAttributeIconSize 0
hide empty members

abstract class User {
  +id: UUID
  +fullName: str
  +email: str
  -passwordHash: str
}

class Customer {
  +licenseNumber: str
}

class FleetOperator {
  +employeeId: str
}

class Station {
  +id: UUID
  +name: str
  +location: str
  +isActive: bool
}

class Vehicle {
  +id: UUID
  +model: str
  +plateNumber: str
  +batteryLevelPercent: float
  +estimatedRangeKm: float
  +state: VehicleState
}

class Reservation {
  +id: UUID
  +startAt: datetime
  +endAt: datetime
  +status: ReservationStatus
  +createdAt: datetime
}

enum VehicleState {
  AVAILABLE
  IN_USE
  MAINTENANCE
  OUT_OF_SERVICE
}

enum ReservationStatus {
  CONFIRMED
  CANCELLED
  ACTIVE
  COMPLETED
}

User <|-- Customer
User <|-- FleetOperator

Station "1" o-- "0..*" Vehicle : parks / hosts
Customer "1" -- "0..*" Reservation : creates
Vehicle "1" -- "0..*" Reservation : is reserved in
FleetOperator "1" -- "0..*" Vehicle : manages

Vehicle ..> VehicleState : state value
Reservation ..> ReservationStatus : status value

note right of Station
  A Station is a physical fleet
  location / depot. A vehicle is
  assigned to one station at a time.
end note

note bottom of VehicleState
  Enumeration: a predefined set
  of values, not a domain entity.
  It can be stored in a constrained
  column or a PostgreSQL enum.
end note

note bottom of Reservation
  endAt > startAt
  No overlapping CONFIRMED or ACTIVE
  reservations for the same vehicle.
end note

note right of ReservationStatus
  Reservation status is independent
  from the vehicle's physical state.
end note
@enduml
```

</details>

### Object Diagram

![Object Diagram](<https://www.plantuml.com/plantuml/svg/PLDDRzim3BthLn2wAx2JhjW238YRT42nD1kSmeVT59kfLUZ3aEXWmx3_FibDOcUxaU-HvkEZl0eaFVL6CtTumvg0rtqWPz3di8JrEUOWmpN9uJTJ3Nm6lXPPbdDsxBNUIOC9AhJY38rKEcLIgnN-bARJEAkTuKoh6ct0NMyEw5F5veV8vukx3vpzkIhm6D2V92bdauXoJ0STvPI-I2b5dcMS3TiKb91vDh-FtuuuvDaoaMYR_wcxvRcF-X2vzRVTbwVo-N4pqNF2LjKQavRgFHnqL1Vueg4IsJpQOLo3m_Ol6BI4vo5TSDPfIPFDXxL5dj-Bmbfva9mT917wNriyeVwEFZgLr7xA60PI9ZOtfRIl-DL4TF4n6qGdqukgUDeM3zl7YUR4dVtRq-ZTdlxnRI_I1UtbUeCIMCV9NchOOESe7itLGzTOmPaAHKtgbBh8znWdZyz3YDiRBQ7s6AK6TWF7icfqzlteiUOgyPPlNQ30h8iRU_NQ4hZZbMRd05GOpG19G6r4WfLTQ1tDfkDJwT5va73igVS87Nhbcbbw992ci5MCud_n5m00>)

[Open PlantUML source: `UML/object.puml`](<https://github.com/haitemcs/GridPulse/blob/main/UML/object.puml>)

<details>
<summary>Show PlantUML code</summary>

```plantuml
@startuml
title GridPulse - Object Diagram (Reservation Snapshot)

object "customer1 : Customer" as Customer1 {
  id = "C-001"
  fullName = "Ali"
  email = "ali@example.com"
  licenseNumber = "DZ-12345"
}

object "reservation1 : Reservation" as Reservation1 {
  id = "R-100"
  startAt = "2026-12-10 10:00"
  endAt = "2026-12-10 14:00"
  status = CONFIRMED
}

object "vehicle1 : Vehicle" as Vehicle1 {
  id = "V-021"
  model = "Tesla Model 3"
  plateNumber = "12345-116- Annaba"
  batteryLevelPercent = 90
  estimatedRangeKm = 380
  state = AVAILABLE
}

object "station1 : Station" as Station1 {
  id = "S-01"
  name = "Annaba Central Depot"
  location = "Annaba"
  isActive = true
}

Customer1 -- Reservation1 : creates
Reservation1 -- Vehicle1 : reserves
Station1 -- Vehicle1 : hosts

note right of Vehicle1
  The vehicle is AVAILABLE at
  this snapshot. The reservation
  is for a future time period.
  Vehicle state and reservation
  status are different concepts.
end note
@enduml
```

</details>

### Sequence Diagram

![Sequence Diagram](<https://www.plantuml.com/plantuml/svg/XLLDZzem4BtdLumuWRIesseltKErNPQLa5PRIkYUAY777i1jOgUs0-NVTnmdmU5ZUm7Ry-RvpVFOUR2E6LSLUS8gfrLLP6WInfqsCAciqmLDCrqfmSm11i_Ckg_p6InqvV2d6hv9t8y6m2pGQb8Ia-IoPCh1O7uGz2yvBF1FXTP1ohTOi1eSXWdNoXcTms215isEEQaLp0rDb4DJ8xlPPN1A8yana8PnGd3fIEiRRYNFaVOljPLKqA66DSj-jOF6b2VmA5Id2EPOnYp2N5ktCPX-V_6mfyUajGl6NxmRS0_pR-aIFfWZWqryWEB108BiM2w94i4qBcLQ798cFEwOMfZeS5v7ozQPH4Xka72hQDEXXzu07U_MryizpG-AZf9ZdfSKx2EAWls-HC2R-cPYbBHWoelyfDmDkbLsM4ant8LrZuuXbF7qIC1q-ZATBA519RGsFYDhWc3qli_HazjIH9fE3er0Qwd4Ik_GvAmifTeSvTr0YKPgadcQTI8roeRUcJRQppSjcEFR6gxtzfo-LmN-bTQTKRFSjPw0q6X1QHUWnt9F6i0Zrlx2niVRDH8QGpUR0bNkGljGgElSUxYxlODNOdYk6J2dHc_tbytkkTp8ZER44vm3kfhhN79dhugAYgBnB-JKWnVrjLJlIlmCamOM5BOl35C2iifAXTQ2gNBoYnaCb-Vzzh1iXyD8vFLccBscqyKIfB9I83Z3bANNab3Nsy2JYzY2_xH2kCBzZ6l6sehpkjfWroLBQQcaNiBeoUWR-kds8qp2dlGYYkI1VkY3y0y0>)

[Open PlantUML source: `UML/sequence.puml`](<https://github.com/haitemcs/GridPulse/blob/main/UML/sequence.puml>)

<details>
<summary>Show PlantUML code</summary>

```plantuml
@startuml
title GridPulse - Create Reservation Sequence
autonumber

actor Customer
boundary "FastAPI Route\n(View)" as API
participant "Pydantic Request Schema" as Schema
control "Reservation Presenter" as Presenter
control "Reservation Service" as Service
entity "Vehicle Repository" as VehicleRepo
entity "Reservation Repository" as ReservationRepo
database PostgreSQL as DB

Customer -> API : POST /reservations
API -> Schema : validate request body
Schema --> API : validated request data

API -> Presenter : create_reservation(data, authenticatedUser)
Presenter -> Service : make_reservation(data, customerId)

Service -> VehicleRepo : get_by_id(vehicleId)
VehicleRepo -> DB : SELECT vehicle
DB --> VehicleRepo : vehicle row
VehicleRepo --> Service : vehicle

Service -> ReservationRepo : find_overlapping(vehicleId, period)
ReservationRepo -> DB : SELECT overlapping reservations
DB --> ReservationRepo : matching rows
ReservationRepo --> Service : existing reservations

alt Vehicle does not exist
  Service --> Presenter : not found
  Presenter --> API : error result
  API --> Customer : 404 Not Found
else Vehicle is not eligible or period conflicts
  Service --> Presenter : reservation rejected
  Presenter --> API : conflict result
  API --> Customer : 409 Conflict
else Request and business rules are valid
  Service -> ReservationRepo : save(reservation)
  ReservationRepo -> DB : INSERT inside transaction
  DB --> ReservationRepo : saved reservation
  ReservationRepo --> Service : created reservation
  Service --> Presenter : success result
  Presenter --> API : response data
  API --> Customer : 201 Created
end
@enduml
```

</details>

### Vehicle State Machine

![Vehicle State Machine](<https://www.plantuml.com/plantuml/svg/TLDBRuCm3BxpAtoUrEw-mrHMTLAbZafzNQeAfS60jP14IUXXltuEensZtGb8_3tysSny42wqZKgEJoUOJ5uXFQJBLVgsMi0BNB0cgH0SLkG3EYn0w098UuioO97y5aVeCiltsuZhIFFWo2RzsPZPOMYTpgy2nvwIZ0OhlCVYD4H-fCjijyZIRFu8QvqvAsoWmD2vEeriZT7MiBaUb0mlxqrQGIwNfh6AkOk7DiS4w_qkNx_dsyNci9mFMAYnndjYKNYEBP33QmiZltSC7XsPrkUb8DKw72PpLzjgBqgybOxk7yOHtOasrCRH5yzKcy0JfweEOChVF993dxSK6ixyCDfJqUr4QHm8fOmKCPbfia5sVEa-elSBIOIczO7tWfG2MQFyX484zDC4UP-Yue_isOHWcgWxS7bLzhnuq0ZI0RNGidF2g8JDy2oeqcmb610WMSiqwFvd_nlBhJNoiHfGKTKDAZRMUXpmpFYD_vPl>)

[Open PlantUML source: `UML/state-machine.puml`](<https://github.com/haitemcs/GridPulse/blob/main/UML/state-machine.puml>)

<details>
<summary>Show PlantUML code</summary>

```plantuml
@startuml
title GridPulse - Vehicle State Machine

[*] --> AVAILABLE : vehicle registered and inspected

AVAILABLE --> IN_USE : start_trip
IN_USE --> AVAILABLE : return_vehicle [inspection passed]
IN_USE --> MAINTENANCE : return_vehicle [problem detected]

AVAILABLE --> MAINTENANCE : report_problem
MAINTENANCE --> AVAILABLE : repair_completed [inspection passed]
MAINTENANCE --> OUT_OF_SERVICE : repair_impossible / retire_vehicle
AVAILABLE --> OUT_OF_SERVICE : serious_failure
IN_USE --> OUT_OF_SERVICE : unsafe_failure

OUT_OF_SERVICE --> MAINTENANCE : repair_authorized

note right of AVAILABLE
  Vehicle can be considered for
  allocation. The reservation service
  must still check the requested dates.
end note

note bottom of MAINTENANCE
  Vehicles in maintenance cannot
  be assigned to a customer.
end note

note bottom of OUT_OF_SERVICE
  Vehicle is not eligible for use.
end note
@enduml
```

</details>

### Component Diagram

![Component Diagram](<https://www.plantuml.com/plantuml/svg/ZLLDRzim3BtxLn0vhS2I0JlkK3J8CAp3iBbDrzCkYap7mcp9a-WEtgyV9Nz4TknYDvbyV8-aIFdEaR3KL6LIOav01gmw5mIPiYX96PsuNqhNmeeAfAbger7JaTeIWOFU9qAIiN1e79aARJ92OFD9EDgdz_3vwIa5FlpKRvuL_e5z9cf2UxC1uRmzZjatLF11IU6buJ1uEYmxO_0ZEhGl7JAr_A6PDY37hpNuaKzAOW17zjuSHprZeIGN6qVqjbVGZrWRfxWpxL0kLtzy-BelPO5LUnFJUEnQdl_54mNCkLBZw6oH8-2Z874IhgjW-4YKxr8k9CBcVjhyW0ks2IWI--7mC136zWc-B_AXGTjsoDwoXBgKEu66gbQIc8VCcp5C9cotjtxQu4COo2EyWo_7xzyINo1ikqBPLrlpeZ9qYOVkThUZm-BlXbV29TVZuiFZIrjYcVf7ikaaUQ9XWfP8BhxNiecXlWKBUi6ydQD6mJNIMMzNyXZ8hz6ZmBYVIysHnjXCQK7pVFa2Xxbbs6KBhiLNaTeGzW-SoVlfJhkiCZYrC5s17JE7-ZeVNmC_ZmnbGDw2q1a8nXkh_Y98KPPeTmcorQjqKYT3F7r1QpwOqMgFe-r0M1oQ6aH5NPTzDabfpae6sJfAMUdSyajh6qaD1ulkcN3hcOox7pqEoa7DGSeHQhvjGbbemthjMnyDWdEwpZQIkECJ_mx-0G00>)

[Open PlantUML source: `UML/component.puml`](<https://github.com/haitemcs/GridPulse/blob/main/UML/component.puml>)

<details>
<summary>Show PlantUML code</summary>

```plantuml
@startuml
title GridPulse - Backend Component Diagram
left to right direction
skinparam componentStyle uml2

actor Customer

component "FastAPI HTTP API\n(View Adapter)" as API
component "Authentication Component" as Auth
component "Reservation Presenter" as Presenter
component "Reservation Service" as ReservationService
component "Vehicle Service" as VehicleService
component "Vehicle Repository Adapter\n(SQLAlchemy)" as VehicleRepo
component "Reservation Repository Adapter\n(SQLAlchemy)" as ReservationRepo
component "PostgreSQL Database" as Database

interface "IAuthentication" as IAuth
interface "IReservationUseCase" as IReservation
interface "IVehicleQuery" as IVehicle
interface "IVehicleRepository" as IVehicleRepo
interface "IReservationRepository" as IReservationRepo

Customer --> API : HTTPS / JSON

Auth - IAuth : provides
API ..> IAuth : requires

ReservationService - IReservation : provides
API ..> IReservation : requires

VehicleService - IVehicle : provides
API ..> IVehicle : requires

ReservationService ..> IVehicleRepo : requires
VehicleRepo - IVehicleRepo : provides

ReservationService ..> IReservationRepo : requires
ReservationRepo - IReservationRepo : provides

Presenter ..> IReservation : coordinates
VehicleRepo --> Database : SQLAlchemy
ReservationRepo --> Database : SQLAlchemy

note right of IAuth
  Provided by Authentication.
  Required by the API to identify
  and authorize the caller.
end note

note bottom of IReservationRepo
  Repository interfaces are required
  by application logic and provided
  by infrastructure adapters.
end note

note bottom of Database
  PostgreSQL is the persistence
  technology, not a repository
  interface.
end note
@enduml
```

</details>

### Deployment Diagram

![Deployment Diagram](<https://www.plantuml.com/plantuml/svg/ZLDDJ-Cm4BtxLunwWWDmHwY2jdmAs40uxiKuGsgHsCOpwOBG_lSTkqdbSbhbOe_VU_Fc8-V4ElBGTyhv1c6s78XzZn5MkB46Pt1srkJJV0wQODbPT0pVIaZsJHk6sIBwFoI44tZmhxP3k0XXbh1NqJj6rwY_e_QD9uQbxyF06R_i_D10ZN63yMUYZFqUYIjlteLnwLhhC6kFaGbmfOalgbiHTwm5a-Nm4yt0rhjBjx7YfHVdMt61xf1xjLn7srH3HmWBBGbSyziTw10Wo4stU9XpZqy5hVhYjNVGO90uEcEHX1ZnOx0HKrewva_Uif-BwAupbLJRHgoVxl-tXDMYhA3Hh5-rs2ugM8snRRyMXTtf1SYiiTSoYTwsKQSybD4FkwiuJDyqIZWwckztxnHkNbwgMZJkwb-FQkyjWKkVfr3K6Q9dRtpQEqQ8jbqp-BSzSVKyE5cZSROoXywQR2kH3H8fwyXA__Iq3sQY7glaDad_q2_yg9fzH8A0aInnskk8NKwWErMcI-qj5C_b97_CFm00>)

[Open PlantUML source: `UML/deployment.puml`](<https://github.com/haitemcs/GridPulse/blob/main/UML/deployment.puml>)

<details>
<summary>Show PlantUML code</summary>

```plantuml
@startuml
title GridPulse - Deployment Diagram

node "Customer Device" <<device>> as Client {
  artifact "Browser / Mobile App" as Frontend
}

node "Host Computer / Cloud Server" <<device>> as Host {
  node "Docker Engine" as Docker {
    node "FastAPI Container" <<executionEnvironment>> as APIContainer {
      artifact "GridPulse Backend\n(app package)" as Backend
      artifact "Python dependencies\n(requirements.txt)" as Requirements
    }

    node "PostgreSQL Container" <<executionEnvironment>> as DBContainer {
      database "GridPulse Database" as DB
      artifact "Database schema / migrations" as Migrations
    }
  }
}

Frontend --> APIContainer : HTTPS / JSON
APIContainer --> DBContainer : PostgreSQL protocol

note right of APIContainer
  Runs the FastAPI application
  process inside a Docker container.
end note

note right of DBContainer
  Stores persistent relational
  application data.
end note
@enduml
```

</details>

---

All diagrams are an initial design baseline and should evolve together as the requirements and implementation become more precise.
