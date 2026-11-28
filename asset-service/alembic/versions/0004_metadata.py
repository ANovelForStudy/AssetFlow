"""Add the transactional document projection outbox."""

import sqlalchemy as sa

from alembic import op

revision: str = "0004"
down_revision: str | None = "0003"
branch_labels: str | None = None
depends_on: str | None = None


def upgrade() -> None:
    op.create_table(
        "metadata_outbox",
        sa.Column("asset_id", sa.Uuid(), primary_key=True),
        sa.Column("body", sa.LargeBinary(), nullable=True),
    )


def downgrade() -> None:
    op.drop_table("metadata_outbox")
