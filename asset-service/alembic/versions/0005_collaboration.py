"""Add workspaces, membership, invitations and collection ownership."""

import sqlalchemy as sa

from alembic import op

revision = "0005_collaboration"
down_revision = "0004"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "workspaces",
        sa.Column("id", sa.Uuid(), primary_key=True),
        sa.Column("name", sa.String(100), nullable=False),
    )
    op.create_table(
        "workspace_members",
        sa.Column(
            "workspace_id", sa.Uuid(), sa.ForeignKey("workspaces.id"), primary_key=True
        ),
        sa.Column("user_id", sa.Uuid(), primary_key=True),
        sa.Column("display_name", sa.String(255), nullable=False),
        sa.Column("role", sa.String(16), nullable=False),
        sa.CheckConstraint(
            "role IN ('owner', 'admin', 'editor', 'viewer')", name="valid_workspace_role"
        ),
    )
    op.create_index("ix_workspace_members_user_id", "workspace_members", ["user_id"])
    op.create_index(
        "uq_workspace_owner",
        "workspace_members",
        ["workspace_id"],
        unique=True,
        postgresql_where=sa.text("role = 'owner'"),
    )
    op.create_table(
        "collections",
        sa.Column("id", sa.Uuid(), primary_key=True),
        sa.Column(
            "workspace_id", sa.Uuid(), sa.ForeignKey("workspaces.id"), nullable=False
        ),
        sa.Column("name", sa.String(100), nullable=False),
    )
    op.create_index("ix_collections_workspace_id", "collections", ["workspace_id"])
    op.create_table(
        "collection_assets",
        sa.Column(
            "asset_id",
            sa.Uuid(),
            sa.ForeignKey("assets.id", ondelete="CASCADE"),
            primary_key=True,
        ),
        sa.Column(
            "collection_id", sa.Uuid(), sa.ForeignKey("collections.id"), nullable=False
        ),
    )
    op.create_index(
        "ix_collection_assets_collection_id", "collection_assets", ["collection_id"]
    )
    op.create_table(
        "workspace_invitations",
        sa.Column("id", sa.Uuid(), primary_key=True),
        sa.Column(
            "workspace_id", sa.Uuid(), sa.ForeignKey("workspaces.id"), nullable=False
        ),
        sa.Column("digest", sa.String(64), nullable=False, unique=True),
        sa.Column("role", sa.String(16), nullable=False),
        sa.Column("expires_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("consumed", sa.Boolean(), nullable=False),
        sa.CheckConstraint(
            "role IN ('admin', 'editor', 'viewer')", name="valid_invitation_role"
        ),
    )
    op.create_index(
        "ix_workspace_invitations_workspace_id", "workspace_invitations", ["workspace_id"]
    )


def downgrade() -> None:
    op.drop_table("workspace_invitations")
    op.drop_table("collection_assets")
    op.drop_table("collections")
    op.drop_table("workspace_members")
    op.drop_table("workspaces")
