"""Add user_email, student_id, additional_notes, and created_at to appointments

Revision ID: add_appointment_fields
Revises: aa495f72a406
Create Date: 2025-01-16 10:00:00.000000

"""
from alembic import op
import sqlalchemy as sa
from datetime import datetime


# revision identifiers, used by Alembic.
revision = 'add_appointment_fields'
down_revision = 'aa495f72a406_add_indexes_for_appointments_and_queue_'  # This should match your latest migration   
branch_labels = None
depends_on = None


def upgrade() -> None:
    """Add new fields to appointments table."""
    # Add new columns to appointments table
    op.add_column('appointments', sa.Column('user_email', sa.String(), nullable=True))
    op.add_column('appointments', sa.Column('student_id', sa.String(), nullable=True))
    op.add_column('appointments', sa.Column('additional_notes', sa.String(), nullable=True))
    op.add_column('appointments', sa.Column('created_at', sa.DateTime(), nullable=True))
    
    # Update existing records to have created_at timestamp
    # Use the current timestamp as default for existing appointments
    op.execute(f"UPDATE appointments SET created_at = '{datetime.utcnow().isoformat()}' WHERE created_at IS NULL")
    
    # Optionally, populate user_email from users table for existing appointments
    op.execute("""
        UPDATE appointments 
        SET user_email = (
            SELECT email FROM users 
            WHERE users.id = appointments.user_id
        )
        WHERE user_email IS NULL
    """)


def downgrade() -> None:
    """Remove new fields from appointments table."""
    op.drop_column('appointments', 'created_at')
    op.drop_column('appointments', 'additional_notes')
    op.drop_column('appointments', 'student_id')
    op.drop_column('appointments', 'user_email')