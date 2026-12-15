"""add_employee_is_active

Revision ID: 8c695f48a550
Revises: c10648798c5d
Create Date: 2026-12-15 15:29:22.142349

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = '8c695f48a550'
down_revision: Union[str, Sequence[str], None] = 'c10648798c5d'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    """Upgrade schema."""
    op.add_column('employee', sa.Column('is_active', sa.Boolean(), server_default=sa.text('true'), nullable=False))


def downgrade() -> None:
    """Downgrade schema."""
    op.drop_column('employee', 'is_active')
