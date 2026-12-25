## [0.3.0] — 2025-09-13
### Added
- **DB Indexes** for performance:
  - `appointments(slot_start)` — speeds slot/availability queries.
  - `appointments(user_id)` — fast “appointments by user” lookups.
  - `queue_tickets(state)` — efficient queue filtering + metrics.
  - `queue_tickets(appointment_id)` — quick join from queue → appointment.

### Migration
- Initialized Alembic revisions:
  - `591787b324d9` — baseline (pre-alembic existing schema).
  - `aa495f72a406` — add indexes (idempotent for SQLite).
- Safe upgrade: skips creating indexes if they already exist.

### Notes
- Expected improvements on `/api/metrics`, `/api/queue`, and `/api/slots`.
- No data loss; migration is read-only DDL.
