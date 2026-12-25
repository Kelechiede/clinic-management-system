"""add indexes for appointments and queue_tickets (idempotent)"""

from alembic import op

# revision identifiers, used by Alembic.
revision = "aa495f72a406"         # keep as generated in your file
down_revision = "591787b324d9"    # your baseline revision id
branch_labels = None
depends_on = None


def _create_index_if_missing(conn, table: str, name: str, columns: list[str]) -> None:
    """
    For SQLite, check PRAGMA index_list(table) and only create if not present.
    Works on other dialects too (just creates if not found).
    """
    names = set()
    if conn.dialect.name == "sqlite":
        rows = conn.exec_driver_sql(f"PRAGMA index_list('{table}')").fetchall()
        # row format: (seq, name, unique, origin, partial) – name is at index 1
        names = {row[1] for row in rows}
    # If not SQLite or not found on SQLite, try to create the index
    if name not in names:
        op.create_index(name, table, columns)


def upgrade() -> None:
    conn = op.get_bind()
    # appointments
    _create_index_if_missing(conn, "appointments", "ix_appointments_slot_start", ["slot_start"])
    _create_index_if_missing(conn, "appointments", "ix_appointments_user_id", ["user_id"])
    # queue_tickets
    _create_index_if_missing(conn, "queue_tickets", "ix_queue_state", ["state"])
    _create_index_if_missing(conn, "queue_tickets", "ix_queue_appt", ["appointment_id"])


def downgrade() -> None:
    # If you ever downgrade, drop without IF EXISTS — OK for dev.
    op.drop_index("ix_appointments_slot_start", table_name="appointments")
    op.drop_index("ix_appointments_user_id", table_name="appointments")
    op.drop_index("ix_queue_state", table_name="queue_tickets")
    op.drop_index("ix_queue_appt", table_name="queue_tickets")
