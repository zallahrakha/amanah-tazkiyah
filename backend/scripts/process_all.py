"""Process all seeded campaigns through the engine and persist records.

Populates the operator queue + auto-decision feed for the demo. Runs
campaigns concurrently in small batches to keep wall-clock reasonable
without hammering rate limits.

Run: python -m scripts.process_all
"""
from __future__ import annotations

import asyncio
import json
from pathlib import Path

from app.db.repositories import campaigns as campaign_repo
from app.db.repositories import records as record_repo
from app.db.session import SessionLocal
from app.engine.orchestration import process_intake
from app.models.schema import CampaignIntake

REPO_ROOT = Path(__file__).resolve().parents[1]
MOCK = REPO_ROOT / "data" / "mock_data.json"
# Sequential, with a pause between campaigns: tier-1 limits are 30K input
# tokens/min and 50 req/min. One campaign fans out to ~8 calls (~25K
# tokens) in a burst, so we space campaigns out and let the SDK's
# retry-after backoff absorb any overage.
BATCH = 1
INTER_CAMPAIGN_PAUSE_S = 45


async def _one(campaign: dict) -> tuple[str, str]:
    cid = campaign["campaign_id"]
    organizer_id = campaign.get("organizer_id", "ORG_003")
    intake = CampaignIntake.model_validate(
        {k: v for k, v in campaign.items() if k != "organizer_id"}
    )
    try:
        record = await process_intake(intake)
        async with SessionLocal() as s:
            await campaign_repo.ensure_campaign(s, intake, organizer_id)
            await record_repo.save_record(s, record)
        return cid, f"{record.state} / {record.routing.action}"
    except Exception as e:  # noqa: BLE001 — report and continue
        return cid, f"ERROR: {type(e).__name__}: {e}"


async def main() -> None:
    campaigns = json.loads(MOCK.read_text())["campaigns"]
    results: list[tuple[str, str]] = []
    for i in range(0, len(campaigns), BATCH):
        chunk = campaigns[i:i + BATCH]
        print(f"processing {[c['campaign_id'] for c in chunk]} ...", flush=True)
        chunk_results = await asyncio.gather(*(_one(c) for c in chunk))
        results.extend(chunk_results)
        for cid, outcome in chunk_results:
            print(f"  → {cid}: {outcome}", flush=True)
        if i + BATCH < len(campaigns):
            await asyncio.sleep(INTER_CAMPAIGN_PAUSE_S)

    print("\n── Results ─────────────────────────────")
    for cid, outcome in sorted(results):
        print(f"  {cid}: {outcome}")
    errors = [r for r in results if "ERROR" in r[1]]
    print(f"\n{len(results) - len(errors)}/{len(results)} processed OK")


if __name__ == "__main__":
    asyncio.run(main())
