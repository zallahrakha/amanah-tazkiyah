"""One-shot bootstrap for a fresh database.

Applies schema.sql, stamps Alembic, seeds reference data, and (optionally)
runs the engine over all 12 mock campaigns. Designed to be run once
against a fresh Railway/Supabase Postgres after migration:

    railway run python -m scripts.bootstrap            # schema + seed only
    railway run python -m scripts.bootstrap --process  # also process_all

The schema apply uses a raw asyncpg connection (skipping prepared
statements) to handle the multi-statement DDL in initial_schema.sql.
"""
from __future__ import annotations

import argparse
import asyncio
import sys
from pathlib import Path

import asyncpg

from app.config import settings


BACKEND_ROOT = Path(__file__).resolve().parents[1]
SCHEMA_PATH = BACKEND_ROOT / "alembic" / "initial_schema.sql"


def _to_asyncpg_dsn(url: str) -> str:
    # SQLAlchemy URL → asyncpg DSN
    return url.replace("postgresql+asyncpg://", "postgresql://").replace(
        "postgres+asyncpg://", "postgres://"
    )


async def apply_schema(dsn: str) -> bool:
    """Returns True if schema was freshly applied, False if it already
    existed (so the caller knows whether to stamp at baseline)."""
    print("→ applying schema.sql …", flush=True)
    conn = await asyncpg.connect(dsn)
    try:
        existing = await conn.fetchval(
            "SELECT to_regclass('public.campaigns')"
        )
        if existing:
            print("  schema already present, skipping", flush=True)
            return False
        await conn.execute(SCHEMA_PATH.read_text())
        print("  schema applied", flush=True)
        return True
    finally:
        await conn.close()


async def _run(*cmd: str) -> None:
    proc = await asyncio.create_subprocess_exec(*cmd, cwd=str(BACKEND_ROOT))
    await proc.wait()
    if proc.returncode != 0:
        raise SystemExit(f"{cmd[0]} failed: rc={proc.returncode}")


async def alembic_align(fresh: bool) -> None:
    """Bring alembic_version into sync with reality.

    fresh=True (we just applied schema.sql): stamp at the baseline so
    alembic knows the initial schema is in place, then upgrade to head
    to apply any later deltas (e.g. 0002_record_json).

    fresh=False (DB already had tables): if alembic_version exists,
    just upgrade head; otherwise stamp at baseline first (handles
    DBs created before the alembic_version table existed)."""
    dsn = _to_asyncpg_dsn(settings.database_url)
    conn = await asyncpg.connect(dsn)
    try:
        has_version = await conn.fetchval(
            "SELECT to_regclass('public.alembic_version')"
        )
    finally:
        await conn.close()

    if fresh or not has_version:
        print("→ stamping alembic at 0001_initial_schema …", flush=True)
        await _run("alembic", "stamp", "0001_initial_schema")

    print("→ alembic upgrade head …", flush=True)
    await _run("alembic", "upgrade", "head")


async def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--process",
        action="store_true",
        help="After seeding, run the engine over all 12 mock campaigns.",
    )
    parser.add_argument(
        "--skip-schema", action="store_true",
        help="Skip schema apply (assumes DB already initialized).",
    )
    args = parser.parse_args()

    dsn = _to_asyncpg_dsn(settings.database_url)

    if args.skip_schema:
        fresh = False
    else:
        fresh = await apply_schema(dsn)
    await alembic_align(fresh=fresh)

    print("→ seeding organizers/campaigns/registry/sanctions …", flush=True)
    from app.db.seed import seed
    await seed()

    if args.process:
        print("→ running engine over all 12 mock campaigns …", flush=True)
        from scripts.process_all import main as process_all_main
        await process_all_main()

    print("✓ bootstrap complete", flush=True)
    return 0


if __name__ == "__main__":
    sys.exit(asyncio.run(main()))
