"""Context assembly for each module.

For the prototype this is hybrid-lite: structured context (organizer
history, sanctions, similar campaigns) comes from mock_context; policy
excerpts come from the ingested corpus markdown. Live pgvector + Voyage
semantic search is wired behind `semantic_search` but returns [] until
a Voyage key is configured (CLAUDE.md gotcha #2 — the corpus is small
enough that brute force / pinned-policy reasoning suffices for the demo).
"""
from __future__ import annotations

from functools import lru_cache
from pathlib import Path

from app.config import settings
from app.engine import mock_context
from app.models.schema import CampaignIntake, Citation


_CORPUS_DIR = Path(__file__).resolve().parents[2] / "data" / "jurisprudence"


@lru_cache(maxsize=32)
def _corpus_file(relpath: str) -> str:
    path = _CORPUS_DIR / relpath
    if path.exists():
        return path.read_text()
    return f"(corpus file {relpath} not yet ingested)"


async def semantic_search(
    query: str,
    *,
    top_k: int = 5,
    madhhab: str | None = None,
    applies_to_category: str | None = None,
) -> list[Citation]:
    """Vector retrieval over jurisprudence_chunks. Deferred until a
    Voyage key exists; returns [] so dependent modules degrade to their
    pinned-policy reasoning rather than failing."""
    if not settings.voyage_api_key:
        return []
    # TODO: embed query with Voyage, cosine search jurisprudence_chunks
    # filtered by madhhab / applies_to_category, map rows -> Citation.
    return []


async def build_context_for_module(
    module: str,
    intake: CampaignIntake,
) -> dict:
    """Return the context each module's run() expects, keyed to that
    module's signature."""
    if module == "halal_assessor":
        return {"references": await semantic_search(
            f"halal permissibility of: {intake.title}", top_k=3
        )}

    if module == "zakat_assessor":
        return {"references": await semantic_search(
            f"zakat eligibility {intake.requested_zakat_category}: "
            f"{intake.zakat_funds_use_description or intake.title}",
            top_k=5,
        )}

    if module == "trust_assessor":
        return {
            "organizer_history": mock_context.organizer_history(intake.campaign_id),
            "sanctions_context": mock_context.sanctions_context(intake),
            "similar_past_campaigns": "(none flagged)",
        }

    if module == "content_quality_assessor":
        return {
            "guidelines": _corpus_file("tier1_launchgood/campaign_guidelines.md"),
            "mixed_eligibility_policy": _corpus_file(
                "tier1_launchgood/zakat_policy.md"
            ),
        }

    if module == "cluster_analyzer":
        return {"similar_campaigns": mock_context.similar_campaigns(intake)}

    if module == "info_request_drafter":
        return {"policy_excerpts": _corpus_file(
            "tier1_launchgood/campaign_guidelines.md"
        )}

    return {}


__all__ = ["build_context_for_module", "semantic_search"]
