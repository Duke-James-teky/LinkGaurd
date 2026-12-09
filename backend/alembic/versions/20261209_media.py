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
    op.alter_column("feedback_attachments", "storage_provider", server_default=None)
    op.alter_column("feedback_attachments", "storage_resource_type", server_default=None)


def downgrade() -> None:
    op.drop_column("feedback_attachments", "storage_format")
    op.drop_column("feedback_attachments", "storage_resource_type")
    op.drop_column("feedback_attachments", "storage_provider")
