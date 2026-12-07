# GridPulse — Sprint 1 Plan

> **Purpose:** This document explains how the GridPulse team will work during Sprint 1 using an Agile approach (Scrum), what the sprint is expected to deliver, and how the team will check that the work is complete.
>
> This is the sprint plan and working agreement. It is not a claim that every listed task has already been completed. Update the task status during the sprint.

## 1. Agile approach

### What is Agile?

Agile is an approach to software development in which the team builds the product gradually, delivers small useful results, receives feedback, and adapts the plan when necessary.

Instead of trying to design and build the entire GridPulse platform before showing anything, the team works in short cycles.

```text
Plan a small amount of work
          |
          v
    Build the increment
          |
          v
      Test the work
          |
          v
   Review with the team
          |
          v
 Learn and improve the plan
          |
          +------> Next cycle
```

### Scrum as the team's framework

For this project, the team uses Scrum as a practical way to organize Agile work.

| Scrum element | Meaning | How GridPulse uses it |
|---|---|---|
| Product Backlog | Ordered list of everything the product may need | Features and requirements for GridPulse |
| Sprint | A short, fixed period of work | Sprint 1 is one development cycle |
| Sprint Planning | Meeting to choose the sprint goal and tasks | Agree what the team can realistically deliver |
| Sprint Backlog | The selected work for the current sprint | The user stories and tasks in this document |
| Daily Scrum | Short team coordination meeting | Share progress, next steps, and blockers |
| Sprint Review | Demonstration of the working result | Show the API, tests, and design delivered in Sprint 1 |
| Sprint Retrospective | Discussion about how the team worked | Decide what to improve in the next sprint |
| Increment | The usable result produced by the sprint | Tested project foundation and agreed reservation workflow |

Agile is the general approach; Scrum is the framework used to organize the work. The team should keep the process lightweight and useful rather than hold meetings just for formality.

## 2. Sprint 1 overview

**Sprint name:** Project Foundation and Reservation Design

**Sprint duration:** The team should agree on a fixed duration before starting. A two-week sprint is a reasonable starting suggestion for a student project.

### Sprint Goal

Establish a shared, testable foundation for GridPulse and prepare the first core workflow: a customer reservation supported by vehicle and reservation data.

At the end of the sprint, the team should be able to explain the requirements and architecture, run the backend locally, execute the automated tests, and demonstrate the reservation workflow design.

### Initial implementation focus

Sprint 1 prioritizes these actors:

- **Customer:** searches for vehicles and creates, views, or cancels eligible reservations.
- **Fleet Operator:** manages vehicles and stations needed for the reservation workflow.

Maintenance Technician, Control Centre Operator, and Energy Manager remain part of the wider product vision. Their detailed workflows are not a Sprint 1 implementation priority unless the team explicitly changes the sprint scope.

## 3. Sprint 1 scope

### In scope

1. Agree on the initial requirements and user roles.
2. Define the reservation workflow and its business rules.
3. Establish the backend project structure using Python and FastAPI.
4. Keep request validation separate from business rules.
5. Define the initial domain model for users, vehicles, stations, and reservations.
6. Define repository responsibilities for vehicle and reservation data.
7. Maintain the UML design baseline.
8. Run the backend and automated tests locally.

### Out of scope for this sprint

Unless the team changes the sprint plan, the following are not required Sprint 1 deliverables:

- A complete production-ready frontend.
- Full charging optimization and energy forecasting.
- Complete maintenance ticket management.
- Advanced control-centre dashboards and alerting.
- Payment processing and billing.
- Production deployment, monitoring, and scaling.

These can be refined into later Product Backlog items.

## 4. Product Backlog and Sprint 1 user stories

A user story describes a feature from the point of view of the person who needs it.

### US-01 — Browse vehicles

**As a** Customer,  
**I want** to search and view available vehicles,  
**so that** I can choose a suitable vehicle.

Acceptance criteria:

- The customer can request a list of vehicles.
- Vehicle details include relevant information such as model, battery level, estimated range, and state.
- Vehicles that are in maintenance or out of service are not presented as eligible for reservation.
- Availability for a requested time period must be checked against reservations, not only the vehicle's physical state.

### US-02 — Create a reservation

**As a** Customer,  
**I want** to reserve a vehicle for a specific period,  
**so that** I can use it during that period.

Acceptance criteria:

- The request identifies the vehicle and the requested start and end times.
- The end time must be later than the start time.
- The vehicle must exist and be eligible for use.
- The system checks for overlapping confirmed or active reservations for that vehicle.
- A valid reservation is saved and the API returns a success response.
- Invalid or conflicting requests return an appropriate error response.

### US-03 — View my reservations

**As a** Customer,  
**I want** to view my reservations,  
**so that** I can check their dates and statuses.

Acceptance criteria:

- The system returns reservations belonging to the authenticated customer.
- A customer cannot view another customer's private reservation data.

### US-04 — Cancel my reservation

**As a** Customer,  
**I want** to cancel an eligible reservation,  
**so that** the vehicle can become available for another customer.

Acceptance criteria:

- The customer can cancel only their own reservation.
- The system checks whether the reservation is eligible for cancellation.
- The reservation status is updated; the historical reservation record is not simply erased.

### US-05 — Manage vehicles

**As a** Fleet Operator,  
**I want** to create and update vehicle information,  
**so that** the fleet data stays accurate.

Acceptance criteria:

- Only an authorized Fleet Operator can perform vehicle-management operations.
- Required vehicle information is validated.
- Vehicle state must use an allowed value.

### US-06 — Manage stations

**As a** Fleet Operator,  
**I want** to create and update station information,  
**so that** vehicles can be associated with the correct fleet location.

Acceptance criteria:

- Only an authorized Fleet Operator can manage stations.
- Required station information is validated.
- A vehicle's station assignment is consistent with the domain model.

> The team should confirm which of these stories will be fully implemented in Sprint 1 during Sprint Planning. If the sprint is too short, prioritize the backend foundation and the create-reservation vertical slice, then move the remaining stories back to the Product Backlog.

## 5. Technical tasks

The following tasks turn the user stories into implementation work.

| ID | Task | Expected result |
|---|---|---|
| T-01 | Review and agree on requirements | Shared, unambiguous initial scope |
| T-02 | Review the seven UML diagrams | Diagrams agree with the agreed requirements |
| T-03 | Set up the Python/FastAPI project | Backend starts locally |
| T-04 | Define request and response schemas with Pydantic | Invalid request structures are rejected |
| T-05 | Define initial domain models | User, Customer, FleetOperator, Vehicle, Station, Reservation |
| T-06 | Define reservation business rules | Rules are implemented in the application/domain layer, not in routes |
| T-07 | Define vehicle and reservation repository interfaces | Data-access responsibilities are clear |
| T-08 | Implement SQLAlchemy repository adapters and PostgreSQL connection | Application can persist and retrieve data |
| T-09 | Implement the reservation use case and API route | Reservation request follows the planned flow |
| T-10 | Add automated tests with Pytest | Important success and failure cases are tested |
| T-11 | Document how to install and run the project | A teammate can set up the project from the instructions |

The team should split tasks between members, agree on an owner for each task, and track progress on GitHub. A task is not complete merely because code was written; it must also meet the Definition of Done in this document.

## 6. Reservation workflow to implement

The intended request flow is:

```text
Customer
   |
   | HTTP request
   v
FastAPI route (View)
   |
   | validate request shape with Pydantic
   v
Reservation Presenter
   |
   | coordinate the use case
   v
Reservation Service
   |
   +----> Vehicle Repository
   |        - retrieve the vehicle
   |        - check its state / eligibility
   |
   +----> Reservation Repository
            - find overlapping reservations
            - save the new reservation
   |
   v
PostgreSQL through SQLAlchemy adapters
   |
   v
Presenter prepares result
   |
   v
FastAPI returns HTTP response
```

Responsibilities must stay separate:

- **FastAPI route / View:** receives HTTP input and returns HTTP output.
- **Pydantic schema:** validates the shape and types of incoming data.
- **Reservation Presenter:** coordinates the request and prepares the result.
- **Reservation Service:** enforces reservation business rules.
- **Vehicle Repository:** retrieves and updates vehicle data.
- **Reservation Repository:** retrieves and stores reservation data.
- **SQLAlchemy adapter:** implements repository operations using the database technology.
- **PostgreSQL:** stores persistent data.

For reservation creation, use appropriate HTTP responses, such as:

- `201 Created` — reservation successfully created.
- `404 Not Found` — requested vehicle does not exist.
- `409 Conflict` — vehicle is not eligible or the requested period conflicts with another reservation.
- `422 Unprocessable Entity` — request data fails FastAPI/Pydantic validation.

The final implementation must protect reservation creation against simultaneous conflicting requests, for example with a database transaction and suitable database-level concurrency protection.

## 7. Definition of Done

A story or task is considered Done only when the relevant conditions are satisfied:

- The agreed acceptance criteria are met.
- The code follows the agreed project structure and responsibilities.
- Input validation and business-rule validation are not confused.
- Automated tests cover the important success and failure cases.
- Tests pass locally.
- The change does not break existing functionality.
- The code is committed and pushed to the shared GitHub repository.
- Documentation is updated when setup, behavior, or architecture changes.
- Another team member can understand and review the change.

A diagram or a code file by itself does not mean that a feature is implemented. The team must be clear about whether an item is designed, implemented, tested, or fully Done.

## 8. GitHub collaboration rules

Both team members should work in the same repository after the repository owner adds the other member as a collaborator.

Suggested workflow:

1. Keep `main` as the stable branch.
2. Create a short-lived branch for each task, for example `feature/reservation-api`.
3. Make small, meaningful commits.
4. Push the branch to GitHub.
5. Open a Pull Request into `main`.
6. Ask the other team member to review the changes.
7. Fix review comments and merge when both members agree.

Example commands:

```bash
git switch main
git pull
git switch -c feature/reservation-api

# Make and test your changes

git add .
git commit -m "Implement reservation API"
git push -u origin feature/reservation-api
```

Do not both edit and push directly to `main` at the same time. Use branches and Pull Requests to reduce conflicts and make each contribution reviewable.

## 9. Sprint events and team coordination

| Event | When | What the team should do |
|---|---|---|
| Sprint Planning | At the start | Agree on the Sprint Goal, select stories, split tasks, and estimate capacity |
| Daily Scrum / check-in | Briefly on each working day | Each member shares what they completed, what they will do next, and any blocker |
| Backlog refinement | During the sprint when needed | Clarify upcoming stories and acceptance criteria |
| Sprint Review | At the end | Demonstrate the working increment and collect feedback |
| Sprint Retrospective | After the review | Discuss what went well, what did not, and one or two improvements for the next sprint |

For a two-person student team, these can be short discussions. The purpose is coordination, feedback, and improvement—not bureaucracy.

## 10. Sprint Review checklist

At the end of Sprint 1, the team should be able to demonstrate or explain:

- [ ] The agreed Sprint Goal and selected user stories.
- [ ] The initial requirements and acceptance criteria.
- [ ] The seven UML diagrams and how they relate to the requirements.
- [ ] The backend starts locally.
- [ ] The health endpoint responds successfully.
- [ ] The automated test suite runs successfully.
- [ ] The reservation request flow is implemented to the level agreed during planning.
- [ ] The team can explain the Presenter, Service, repository interfaces, and SQLAlchemy adapters.
- [ ] Work is visible in GitHub through commits and reviewed Pull Requests.
- [ ] Incomplete work is returned to the Product Backlog rather than described as Done.

## 11. Sprint Retrospective

After the Sprint Review, each team member should discuss:

1. What helped us make progress?
2. What slowed us down or caused confusion?
3. Were tasks small and clear enough?
4. Did we communicate and review each other's work?
5. What one or two changes will we try in Sprint 2?

Record the decisions briefly and apply them in the next sprint.

---

**Sprint 1 principle:** Deliver a small, understandable, tested increment. Keep the backlog flexible, communicate frequently, review each other's work, and improve the process at the end of the sprint.
