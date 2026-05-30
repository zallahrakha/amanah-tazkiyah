"""Module 2: zakat_assessor — the heaviest Phase-1 module.

Pins the full LaunchGood Zakat Policy in context (prompt-cached) so the
model predicts what LG's Zakat Team would decide. Madhhab references
come from retrieval; the prompt also encodes the key per-school
positions so the module degrades gracefully when retrieval is empty.
"""
from __future__ import annotations

from functools import lru_cache
from pathlib import Path

from app.engine.claude_client import SystemBlock, complete_structured
from app.engine.prompts import ZAKAT_SYSTEM
from app.models.schema import Citation, CampaignIntake, ZakatAssessment


_POLICY_PATH = (
    Path(__file__).resolve().parents[2]
    / "data"
    / "jurisprudence"
    / "tier1_launchgood"
    / "zakat_policy.md"
)


@lru_cache(maxsize=1)
def _policy_text() -> str:
    if _POLICY_PATH.exists():
        return _POLICY_PATH.read_text()
    return (
        "(LaunchGood Zakat Policy text not yet ingested — reason from the "
        "category rules in the system prompt and mark lower confidence "
        "where the policy wording would be decisive.)"
    )


def _format_refs(refs: list[Citation] | None) -> str:
    if not refs:
        return "(no additional madhhab references retrieved)"
    return "\n".join(
        f"- {r.source_id} ({r.source_title}, {r.section or 'n/a'}): {r.quote!r}"
        for r in refs
    )


async def run(
    intake: CampaignIntake,
    references: list[Citation] | None = None,
) -> ZakatAssessment:
    system = [
        SystemBlock(text=ZAKAT_SYSTEM),
        # Pin + cache the policy: it is identical across every campaign,
        # so caching it holds Phase-1 wall clock down (CLAUDE.md gotcha #4).
        SystemBlock(
            text=(
                "<launchgood_zakat_policy>\n"
                f"{_policy_text()}\n"
                "</launchgood_zakat_policy>"
            ),
            cache=True,
        ),
    ]
    user_message = (
        "<campaign_intake>\n"
        f"{intake.model_dump_json(indent=2)}\n"
        "</campaign_intake>\n\n"
        "<additional_retrieved_references>\n"
        f"{_format_refs(references)}\n"
        "</additional_retrieved_references>"
    )
    return await complete_structured(
        response_model=ZakatAssessment,
        system=system,
        user_message=user_message,
        max_tokens=6144,
    )


__all__ = ["run"]
