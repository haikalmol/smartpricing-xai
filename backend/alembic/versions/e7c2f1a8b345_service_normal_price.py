"""service normal_price

Revision ID: e7c2f1a8b345
Revises: d4b7a9c3e012
Create Date: 2026-10-19 14:00:00.000000

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = 'e7c2f1a8b345'
down_revision: Union[str, Sequence[str], None] = 'd4b7a9c3e012'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    """Upgrade schema."""
    # Add nullable, backfill from listed_price, then enforce NOT NULL.
    op.add_column('service', sa.Column('normal_price', sa.Numeric(12, 2), nullable=True))
    op.execute("UPDATE service SET normal_price = listed_price")
    with op.batch_alter_table('service') as batch_op:
        batch_op.alter_column('normal_price', existing_type=sa.Numeric(12, 2), nullable=False)


def downgrade() -> None:
    """Downgrade schema."""
    op.drop_column('service', 'normal_price')
