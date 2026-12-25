"""Add password_hash to users table

Revision ID: 1a5d70bb330e
Revises: 982e2bd64d88
Create Date: 2025-09-18 20:11:57.139934

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
# revision: str = '1a5d70bb330e'
# down_revision: Union[str, None] = '982e2bd64d88'
# branch_labels: Union[str, Sequence[str], None] = None
# depends_on: Union[str, Sequence[str], None] = None

# revision identifiers, used by Alembic.
revision = '1a5d70bb330e'
down_revision = '982e2bd64d88'
branch_labels = None
depends_on = None

def upgrade() -> None:
    """Add password_hash column to user table."""
    # Note: your table is named 'user' not 'users'
    op.add_column('user', sa.Column('password_hash', sa.String(), nullable=True))
    op.add_column('user', sa.Column('created_at', sa.DateTime(), nullable=True))
    
    # Set created_at for existing users
    from datetime import datetime
    current_time = datetime.utcnow().isoformat()
    op.execute(f"UPDATE user SET created_at = '{current_time}' WHERE created_at IS NULL")

def downgrade() -> None:
    """Remove password_hash column from user table."""
    op.drop_column('user', 'created_at')
    op.drop_column('user', 'password_hash')
