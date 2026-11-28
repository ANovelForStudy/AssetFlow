"""Add an independent transactional search projection outbox."""

import sqlalchemy as sa

from alembic import op

revision = "0003"
down_revision = "0002"
branch_labels: str | None = None
depends_on: str | None = None


def upgrade() -> None:
    op.create_table("search_outbox", sa.Column("asset_id", sa.Uuid(), primary_key=True))
    op.execute("INSERT INTO search_outbox (asset_id) SELECT id FROM assets")


def downgrade() -> None:
    op.drop_table("search_outbox")
