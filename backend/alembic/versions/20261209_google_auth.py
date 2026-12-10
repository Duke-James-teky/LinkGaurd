"""Add Google sign-in identities and allow passwordless accounts.

Revision ID: 20261209_google_auth
Revises: 20261209_legal
"""
from __future__ import annotations

import sqlalchemy as sa
from alembic import op

revision = "20261209_google_auth"
down_revision = "20261209_legal"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "auth_identities",
        sa.Column("id", sa.String(length=36), nullable=False),
        sa.Column("user_id", sa.String(length=36), nullable=False),
        sa.Column("provider", sa.String(length=20), nullable=False),
        sa.Column("provider_subject", sa.String(length=255), nullable=False),
        sa.Column("provider_email", sa.String(length=320), nullable=True),
        sa.Column("created_at", sa.DateTime(), nullable=False),
        sa.Column("updated_at", sa.DateTime(), nullable=False),
        sa.ForeignKeyConstraint(["user_id"], ["users.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint(
            "provider", "provider_subject", name="uq_auth_identities_provider_subject"
        ),
        sa.UniqueConstraint("user_id", "provider", name="uq_auth_identities_user_provider"),
    )
    op.create_index(
        "ix_auth_identities_user_id", "auth_identities", ["user_id"], unique=False
    )

    # Accounts created through Google have no local password. Existing rows keep
    # their hashes, so password login and password reset keep working unchanged.
    with op.batch_alter_table("users") as batch:
        batch.alter_column(
            "password_hash", existing_type=sa.String(length=255), nullable=True
        )


def downgrade() -> None:
    # Accounts without a password cannot satisfy NOT NULL. They are removed
    # before the column is tightened so the downgrade cannot corrupt other data.
    op.execute(
        "DELETE FROM users WHERE password_hash IS NULL OR password_hash = ''"
    )
    with op.batch_alter_table("users") as batch:
        batch.alter_column(
            "password_hash", existing_type=sa.String(length=255), nullable=False
        )
    op.drop_index("ix_auth_identities_user_id", table_name="auth_identities")
    op.drop_table("auth_identities")
