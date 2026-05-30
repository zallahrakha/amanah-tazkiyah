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


async def apply_schema(dsn: str) -> None:
    print("→ applying schema.sql …", flush=True)
    conn = await asyncpg.connect(dsn)
    try:
        existing = await conn.fetchval(
            "SELECT to_regclass('public.campaigns')"
        )
        if existing:
            print("  schema already present, skipping", flush=True)
            return
        await conn.execute(SCHEMA_PATH.read_text())
        print("  schema applied", flush=True)
    finally:
        await conn.close()


async def stamp_alembic() -> None:
    print("→ stamping alembic at head …", flush=True)
    proc = await asyncio.create_subprocess_exec(
        "alembic", "stamp", "head",
        cwd=str(BACKEND_ROOT),
    )
    await proc.wait()
    if proc.returncode != 0:
        raise SystemExit(f"alembic stamp failed: rc={proc.returncode}")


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

    if not args.skip_schema:
        await apply_schema(dsn)
        await stamp_alembic()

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
