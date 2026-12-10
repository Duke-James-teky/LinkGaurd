"""Enable row-level security on all LinkGuard public tables.

Revision ID: 20261209_rls
Revises: 20261209_phone_sms
"""
from __future__ import annotations

from alembic import op

revision = "20261209_rls"
down_revision = "20261209_phone_sms"
branch_labels = None
depends_on = None


def upgrade() -> None:
    # SQLite is used for local development and does not implement PostgreSQL RLS.
    if op.get_bind().dialect.name != "postgresql":
        return

    # LinkGuard accesses application data through the trusted FastAPI backend.
    # The browser does not use Supabase's Data API. Enabling RLS with no
    # anon/authenticated policies is therefore the safe default. The backend
    # connects as the database owner and bypasses RLS as intended.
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
                EXECUTE format('ALTER TABLE %I.%I ENABLE ROW LEVEL SECURITY', 'public', table_name);
            END LOOP;
        END
        $$;
        """
    )


def downgrade() -> None:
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
                EXECUTE format('ALTER TABLE %I.%I DISABLE ROW LEVEL SECURITY', 'public', table_name);
            END LOOP;
        END
        $$;
        """
    )
