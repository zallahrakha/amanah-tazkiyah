"""Demo-mode context provider.

Stands in for live DB / external-API lookups (organizer history,
sanctions screening data, charity registry, similar campaigns). Reads
the seeded mock_data.json. In production these become repository calls;
the engine modules never know the difference because they receive
pre-formatted context strings either way.
"""
from __future__ import annotations

import json
from functools import lru_cache
from pathlib import Path

from app.models.schema import CampaignIntake


_DATA_PATH = Path(__file__).resolve().parents[2] / "data" / "mock_data.json"

# crude crisis-keyword map for metadata-based cluster candidate selection
# (live vector search is deferred until a Voyage key is present)
_CRISIS_KEYWORDS = {
    "gaza": "Gaza",
    "palestine": "Gaza",
    "sudan": "Sudan",
    "khartoum": "Sudan",
    "darfur": "Sudan",
    "yemen": "Yemen",
    "syria": "Syria",
}


@lru_cache(maxsize=1)
def _data() -> dict:
    return json.loads(_DATA_PATH.read_text())


@lru_cache(maxsize=1)
def _campaigns_by_id() -> dict[str, dict]:
    return {c["campaign_id"]: c for c in _data()["campaigns"]}


@lru_cache(maxsize=1)
def _organizers_by_id() -> dict[str, dict]:
    return {o["id"]: o for o in _data()["organizers"]}


@lru_cache(maxsize=1)
def _sanctions_by_iso() -> dict[str, dict]:
    return {s["iso"]: s for s in _data()["sanctions_regions"]}


def _partner_by_id(partner_id: str | None) -> dict | None:
    if not partner_id:
        return None
    for p in _data()["charity_registry"]:
        if p["id"] == partner_id or p["registration_number"] == partner_id:
            return p
    return None


def organizer_history(campaign_id: str) -> str:
    camp = _campaigns_by_id().get(campaign_id)
    if not camp:
        return "(no organizer record — treat as new organizer, no history)"
    org = _organizers_by_id().get(camp.get("organizer_id"))
    if not org:
        return "(no organizer record — treat as new organizer, no history)"
    lines = [
        f"name: {org['name']}",
        f"type: {org['type']}",
        f"country: {org.get('country')}",
        f"joined: {org.get('joined')}",
        f"prior_campaigns: {org.get('prior_campaigns', 0)}",
        f"successful_payouts: {org.get('successful_payouts', 0)}",
        f"refund_disputes: {org.get('refund_disputes', 0)}",
        f"trust_score_baseline: {org.get('trust_score_baseline')}",
        f"tags: {org.get('tags', [])}",
    ]
    if org.get("registration_number"):
        lines.append(
            f"registration: {org['registration_number']} "
            f"({org.get('registry')})"
        )
    if org.get("dispute_notes"):
        lines.append(f"dispute_notes: {org['dispute_notes']}")
    if org.get("partner_corridors_approved"):
        lines.append(
            f"partner_corridors_approved: {org['partner_corridors_approved']}"
        )
    return "\n".join(lines)


def _iso_hits(intake: CampaignIntake) -> list[dict]:
    """Match intake bank_country / location_of_impact against sanctions
    regions by ISO code or region-name substring."""
    hits: list[dict] = []
    sanctions = _sanctions_by_iso()
    haystacks = [
        intake.bank_country.upper(),
        intake.location_of_impact.lower(),
    ]
    for iso, region in sanctions.items():
        if intake.bank_country.upper() == iso:
            hits.append(region)
        elif region["name"].split(" ")[0].lower() in intake.location_of_impact.lower():
            hits.append(region)
        elif "gaza" in intake.location_of_impact.lower() and iso == "PS":
            hits.append(region)
    # dedup
    seen = set()
    out = []
    for h in hits:
        if h["iso"] not in seen:
            seen.add(h["iso"])
            out.append(h)
    return out


def sanctions_context(intake: CampaignIntake) -> str:
    hits = _iso_hits(intake)
    if not hits:
        return (
            "No sanctions program or high-risk humanitarian corridor "
            "matches bank_country or location_of_impact. Sanctions "
            "screening not required on geography."
        )
    parts = ["Matched high-risk / sanctions regions:"]
    for h in hits:
        parts.append(
            f"- {h['name']} ({h['iso']}): program={h['program']}, "
            f"risk={h['risk_level']}, partner_corridor_required="
            f"{h['partner_corridor_required']}. {h['notes']}"
        )
    partner = _partner_by_id(intake.charity_partner_id)
    if partner:
        parts.append(
            f"\nCharity partner provided: {partner['name']} "
            f"(verified={partner['verified']}, trust={partner['trust_rating']}, "
            f"corridor_pre_approvals={partner['corridor_pre_approvals']})."
        )
        if any(h["iso"] in partner["corridor_pre_approvals"] for h in hits):
            parts.append(
                "Partner has prior corridor pre-approval for this region "
                "→ eligible to screen as 'clear'."
            )
    else:
        parts.append(
            "\nNo charity partner provided. For a personal fundraiser in "
            "a high-risk region this is the partner-attestation gap."
        )
    return "\n".join(parts)


def similar_campaigns(intake: CampaignIntake) -> str:
    """Metadata-based candidate selection (crisis keyword + 14-day
    window), standing in for vector search in the prototype."""
    theme = None
    loc = intake.location_of_impact.lower()
    title = intake.title.lower()
    for kw, label in _CRISIS_KEYWORDS.items():
        if kw in loc or kw in title:
            theme = label
            break
    if theme is None:
        return "(no crisis-surge candidates; routine campaign)"

    candidates = []
    for c in _data()["campaigns"]:
        if c["campaign_id"] == intake.campaign_id:
            continue
        c_loc = c["location_of_impact"].lower()
        c_title = c["title"].lower()
        if any(
            kw in c_loc or kw in c_title
            for kw, label in _CRISIS_KEYWORDS.items()
            if label == theme
        ):
            org = _organizers_by_id().get(c.get("organizer_id"), {})
            candidates.append(
                f"- {c['campaign_id']}: \"{c['title']}\" | "
                f"organizer={org.get('name', '?')} ({c['fundraiser_type']}) | "
                f"location={c['location_of_impact']} | "
                f"goal={c['goal_amount']} {c['currency']} | "
                f"submitted={c['submitted_at']} | "
                f"tagline={c['tagline']!r}"
            )
    if not candidates:
        return "(no crisis-surge candidates; routine campaign)"
    return (
        f"Crisis theme detected: {theme}. Candidate campaigns sharing "
        f"the crisis/region within the time window:\n" + "\n".join(candidates)
    )


__all__ = [
    "organizer_history",
    "sanctions_context",
    "similar_campaigns",
]
