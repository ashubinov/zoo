"""Store one feeding completion per task."""
from alembic import op
import sqlalchemy as sa

revision = "f597cb2da03b"
down_revision = "39af14cd91bf"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "completion",
        sa.Column("task_id", sa.Integer(), sa.ForeignKey("task.id"), primary_key=True),
        sa.Column("completed_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("performer_id", sa.Integer(), sa.ForeignKey("employee.id"), nullable=False),
        sa.Column("comment", sa.String(), nullable=True),
    )


def downgrade() -> None:
    op.drop_table("completion")
