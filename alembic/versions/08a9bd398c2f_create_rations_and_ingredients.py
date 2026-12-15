"""create_rations_and_ingredients

Revision ID: 08a9bd398c2f
Revises: 009f85d7f4d9
Create Date: 2026-12-15 15:50:02.401307

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = '08a9bd398c2f'
down_revision: Union[str, Sequence[str], None] = '009f85d7f4d9'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    """Upgrade schema."""
    op.create_table('ration',
        sa.Column('id', sa.Integer(), nullable=False),
        sa.Column('animal_id', sa.Integer(), nullable=False),
        sa.ForeignKeyConstraint(['animal_id'], ['animal.id'], ),
        sa.PrimaryKeyConstraint('id'),
        sa.UniqueConstraint('id', 'animal_id')
    )
    op.create_table('ingredient',
        sa.Column('id', sa.Integer(), nullable=False),
        sa.Column('ration_id', sa.Integer(), nullable=False),
        sa.Column('feed_id', sa.Integer(), nullable=False),
        sa.Column('quantity', sa.Numeric(), nullable=False),
        sa.CheckConstraint('quantity > 0', name='positive_quantity'),
        sa.ForeignKeyConstraint(['feed_id'], ['feed.id'], ),
        sa.ForeignKeyConstraint(['ration_id'], ['ration.id'], ),
        sa.PrimaryKeyConstraint('id')
    )


def downgrade() -> None:
    """Downgrade schema."""
    op.drop_table('ingredient')
    op.drop_table('ration')
