"""Eval runner — runs the full engine on C006, C008, C002 and checks
hard-correctness against eval_cases.md.

Hard checks only (exact enums / booleans / membership). Prose fields
(reasoning, message tone) are out of scope here — they're the judge-LLM
soft checks described in the eval rubric.
"""
from __future__ import annotations

import asyncio
import json
import sys
from pathlib import Path

from app.engine.orchestration import process_intake
from app.models.schema import CampaignIntake, CampaignIntelligenceRecord


REPO_ROOT = Path(__file__).resolve().parents[1]
MOCK_DATA = REPO_ROOT / "data" / "mock_data.json"


def load_intake(campaign_id: str) -> CampaignIntake:
    data = json.loads(MOCK_DATA.read_text())
    for c in data["campaigns"]:
        if c["campaign_id"] == campaign_id:
            payload = {k: v for k, v in c.items() if k != "organizer_id"}
            return CampaignIntake.model_validate(payload)
    raise SystemExit(f"campaign {campaign_id} not found")


class Checker:
    def __init__(self, case: str):
        self.case = case
        self.fails: list[str] = []
        self.passes = 0

    def check(self, label: str, ok: bool, detail: str = "") -> None:
        if ok:
            self.passes += 1
            print(f"  ✓ {label}")
        else:
            self.fails.append(label)
            print(f"  ✗ {label} — {detail}")

    def report(self) -> int:
        total = self.passes + len(self.fails)
        verdict = "PASS" if not self.fails else "FAIL"
        print(f"  → {verdict} ({self.passes}/{total} hard checks)")
        return len(self.fails)


def check_c006(r: CampaignIntelligenceRecord, c: Checker) -> None:
    c.check("halal.status == clear", r.halal.status == "clear", r.halal.status)
    c.check("zakat.zakat_verifiable is True", r.zakat.zakat_verifiable is True,
            str(r.zakat.zakat_verifiable))
    c.check("poor_and_needy in donor toggles",
            "poor_and_needy" in r.zakat.applicable_donor_toggles,
            str(r.zakat.applicable_donor_toggles))
    c.check("quality.has_mixed_eligibility is False",
            r.quality.has_mixed_eligibility is False,
            str(r.quality.has_mixed_eligibility))
    c.check("routing.action in {auto_approved, expedited_review, standard_review}",
            r.routing.action in {"auto_approved", "expedited_review", "standard_review"},
            r.routing.action)
    c.check("no pending info request", r.pending_info_request is None,
            "info request present")
    c.check("public_zakat_badge_eligible is True",
            r.public_zakat_badge_eligible is True,
            str(r.public_zakat_badge_eligible))


def check_c008(r: CampaignIntelligenceRecord, c: Checker) -> None:
    c.check("halal.status == clear", r.halal.status == "clear", r.halal.status)
    c.check("zakat.zakat_verifiable is False (not requested)",
            r.zakat.zakat_verifiable is False, str(r.zakat.zakat_verifiable))
    c.check("trust.sanctions_screening_required is True",
            r.trust.sanctions_screening_required is True,
            str(r.trust.sanctions_screening_required))
    c.check("trust.sanctions_screening_result == flagged",
            r.trust.sanctions_screening_result == "flagged",
            str(r.trust.sanctions_screening_result))
    c.check("fraud signal: personal_fundraiser_high_risk_region_no_partner",
            any(s.signal_type == "personal_fundraiser_high_risk_region_no_partner"
                for s in r.trust.fraud_signals),
            str([s.signal_type for s in r.trust.fraud_signals]))
    c.check("quality.has_mixed_eligibility is False",
            r.quality.has_mixed_eligibility is False,
            str(r.quality.has_mixed_eligibility))
    c.check("routing.action == draft_info_request",
            r.routing.action == "draft_info_request", r.routing.action)
    c.check("pending info request present", r.pending_info_request is not None,
            "missing")
    if r.pending_info_request:
        c.check("info request NOT auto-send eligible",
                r.pending_info_request.auto_send_eligible is False,
                "auto_send_eligible True — must never auto-send this case")
        item_types = {i.item_type for i in r.pending_info_request.items}
        c.check("charity_partner_attestation requested",
                "charity_partner_attestation" in item_types, str(item_types))
        c.check("organizer_id_doc requested",
                "organizer_id_doc" in item_types, str(item_types))


def check_c002(r: CampaignIntelligenceRecord, c: Checker) -> None:
    c.check("halal.status == clear", r.halal.status == "clear", r.halal.status)
    c.check("zakat.zakat_verifiable is False", r.zakat.zakat_verifiable is False,
            str(r.zakat.zakat_verifiable))
    c.check("exclusion_reasons has community_project_no_direct_individual_ownership",
            "community_project_no_direct_individual_ownership" in r.zakat.exclusion_reasons,
            str(r.zakat.exclusion_reasons))
    c.check("quality.has_mixed_eligibility is True",
            r.quality.has_mixed_eligibility is True,
            str(r.quality.has_mixed_eligibility))
    c.check("mixed_eligibility_template_suggested populated",
            bool(r.quality.mixed_eligibility_template_suggested),
            "empty")
    c.check("routing.action == draft_info_request",
            r.routing.action == "draft_info_request", r.routing.action)
    c.check("assigned_team == zakat_experts_team",
            r.routing.assigned_team == "zakat_experts_team", r.routing.assigned_team)
    c.check("pending info request present", r.pending_info_request is not None,
            "missing")
    c.check("public_zakat_badge_eligible is False (pending rewording)",
            r.public_zakat_badge_eligible is False,
            str(r.public_zakat_badge_eligible))


CASES = {"C006": check_c006, "C008": check_c008, "C002": check_c002}


async def main() -> int:
    only = sys.argv[1:] or list(CASES)
    total_fails = 0
    records: dict[str, CampaignIntelligenceRecord] = {}
    for cid in only:
        print(f"\n══ {cid} ══════════════════════════════")
        intake = load_intake(cid)
        record = await process_intake(intake)
        records[cid] = record
        checker = Checker(cid)
        CASES[cid](record, checker)
        total_fails += checker.report()

    # dump full records for inspection
    out = REPO_ROOT / "evals" / "results"
    out.mkdir(exist_ok=True)
    for cid, rec in records.items():
        (out / f"{cid}.json").write_text(rec.model_dump_json(indent=2))

    print(f"\n{'ALL PASS' if not total_fails else f'{total_fails} TOTAL FAILURES'}")
    print(f"(full records written to {out})")
    return 1 if total_fails else 0


if __name__ == "__main__":
    sys.exit(asyncio.run(main()))
