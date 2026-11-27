"""Preserve existing objects as revision one and introduce recoverable deletion."""

import sqlalchemy as sa

from alembic import op

revision = "0006_versions"
down_revision = "0005_collaboration"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.add_column("assets", sa.Column("current_version_id", sa.Uuid(), nullable=True))
    op.add_column(
        "assets", sa.Column("deleted_at", sa.DateTime(timezone=True), nullable=True)
    )
    op.add_column(
        "assets", sa.Column("purge_after", sa.DateTime(timezone=True), nullable=True)
    )
    op.create_index("ix_assets_purge_after", "assets", ["purge_after"])
    op.create_table(
        "asset_versions",
        sa.Column("id", sa.Uuid(), primary_key=True),
        sa.Column(
            "asset_id",
            sa.Uuid(),
            sa.ForeignKey("assets.id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column("number", sa.Integer(), nullable=False),
        sa.Column("body", sa.LargeBinary(), nullable=False),
        sa.UniqueConstraint("asset_id", "number"),
    )
    op.create_index("ix_asset_versions_asset_id", "asset_versions", ["asset_id"])
    op.execute("""
        INSERT INTO asset_versions (id, asset_id, number, body)
        SELECT id, id, 1, convert_to(json_build_object(
            'id', id, 'number', 1, 'uploader_id', owner_id, 'uploader_name', '',
            'filename', original_filename, 'content_type', content_type,
            'size_bytes', size_bytes, 'object_key', object_key,
            'created_at', created_at, 'status', status,
            'preview_object_key', preview_object_key, 'processing_error', processing_error
        )::text, 'UTF8') FROM assets
    """)
    op.execute("UPDATE assets SET current_version_id = id")


def downgrade() -> None:
    raise RuntimeError(
        "Version history cannot be downgraded without losing retained content"
    )
