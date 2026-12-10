"""Add private scan screenshots and assistant image storage.

Revision ID: 20261210_media
Revises: 20261209_google_auth
"""
from __future__ import annotations

from alembic import op
import sqlalchemy as sa

revision = "20261210_media"
down_revision = "20261209_google_auth"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "scan_screenshots",
        sa.Column("id", sa.String(length=36), nullable=False),
        sa.Column("scan_id", sa.String(length=36), nullable=False),
        sa.Column("user_id", sa.String(length=36), nullable=False),
        sa.Column("stored_name", sa.String(length=300), nullable=False),
        sa.Column("content_type", sa.String(length=40), nullable=False),
        sa.Column("size_bytes", sa.Integer(), nullable=False),
        sa.Column("created_at", sa.DateTime(), nullable=False),
        sa.Column("expires_at", sa.DateTime(), nullable=False),
        sa.ForeignKeyConstraint(["scan_id"], ["scans.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["user_id"], ["users.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index("ix_scan_screenshots_scan_id", "scan_screenshots", ["scan_id"])
    op.create_index("ix_scan_screenshots_user_id", "scan_screenshots", ["user_id"])
    op.create_index("ix_scan_screenshots_expires_at", "scan_screenshots", ["expires_at"])

    op.create_table(
        "assistant_images",
        sa.Column("id", sa.String(length=36), nullable=False),
        sa.Column("user_id", sa.String(length=36), nullable=False),
        sa.Column("stored_name", sa.String(length=300), nullable=False),
        sa.Column("content_type", sa.String(length=40), nullable=False),
        sa.Column("size_bytes", sa.Integer(), nullable=False),
        sa.Column("width", sa.Integer(), nullable=False),
        sa.Column("height", sa.Integer(), nullable=False),
        sa.Column("created_at", sa.DateTime(), nullable=False),
        sa.Column("expires_at", sa.DateTime(), nullable=False),
        sa.ForeignKeyConstraint(["user_id"], ["users.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index("ix_assistant_images_user_id", "assistant_images", ["user_id"])
    op.create_index("ix_assistant_images_expires_at", "assistant_images", ["expires_at"])

    op.create_table(
        "assistant_image_usage",
        sa.Column("id", sa.String(length=36), nullable=False),
        sa.Column("user_id", sa.String(length=36), nullable=False),
        sa.Column("day", sa.Date(), nullable=False),
        sa.Column("used", sa.Integer(), nullable=False),
        sa.ForeignKeyConstraint(["user_id"], ["users.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("user_id", "day", name="uq_assistant_image_usage_user_day"),
    )
    op.create_index("ix_assistant_image_usage_user_id", "assistant_image_usage", ["user_id"])


def downgrade() -> None:
    op.drop_index("ix_assistant_image_usage_user_id", table_name="assistant_image_usage")
    op.drop_table("assistant_image_usage")
    op.drop_index("ix_assistant_images_expires_at", table_name="assistant_images")
    op.drop_index("ix_assistant_images_user_id", table_name="assistant_images")
    op.drop_table("assistant_images")
    op.drop_index("ix_scan_screenshots_expires_at", table_name="scan_screenshots")
    op.drop_index("ix_scan_screenshots_user_id", table_name="scan_screenshots")
    op.drop_index("ix_scan_screenshots_scan_id", table_name="scan_screenshots")
    op.drop_table("scan_screenshots")
