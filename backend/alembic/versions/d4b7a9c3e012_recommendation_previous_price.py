"""recommendation previous_price

Revision ID: d4b7a9c3e012
Revises: c1a0e5f2d901
Create Date: 2026-10-19 10:30:00.000000

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = 'd4b7a9c3e012'
down_revision: Union[str, Sequence[str], None] = 'c1a0e5f2d901'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    """Upgrade schema."""
    op.add_column('recommendation', sa.Column('previous_price', sa.Numeric(12, 2), nullable=True))


def downgrade() -> None:
    """Downgrade schema."""
    op.drop_column('recommendation', 'previous_price')
