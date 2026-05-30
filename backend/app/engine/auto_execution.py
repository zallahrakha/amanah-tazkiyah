"""Auto-execution dispatcher.

Fires the engine's autonomous action once routing has cleared it. Email
is mocked per CLAUDE.md (RESEND_API_KEY blank → log the body). The
mechanical-rule gate itself lives upstream in orchestration's defense-
in-depth check; by the time we get here the action is authorized.
"""
from __future__ import annotations

import structlog

from app.config import settings
from app.models.schema import CampaignIntelligenceRecord


log = structlog.get_logger()


def _mock_send_email(to_hint: str, subject: str, body: str) -> None:
    if settings_resend_configured():
        # Real send path intentionally omitted for the prototype.
        log.info("email_send_real_path_skipped", to=to_hint, subject=subject)
        return
    log.info(
        "email_mock_send",
        to=to_hint,
        subject=subject,
        body_preview=body[:280],
    )


def settings_resend_configured() -> bool:
    return bool(getattr(settings, "resend_api_key", ""))


async def dispatch_auto_action(record: CampaignIntelligenceRecord) -> None:
    """Execute the autonomous action indicated by the record's routing.

    Reversible by design: auto-sends carry a recall window; auto-
    approve/reject open appeal/review paths. Caller is responsible for
    persisting the record and writing the auto_decision_audit row.
    """
    action = record.routing.action
    log.info(
        "auto_action_dispatch",
        campaign_id=record.campaign_id,
        action=action,
        reasoning=record.routing.auto_execution_reasoning,
    )

    if action == "auto_approved":
        log.info("auto_approved", campaign_id=record.campaign_id)

    elif action == "auto_rejected":
        log.info("auto_rejected", campaign_id=record.campaign_id)

    elif action == "auto_info_request_sent":
        ir = record.pending_info_request
        if ir is None:
            log.warning(
                "auto_info_request_no_draft", campaign_id=record.campaign_id
            )
            return
        _mock_send_email(
            to_hint=f"organizer_of:{record.campaign_id}",
            subject="A quick request about your LaunchGood campaign",
            body=ir.draft_message,
        )
    else:
        log.warning(
            "auto_action_unknown",
            campaign_id=record.campaign_id,
            action=action,
        )


__all__ = ["dispatch_auto_action"]
