"""Persist private support attachment storage metadata.

Revision ID: 20261209_media
Revises: 20261209_paystack
"""
from __future__ import annotations

from alembic import op
import sqlalchemy as sa

revision = "20261209_media"
down_revision = "20261209_paystack"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.add_column(
        "feedback_attachments",
        sa.Column("storage_provider", sa.String(length=20), nullable=False, server_default="local"),
    )
    op.add_column(
        "feedback_attachments",
        sa.Column("storage_resource_type", sa.String(length=20), nullable=False, server_default="image"),
    )
    op.add_column(
        "feedback_attachments",
        sa.Column("storage_format", sa.String(length=20), nullable=True),
    )
    # SQLite needs Alembic's batch table rebuild to remove defaults;
    # PostgreSQL receives the equivalent ALTER COLUMN operations.
    with op.batch_alter_table("feedback_attachments") as batch_op:
        batch_op.alter_column(
            "storage_provider",
            existing_type=sa.String(length=20),
            existing_nullable=False,
            server_default=None,
        )
        batch_op.alter_column(
            "storage_resource_type",
            existing_type=sa.String(length=20),
            existing_nullable=False,
            server_default=None,
        )


def downgrade() -> None:
    op.drop_column("feedback_attachments", "storage_format")
    op.drop_column("feedback_attachments", "storage_resource_type")
    op.drop_column("feedback_attachments", "storage_provider")
