"""Apply row-level security to every table present at the final schema head.

Revision ID: 20261210_rls_all
Revises: 20261210_media
"""
from __future__ import annotations

from alembic import op

revision = "20261210_rls_all"
down_revision = "20261210_media"
branch_labels = None
depends_on = None


def upgrade() -> None:
    # Later migrations added lesson_videos, legal_acceptances, auth_identities,
    # scan_screenshots and assistant_images after the original RLS migration.
    # Re-run this at the final schema head so no application table is missed.
    if op.get_bind().dialect.name != "postgresql":
        return

    op.execute(
        """
        DO $$
        DECLARE table_name text;
        BEGIN
            FOR table_name IN
                SELECT c.relname
                FROM pg_class AS c
                JOIN pg_namespace AS n ON n.oid = c.relnamespace
                WHERE n.nspname = 'public'
                  AND c.relkind IN ('r', 'p')
            LOOP
                EXECUTE format(
                    'ALTER TABLE %I.%I ENABLE ROW LEVEL SECURITY',
                    'public',
                    table_name
                );
            END LOOP;
        END
        $$;
        """
    )


def downgrade() -> None:
    if op.get_bind().dialect.name != "postgresql":
        return

    # Restore the exact pre-migration state for tables created after the
    # original 20261209_rls migration. That earlier migration owns RLS on
    # tables that existed before this final pass.
    op.execute(
        """
        DO $$
        DECLARE table_name text;
        BEGIN
            FOR table_name IN
                SELECT c.relname
                FROM pg_class AS c
                JOIN pg_namespace AS n ON n.oid = c.relnamespace
                WHERE n.nspname = 'public'
                  AND c.relkind IN ('r', 'p')
                  AND c.relname IN (
                    'lesson_videos',
                    'legal_acceptances',
                    'auth_identities',
                    'scan_screenshots',
                    'assistant_images',
                    'assistant_image_usage'
                  )
            LOOP
                EXECUTE format(
                    'ALTER TABLE %I.%I DISABLE ROW LEVEL SECURITY',
                    'public',
                    table_name
                );
            END LOOP;
        END
        $$;
        """
    )
