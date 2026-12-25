"""Add user_email, student_id, additional_notes to appointments

Revision ID: 982e2bd64d88
Revises: aa495f72a406
Create Date: 2025-09-16 19:28:22.538196

"""
from typing import Sequence, Union
from alembic import op
import sqlalchemy as sa
from datetime import datetime


# revision identifiers, used by Alembic.
revision: str = '982e2bd64d88'
down_revision: Union[str, None] = 'aa495f72a406'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    """Add new fields to appointments table."""
    # Add new columns to appointments table - all nullable initially
    op.add_column('appointments', sa.Column('user_email', sa.String(), nullable=True))
    op.add_column('appointments', sa.Column('student_id', sa.String(), nullable=True))
    op.add_column('appointments', sa.Column('additional_notes', sa.Text(), nullable=True))
    op.add_column('appointments', sa.Column('created_at', sa.DateTime(), nullable=True))  # Make nullable
    
    # Update existing records to have created_at timestamp
    # Use the current timestamp as default for existing appointments
    current_time = datetime.utcnow().isoformat()
    op.execute(f"UPDATE appointments SET created_at = '{current_time}' WHERE created_at IS NULL")
    
    # Populate user_email from users table for existing appointments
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
    # Simply drop the added columns - no need to recreate tables
    op.drop_column('appointments', 'created_at')
    op.drop_column('appointments', 'additional_notes')
    op.drop_column('appointments', 'student_id')
    op.drop_column('appointments', 'user_email')