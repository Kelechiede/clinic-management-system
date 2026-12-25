"""add indexes for appointments and queue_tickets

Revision ID: aa495f72a406
Revises: 591787b324d9
Create Date: 2025-09-13 13:14:33.000874

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = 'aa495f72a406'
down_revision: Union[str, None] = '591787b324d9'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    pass


def downgrade() -> None:
    pass
