"""create_animals_and_feeds

Revision ID: 009f85d7f4d9
Revises: 8c695f48a550
Create Date: 2026-12-15 15:37:50.391768

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = '009f85d7f4d9'
down_revision: Union[str, Sequence[str], None] = '8c695f48a550'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    """Upgrade schema."""
    op.create_table('animal',
        sa.Column('id', sa.Integer(), nullable=False),
        sa.Column('species', sa.String(), nullable=False),
        sa.Column('name', sa.String(), nullable=False),
        sa.Column('enclosure', sa.String(), nullable=False),
        sa.PrimaryKeyConstraint('id')
    )
    op.create_table('feed',
        sa.Column('id', sa.Integer(), nullable=False),
        sa.Column('name', sa.String(), nullable=False),
        sa.Column('unit', sa.String(), nullable=False),
        sa.PrimaryKeyConstraint('id')
    )


def downgrade() -> None:
    """Downgrade schema."""
    op.drop_table('feed')
    op.drop_table('animal')
