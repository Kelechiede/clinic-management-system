# Clinic Management System

A campus health clinic web app. Students book appointments online and staff run the
day's queue from a live dashboard. Built with FastAPI, SQLModel and SQLite.

**Live demo:** [https://clinic-management-system-cml2.onrender.com](https://clinic-management-system-cml2.onrender.com) (free tier, so the first load can take ~50 seconds)

![Staff dashboard](docs/screenshots/staff-appointments.png)

## Features

- **Student portal:** sign up, log in, see free slots, book and cancel appointments, and follow your own appointments with live queue status.
- **Staff dashboard:** all appointments with status and date filters, confirm or cancel, CSV export, auto-refresh.
- **Live queue:** every booking creates a ticket that moves through `waiting -> called -> in_room -> done`.
- **Analytics:** appointments by status and by hour, busiest hour, and live queue counts.
- **Booking rules:** clinic hours, 15-minute slots and overlap checks (double bookings are rejected with 409).
- **Auth:** bcrypt-hashed passwords and cookie sessions. Staff-only routes return 403 without a staff session, and new staff accounts can only be created by an existing staff member.
- **REST API** with automatic OpenAPI docs at `/docs`.

| | |
|---|---|
| ![Queue](docs/screenshots/staff-queue.png) | ![Analytics](docs/screenshots/staff-analytics.png) |
| ![Student portal](docs/screenshots/student-portal.png) | |

## Tech stack

Python 3.11+, FastAPI, SQLModel / SQLAlchemy, SQLite, Jinja2 templates, bcrypt,
Starlette sessions, pytest, GitHub Actions CI, Alembic (migration history in `migrations/`), deployed on Render.

## Architecture

```mermaid
flowchart LR
  Client["Browser (student and staff pages)"] --> API["FastAPI API"]
  API --> SVC["Services: notifications, queue policy"]
  API --> DB[("SQLite database")]
```

Booking a visit:

```mermaid
sequenceDiagram
  participant S as Student
  participant API as FastAPI API
  participant DB as SQLite DB
  participant Mail as Email service (stub)
  S->>API: POST /api/appointments
  API->>DB: Insert appointment
  DB-->>API: OK
  API->>DB: Insert queue ticket
  DB-->>API: OK
  API->>Mail: Send confirmation email
  Mail-->>API: Accepted
  API-->>S: 200 OK
```

## Design notes

- **One booking, one ticket.** Creating an appointment also creates its queue ticket, so the live queue always matches the schedule.
- **No double booking.** Overlapping slots are rejected with a 409, and the slot list only offers free windows.
- **Indexes for the hot queries.** `appointments(slot_start)`, `appointments(user_id)`, `queue_tickets(state)` and `queue_tickets(appointment_id)` are indexed through Alembic migrations that are safe to re-run on SQLite.
- **Staff access is a dependency.** Staff-only routes use a `require_staff` check on the session, so the rule lives in one place.
- **Tests never touch real data.** They run against a temporary database created for each test session.

## Run it locally

```bash
python -m venv venv
source venv/Scripts/activate      # Windows Git Bash. On macOS/Linux: source venv/bin/activate
pip install -r requirements.txt
cp .env.example .env              # then set SESSION_SECRET_KEY to a random value
python seed.py --reset            # invented demo data
python -m uvicorn app.main:app --reload --port 8004
```

Open http://127.0.0.1:8004 (student portal), http://127.0.0.1:8004/staff/login (staff) or http://127.0.0.1:8004/docs (API).

## Demo accounts (all data is invented)

| Role | Email | Password |
|---|---|---|
| Staff | staff.demo@example.com | DemoStaff-2026 |
| Student | maya.thompson@example.com | DemoStudent-2026 |

## Tests

```bash
python -m pytest -q
```

The 14 tests cover booking, slot overlap, cancellation, queue flow, metrics, student profiles and the staff access guard. They run against a throwaway SQLite database, never your real data.

## API overview

| Area | Endpoints |
|---|---|
| Auth | `POST /api/auth/signup`, `/login`, `/logout`, `GET /api/auth/me` |
| Staff auth | `POST /api/auth/staff/login`, `/staff/signup` (staff only), `/staff/logout` |
| Appointments | `GET/POST /api/appointments`, `PATCH /api/appointments/{id}/status`, `DELETE /api/appointments/{id}`, `GET /api/my/appointments`, `GET /api/slots` |
| Queue | `GET /api/queue`, `POST /api/queue/advance` (staff only) |
| Reporting | `GET /api/metrics`, `GET /api/export/appointments.csv` |

## Notes and limitations

- Staff and student sessions share one browser cookie, so log in as staff in one window and as a student in a private window to try both at once.
- All demo data is synthetic. No real patient or student information is used anywhere.
- The hosted demo sets `DEMO_SEED=1`, which rebuilds the invented data (with fresh dates) every time the server starts.
- SQLite on a free host resets when the service redeploys. That is fine for a demo, but production would use PostgreSQL.
- This is a portfolio project, not a certified medical system.
