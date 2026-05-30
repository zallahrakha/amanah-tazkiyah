"""Module 8: info_response_validator (response-time).

Runs when an organizer submits a response to a PendingInfoRequest.
Produces per-item validation, dotted-path record field updates, and an
optional follow-up draft.
"""
from __future__ import annotations

from app.engine.claude_client import complete_structured
from app.engine.prompts import INFO_RESPONSE_VALIDATOR_SYSTEM
from app.models.schema import InfoResponse, PendingInfoRequest


async def run(
    original_request: PendingInfoRequest,
    *,
    organizer_message: str,
    attachments: str = "(no attachments)",
    policy_excerpts: str = "(no policy excerpts retrieved)",
) -> InfoResponse:
    user_message = (
        f"<original_request>{original_request.model_dump_json()}</original_request>\n"
        "<organizer_response>\n"
        f"  <message>{organizer_message}</message>\n"
        f"  <attachments>\n{attachments}\n  </attachments>\n"
        "</organizer_response>\n"
        f"<launchgood_policy_excerpts>\n{policy_excerpts}\n</launchgood_policy_excerpts>"
    )
    return await complete_structured(
        response_model=InfoResponse,
        system=INFO_RESPONSE_VALIDATOR_SYSTEM,
        user_message=user_message,
        max_tokens=4096,
    )


__all__ = ["run"]
