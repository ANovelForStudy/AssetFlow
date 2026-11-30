"""Add the workspace activity journal."""

import sqlalchemy as sa

from alembic import op

revision = "0007_workspace_activity"
down_revision = "0006_versions"
branch_labels = None
depends_on = None


def upgrade() -> None:
    """Create the journal and its workspace timeline index."""
    op.create_table(
        "workspace_activity",
        sa.Column("id", sa.Uuid(), primary_key=True),
        sa.Column(
            "workspace_id", sa.Uuid(), sa.ForeignKey("workspaces.id"), nullable=False
        ),
        sa.Column("occurred_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("actor_id", sa.Uuid(), nullable=False),
        sa.Column("actor_name", sa.Text(), nullable=False),
        sa.Column("action", sa.String(32), nullable=False),
        sa.Column("resource_id", sa.Uuid(), nullable=False),
        sa.Column("resource_label", sa.String(255), nullable=True),
        sa.Column("previous_role", sa.String(16), nullable=True),
        sa.Column("new_role", sa.String(16), nullable=True),
    )
    op.create_index(
        "ix_workspace_activity_timeline",
        "workspace_activity",
        ["workspace_id", "occurred_at", "id"],
    )


def downgrade() -> None:
    """Reject a downgrade that would discard recorded workspace history."""
    raise RuntimeError("Export workspace activity before removing its schema")
