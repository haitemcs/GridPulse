# Sprint 0 — Initial Risk Register

Scales: Probability and Impact use 1 (Low), 2 (Medium), 3 (High), 4 (Critical).  
Risk score = Probability × Impact. Scores are qualitative initial estimates.

| ID | Risk | Probability | Impact | Score | Mitigation |
|---|---|---:|---:|---:|---|
| R1 | Two customers reserve the same vehicle concurrently | 3 | 3 | 9 | Use database transactions, appropriate locking and a database-level non-overlap constraint |
| R2 | Charging power exceeds transformer capacity | 2 | 4 | 8 | Central power-budget controller, atomic allocation and overload fallback |
| R3 | Telemetry communication is lost | 2 | 3 | 6 | Heartbeats, stale-data detection, alerts and safe fallback |
| R4 | Battery or sensor readings are inaccurate | 2 | 3 | 6 | Validate ranges, timestamps and implausible readings |
| R5 | Database transaction fails during a critical operation | 2 | 3 | 6 | ACID transactions, rollback handling, backups and integration tests |
| R6 | Pricing calculation is incorrect | 2 | 2 | 4 | Isolate pricing strategies and test boundary cases |
| R7 | Integration between modules is delayed | 3 | 3 | 9 | Agree on interfaces early and integrate continuously |
| R8 | Sprint work exceeds the team's capacity | 2 | 3 | 6 | Plan against capacity and review progress frequently |
| R9 | Scope change disrupts Sprint 3 | 3 | 3 | 9 | Assess impact, reprioritize backlog and record the change |
| R10 | Presenter/Model test coverage is below 75% | 2 | 3 | 6 | Add tests with each feature and measure coverage continuously |
| R11 | Payment provider is unavailable | 2 | 2 | 4 | Timeouts, retry policy where safe, and explicit payment status |
| R12 | Customer or payment data is exposed | 1 | 4 | 4 | Authentication, authorization, secret management and data minimization |

## Highest-priority risks

- **R1 — Concurrent reservations:** can create double bookings and customer disruption.
- **R7 — Module integration:** can delay the entire prototype if interfaces are not agreed early.
- **R9 — Sprint 3 change:** can affect estimates, velocity and the release scope.
- **R2 — Transformer overload:** is a critical operational constraint and requires a safe control policy.

## Review policy

Review this register at Sprint Planning and Sprint Review. Update probability, impact, mitigation owner and status when new evidence becomes available.
