"""recommendation status: add 'expired'

Revision ID: c1a0e5f2d901
Revises: b53dde9b5efa
Create Date: 2026-10-19 10:00:00.000000

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = 'c1a0e5f2d901'
down_revision: Union[str, Sequence[str], None] = 'b53dde9b5efa'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None

_OLD = sa.Enum('pending', 'approved', 'rejected', name='recommendationstatus', native_enum=False, length=20)
_NEW = sa.Enum('pending', 'approved', 'rejected', 'expired', name='recommendationstatus', native_enum=False, length=20)


def upgrade() -> None:
    """Upgrade schema."""
    # native_enum=False with no CHECK constraint (see initial schema) -> the
    # column is a plain VARCHAR(20), so this is a no-op on the DB itself. It
    # exists so the schema history records when 'expired' became valid.
    with op.batch_alter_table('recommendation') as batch_op:
        batch_op.alter_column('status', existing_type=_OLD, type_=_NEW, existing_nullable=False)


def downgrade() -> None:
    """Downgrade schema."""
    # Expired rows can't be represented in the old enum -- fold them back to
    # rejected (never approved, which is what matters for the HPP floor).
    op.execute("UPDATE recommendation SET status = 'rejected' WHERE status = 'expired'")
    with op.batch_alter_table('recommendation') as batch_op:
        batch_op.alter_column('status', existing_type=_NEW, type_=_OLD, existing_nullable=False)
