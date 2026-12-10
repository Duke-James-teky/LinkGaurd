"""Add curated lesson videos for the Learn Center.

Revision ID: 20261209_learning
Revises: 20261209_rls
"""
from __future__ import annotations

from alembic import op
import sqlalchemy as sa

revision = "20261209_learning"
down_revision = "20261209_rls"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "lesson_videos",
        sa.Column("id", sa.String(length=36), nullable=False),
        sa.Column("article_id", sa.String(length=36), nullable=False),
        sa.Column("title", sa.String(length=200), nullable=False),
        sa.Column("channel", sa.String(length=120), nullable=False),
        sa.Column("youtube_id", sa.String(length=20), nullable=False),
        sa.Column("description", sa.Text(), nullable=False, server_default=""),
        sa.Column("topic", sa.String(length=120), nullable=False, server_default=""),
        sa.Column("duration_label", sa.String(length=20), nullable=True),
        sa.Column("order_index", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("is_published", sa.Boolean(), nullable=False, server_default=sa.true()),
        sa.Column("verified_at", sa.DateTime(), nullable=True),
        sa.Column("created_at", sa.DateTime(), nullable=False),
        sa.Column("updated_at", sa.DateTime(), nullable=False),
        sa.ForeignKeyConstraint(["article_id"], ["education_articles.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index("ix_lesson_videos_article_id", "lesson_videos", ["article_id"])
    op.create_index(
        "ix_videos_article_published", "lesson_videos", ["article_id", "is_published"]
    )


def downgrade() -> None:
    op.drop_index("ix_videos_article_published", table_name="lesson_videos")
    op.drop_index("ix_lesson_videos_article_id", table_name="lesson_videos")
    op.drop_table("lesson_videos")
