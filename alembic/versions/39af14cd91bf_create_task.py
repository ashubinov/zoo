"""Create scheduled feeding tasks."""
from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects.postgresql import JSONB

revision = "39af14cd91bf"
down_revision = "08a9bd398c2f"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "task",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("date", sa.Date(), nullable=False),
        sa.Column("planned_time", sa.Time(), nullable=False),
        sa.Column("animal_id", sa.Integer(), nullable=False),
        sa.Column("enclosure", sa.String(), nullable=False),
        sa.Column("ration_id", sa.Integer(), nullable=False),
        sa.Column("composition", JSONB(), nullable=False),
        sa.Column("keeper_id", sa.Integer(), sa.ForeignKey("employee.id"), nullable=False),
        sa.ForeignKeyConstraint(["ration_id", "animal_id"], ["ration.id", "ration.animal_id"]),
    )
    op.create_index("ix_task_date", "task", ["date"])


def downgrade() -> None:
    op.drop_table("task")
