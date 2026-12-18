<details>
<summary>⚙️ Metadata (auto-managed by <code>readmees</code> — edit values, not structure)</summary>

```yaml
is_due: false
id: L20
name: L20
title: Capstone Project
description: Design, implement, test and release a complete mobile application.
category: Lessons
date_due:
  month: null
  day: null
  year: null
  hour: null
```

</details>

# Lesson 20 — Capstone Project

<!-- progress:start -->
<p align="center"><img src="./images/progress-20.svg" width="600" alt="Tutorial series progress"></p>
<!-- progress:end -->

## 1. Mission

Build a complete mobile application that solves a recognizable problem. Your project must demonstrate the integration of the skills from Lessons 00–19, not simply the number of controls you can fit on a screen. Lab Monitor is a reference and starting point, not a finished submission. You may choose a different domain with equivalent complexity.

Suggested duration: four weeks. Work individually or in instructor-approved teams. No paid developer account or physical hardware is required.

## 2. Project choices

| Domain             | Records                   | Business rule                      | Real-time event     |
| ------------------ | ------------------------- | ---------------------------------- | ------------------- |
| Equipment checkout | Equipment and loans       | Cannot lend more than available    | Loan committed      |
| Campus events      | Events and reservations   | Capacity cannot be exceeded        | Reservation changed |
| Study planner      | Tasks and shared projects | Valid state transitions            | Task changed        |
| Lab Monitor        | Devices and readings      | Valid units and measurement ranges | Reading received    |
| Campus maintenance | Tickets and assignments   | Only valid status transitions      | Ticket updated      |

Choose a meaningful invariant that must hold even when two clients submit competing requests. Explain how the server enforces it. A client-side check alone is insufficient.

## 3. Required functionality

- At least three distinct navigable screens: collection, detail/editor, and settings or activity.
- Responsive layouts at phone and desktop widths, readable contrast, labels, and accessible feedback.
- Create, read, update and delete domain records with stable identifiers, search and filtering.
- Validate input on both client and server; preserve invalid drafts and confirm destructive actions.
- Separate views, state, services, repositories and persistence. Do not place SQL inside button callbacks.
- REST API with documented request and response shapes and appropriate status codes.
- Asynchronous network operations, visible loading/error/empty states, duplicate submission protection.
- SQLite persistence, parameterized SQL, transactional business rules, and restart recovery.
- Read-only offline snapshot with timestamp; disable writes when known offline. Do not silently replay ambiguous writes.
- Real-time notification between two clients, reconnect with backoff, refresh authoritative state on reconnect.
- At least 12 meaningful automated test cases, including invalid input, transaction rollback, competing writes, network failure and real-time updates.
- CI, a reproducible build, one installable or hosted client target, private backend deployment, backup and isolated restore.

Optional extensions: MQTT telemetry, GPS, camera, motion sensors, charts, authentication and authorization, push notifications, or a second deployment target. Simulated device providers are acceptable. Optional features do not substitute for core correctness.

## 4. Reference architecture

![Deployment architecture](images/architecture.svg)

```mermaid
flowchart TD
    UI[Flet views] --> VM[ViewModel]
    VM --> S[Service]
    S --> R[Remote repository]
    S --> C[Local JSON cache]
    R --> API[FastAPI REST]
    API --> DB[(SQLite)]
    DB --> REV[Committed revision]
    REV --> WS[WebSocket notification]
    WS --> VM
```

The database is authoritative. The reference implementation increments a persistent revision using SQLite triggers in the same transaction as device mutations. The WebSocket endpoint samples that revision every half second and sends a notification only when it changes. Clients retrieve a fresh REST snapshot rather than treating notifications as database records. This deliberately simple design coalesces changes and does not provide an event history. For larger systems, investigate a transactional outbox and shared message broker.

## 5. Run the reference

From the lesson root:

```bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
python -m pytest -q tests
python -m uvicorn backend.main:app
```

In another terminal, activate the same environment and run:

```bash
flet run main.py
```

Open a second client. Register a device in the first and observe the second refresh. The database starts empty. Stop the backend, observe the connection state, and attempt a refresh. Restart the backend and observe reconnection. The client defaults to `http://127.0.0.1:8000`; set `LAB_API_URL` for a different trusted API origin. Each client can use a separate `LAB_CLIENT_DIR` to isolate its cache. Use a trusted local environment only; this API has no authentication.

The supplied reference has a single inventory screen with search, registration, deletion, cache and live refresh. Students must add editing, navigation, filtering, domain-specific invariants, and the remaining project requirements. The REST update endpoint already exists. Do not submit the reference unchanged.

## 6. API contract

| Method | Path          | Result                                     |
| ------ | ------------- | ------------------------------------------ |
| GET    | /health       | 200 service response                       |
| GET    | /devices      | 200 list; query and status filters         |
| GET    | /devices/{id} | 200 record or 404                          |
| POST   | /devices      | 201 created or 422 invalid                 |
| PUT    | /devices/{id} | 200 replaced, 404 or 422                   |
| DELETE | /devices/{id} | 204 or 404                                 |
| WS     | /live         | Initial and changed revision notifications |

Example POST body:

```json
{"name":"Window sensor","kind":"Light","online":true}
```

The response adds an immutable server-generated ID. `kind` is one of Temperature, Humidity, Light, Battery. Names are trimmed and limited to 1–40 characters. The WebSocket message is `{"revision": 7}`. A notification means refresh, not apply a delta. Reconnect always refreshes, even if the revision is unchanged or lower after a database restore. The API also retains the earlier simulated `/slow/{sensor}` endpoint for experiments.

## 7. Database schema

```sql
CREATE TABLE devices (
    id TEXT PRIMARY KEY,
    name TEXT NOT NULL CHECK(length(name) BETWEEN 1 AND 40),
    kind TEXT NOT NULL CHECK(kind IN ('Temperature','Humidity','Light','Battery')),
    online INTEGER NOT NULL CHECK(online IN (0,1))
);
CREATE TABLE revision (
    id INTEGER PRIMARY KEY CHECK(id=1),
    value INTEGER NOT NULL
);
```

The repository initializes the schema and installs INSERT, UPDATE and DELETE triggers. A failed transaction rolls back both the record and its revision. For equipment checkout, extend the schema with quantity constraints and an atomic conditional update; check affected row count. Test concurrent requests for the last available item. Do not perform a read followed by an unprotected write.

## 8. Milestones

| Week | Deliverable                                                 | Acceptance gate                                       |
| ---- | ----------------------------------------------------------- | ----------------------------------------------------- |
| 1    | Proposal, user stories, wireframes, schema, API contract    | Instructor approves scope and invariant               |
| 2    | Responsive UI, navigation, CRUD, validation, persistent API | Restart preserves records; invalid requests rejected  |
| 3    | Async networking, cache, live updates, tests and CI         | Two clients synchronize; outage recovery demonstrated |
| 4    | Deployment, backup/restore, release and demo                | Clean install, passing tests, reproducible release    |

Use [the proposal template](exercises/project-proposal.md). Maintain a Git issue board or equivalent task log. Each milestone should have a tagged or identifiable commit. Team members document their own contributions.

## 9. Testing and acceptance

| Scenario                   | Expected result                            |
| -------------------------- | ------------------------------------------ |
| Valid create/edit/delete   | Correct records persist                    |
| Empty or invalid fields    | Rejected; draft preserved                  |
| Two competing writes       | Domain invariant holds                     |
| Failed transaction         | Data and revision unchanged                |
| Server unavailable         | Cached data clearly marked; writes blocked |
| Reconnection               | Authoritative snapshot retrieved           |
| Two connected clients      | Both eventually show committed state       |
| Phone and desktop viewport | Controls usable without clipping           |
| Restart backend            | Records retained                           |
| Restore isolated backup    | Expected records recovered                 |

Run the supplied tests with `python -m pytest -q tests`. Add tests for your own domain; the reference tests are not sufficient for the assignment. Use temporary databases and fake network/device dependencies. Keep deliberately failing exercises outside the passing suite. Copy the workflow to the repository root `.github/workflows/` and adjust the working directory if needed.

## 10. Deployment and release

![Release pipeline](images/pipeline.svg)

Follow Lesson 19. For the reference backend:

```bash
docker compose up -d --build
python scripts/smoke.py http://127.0.0.1:8000
```

The Compose configuration binds to localhost and preserves SQLite in a named volume. Never run `docker compose down -v` against data you intend to keep. Caddy configuration is an example only; HTTPS does not replace authorization. Do not expose this unauthenticated API publicly.

For a desktop or Android client, configure the API origin and writable storage for the target, stage the client, and check your installed Flet version's build help:

```bash
python scripts/stage_client.py
flet doctor
flet build --help
flet build apk
```

Alternatively choose a supported desktop build or private server-hosted web deployment. The native and browser compatibility of dependencies must be verified on your target. Static browser builds are not assumed compatible with this client. Record exact dependency versions and build tools in your release documentation.

![Backup process](images/backup.svg)

Use `scripts/backup.py` with the actual database path (inside the container for a named volume, or an accessible local file). Copy the backup outside the live volume, verify integrity, and restore to an isolated location. Keep a previous release and explain schema compatibility before rollback.

## 11. Submission

Submit a repository URL, release tag and artifact, installation instructions, architecture diagram, schema and API contract, test and CI evidence, backup/restore evidence, and a 5–8 minute demonstration. Include screenshots at phone and desktop sizes and a brief discussion of limitations. Do not commit secrets, real personal data, virtual environments or generated databases.

Use the [demonstration checklist](exercises/demo-checklist.md) and [release checklist](exercises/release-checklist.md). Disclose borrowed code and AI assistance according to course policy; be prepared to explain and modify any submitted code.

## 12. Grading rubric (100 points)

| Category                         |  Points | Full-credit evidence                                 |
| -------------------------------- | ------: | ---------------------------------------------------- |
| User experience and navigation   |      15 | Responsive, accessible screens and clear feedback    |
| Domain logic and validation      |      15 | Complete CRUD and enforced invariant                 |
| Architecture and maintainability |      15 | Clear boundaries and reusable components             |
| API and persistence              |      15 | Correct contracts, atomic writes, restart recovery   |
| Async, offline and real-time     |      15 | Responsive UI, stale handling and reconnect          |
| Testing and CI                   |      10 | Meaningful passing tests and reproducible CI         |
| Deployment and recovery          |      10 | Release artifact, private deployment, tested restore |
| Documentation and demonstration  |       5 | Clear instructions and defensible decisions          |
| **Total**                        | **100** |                                                      |

Award partial credit proportional to demonstrated correctness and completeness. A feature that cannot be demonstrated is not assumed working. Optional extensions may strengthen relevant categories but do not raise the total above 100.

## 13. Reference limitations

The reference is a teaching baseline, not a production system. Its WebSocket endpoint polls a durable revision rather than broadcasting an event log. It does not implement authentication, per-user authorization, schema migrations, durable offline writes, or full native lifecycle recovery. The Flet view cancels its subscription on disconnect; a fresh session starts a new one. GUI, native packaging, Docker and Caddy require target-environment verification. Dependencies are not fully pinned. The included tests cover the backend revision, backup and smoke checks, not the full project acceptance matrix.

## 14. Finish line

When your application meets the acceptance criteria, celebrate. Then ask another person to install it using only your README. That is the final boss of software documentation.

<!-- progress:start -->
<p align="center"><img src="./images/progress-21.svg" width="400" alt="Tutorial series progress"></p>
<!-- progress:end -->

References: 
- [Flet documentation](https://flet.dev/docs/)
- [FastAPI](https://fastapi.tiangolo.com/)
- [SQLite](https://sqlite.org/docs.html)
- [pytest](https://docs.pytest.org/)
- [Docker](https://docs.docker.com/)
- [GitHub Actions](https://docs.github.com/actions)
