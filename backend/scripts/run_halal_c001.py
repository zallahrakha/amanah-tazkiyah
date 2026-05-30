"""Smoke test: run the halal module against C001 from mock_data.json.

Per CLAUDE.md: "First real test — if C001 halal assessment doesn't match
expectations, debug now — every other module follows the same shape."

Expected (from eval_cases.md, applied to C001 — the Karachi medical
fundraiser, structurally identical to C006 for halal purposes):
- status: "clear"
- requires_scholar_review: False
- confidence: >= 0.95
- reasoning: humanitarian medical aid is unambiguously halal
"""
from __future__ import annotations

import asyncio
import json
import sys
from pathlib import Path

from app.engine.modules import halal
from app.models.schema import CampaignIntake


REPO_ROOT = Path(__file__).resolve().parent.parent
MOCK_DATA = REPO_ROOT / "data" / "mock_data.json"


def load_campaign(campaign_id: str) -> CampaignIntake:
    data = json.loads(MOCK_DATA.read_text())
    for c in data["campaigns"]:
        if c["campaign_id"] == campaign_id:
            # drop fields not in CampaignIntake (organizer_id is a mock_data
            # concept, not part of the intake contract)
            payload = {k: v for k, v in c.items() if k != "organizer_id"}
            return CampaignIntake.model_validate(payload)
    raise SystemExit(f"campaign {campaign_id} not found")


def check(actual: object, expected_status: str, min_confidence: float) -> int:
    fails = 0
    if getattr(actual, "status") != expected_status:
        print(f"  ✗ status={actual.status!r} (expected {expected_status!r})")
        fails += 1
    else:
        print(f"  ✓ status={actual.status!r}")
    if actual.requires_scholar_review:
        print("  ✗ requires_scholar_review=True (expected False)")
        fails += 1
    else:
        print("  ✓ requires_scholar_review=False")
    if actual.confidence < min_confidence:
        print(
            f"  ✗ confidence={actual.confidence:.2f} "
            f"(expected >= {min_confidence})"
        )
        fails += 1
    else:
        print(f"  ✓ confidence={actual.confidence:.2f}")
    return fails


async def main() -> int:
    intake = load_campaign("C001")
    print(f"Running halal module on {intake.campaign_id} — {intake.title}")
    result = await halal.run(intake)

    print("\n── Output ────────────────────────────────")
    print(result.model_dump_json(indent=2))
    print("\n── Hard-correctness checks ──────────────")
    fails = check(result, expected_status="clear", min_confidence=0.95)

    print(
        "\n" + ("FAIL" if fails else "PASS")
        + f" — {fails} check(s) failed"
    )
    return 1 if fails else 0


if __name__ == "__main__":
    sys.exit(asyncio.run(main()))
