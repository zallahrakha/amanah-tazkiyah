"""initial schema from schema.sql

Revision ID: 0001_initial_schema
Revises:
Create Date: 2026-05-22

The initial schema (alembic/initial_schema.sql, mirrored from the design
artifact at repo-root schema.sql) is applied directly with psql, because
schema.sql contains multi-statement DDL with `$$`-delimited functions
that asyncpg cannot run via prepared statements. Bootstrap is:

    docker exec -i amanah_pg psql -U postgres -d amanah_tazkiyah \
        < alembic/initial_schema.sql
    alembic stamp head

Subsequent migrations track deltas from this baseline normally.
"""
from alembic import op  # noqa: F401


revision = "0001_initial_schema"
down_revision = None
branch_labels = None
depends_on = None


def upgrade() -> None:
    # Baseline applied out-of-band via psql; see module docstring.
    pass


def downgrade() -> None:
    op.execute("DROP SCHEMA public CASCADE")
    op.execute("CREATE SCHEMA public")
    op.execute("GRANT ALL ON SCHEMA public TO postgres")
    op.execute("GRANT ALL ON SCHEMA public TO public")
