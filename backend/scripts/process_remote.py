"""Hit POST /v1/campaigns on a remote backend for each mock campaign.

For populating a deployed backend's queue. Sequential with a pause
between campaigns to respect Anthropic tier-1 rate limits.

Usage:
    python -m scripts.process_remote https://backend-production-6c02.up.railway.app
"""
from __future__ import annotations

import asyncio
import json
import sys
from pathlib import Path

import httpx


REPO_ROOT = Path(__file__).resolve().parents[1]
MOCK = REPO_ROOT / "data" / "mock_data.json"
PAUSE_S = 45  # tier-1: 30K input tokens / min, 50 req / min


async def _post_one(client: httpx.AsyncClient, base: str, campaign: dict) -> str:
    cid = campaign["campaign_id"]
    organizer_id = campaign.get("organizer_id", "ORG_003")
    intake = {k: v for k, v in campaign.items() if k != "organizer_id"}
    body = {"intake": intake, "organizer_id": organizer_id}
    try:
        r = await client.post(f"{base}/v1/campaigns", json=body, timeout=180.0)
        if r.status_code >= 400:
            return f"{cid}: HTTP {r.status_code} — {r.text[:160]}"
        record = r.json()
        return f"{cid}: {record['state']} / {record['routing']['action']}"
    except Exception as e:  # noqa: BLE001
        return f"{cid}: ERROR {type(e).__name__}: {e}"


async def main() -> int:
    if len(sys.argv) < 2:
        print("usage: python -m scripts.process_remote <BASE_URL>", file=sys.stderr)
        return 2
    base = sys.argv[1].rstrip("/")
    campaigns = json.loads(MOCK.read_text())["campaigns"]

    async with httpx.AsyncClient() as client:
        for i, camp in enumerate(campaigns):
            print(f"[{i+1}/{len(campaigns)}] {camp['campaign_id']} ...", flush=True)
            result = await _post_one(client, base, camp)
            print(f"  → {result}", flush=True)
            if i < len(campaigns) - 1:
                await asyncio.sleep(PAUSE_S)

    print("done", flush=True)
    return 0


if __name__ == "__main__":
    sys.exit(asyncio.run(main()))
