"""Anthropic SDK wrapper that returns validated Pydantic instances.

Uses the tool-based structured-output pattern: the target Pydantic model
is exposed as a single tool, and we force `tool_choice` on it. The
tool_use input is then validated through the Pydantic class.

Supports prompt caching by accepting a list of system blocks, each
optionally marked `cache=True`. Used for the Zakat Policy block to
hold latency down on repeated Phase-1 runs.
"""
from __future__ import annotations

from dataclasses import dataclass
from typing import Type, TypeVar

import structlog
from anthropic import AsyncAnthropic
from pydantic import BaseModel, ValidationError

from app.config import settings


log = structlog.get_logger()

T = TypeVar("T", bound=BaseModel)


@dataclass
class SystemBlock:
    text: str
    cache: bool = False


_client: AsyncAnthropic | None = None


def get_client() -> AsyncAnthropic:
    global _client
    if _client is None:
        if not settings.anthropic_api_key:
            raise RuntimeError(
                "ANTHROPIC_API_KEY is not set; populate backend/.env"
            )
        # max_retries: the SDK honors the 429 retry-after header with
        # exponential backoff. Tier-1 token/min limits are tight, so give
        # it generous headroom to ride out per-minute windows.
        _client = AsyncAnthropic(api_key=settings.anthropic_api_key, max_retries=8)
    return _client


def _system_payload(blocks: list[SystemBlock]) -> list[dict]:
    out: list[dict] = []
    for b in blocks:
        block: dict = {"type": "text", "text": b.text}
        if b.cache:
            block["cache_control"] = {"type": "ephemeral"}
        out.append(block)
    return out


def _tool_for_model(model: Type[T]) -> dict:
    schema = model.model_json_schema()
    return {
        "name": f"emit_{model.__name__}",
        "description": (
            f"Emit a fully-populated {model.__name__}. All required "
            f"fields must be present; do not omit citations."
        ),
        "input_schema": schema,
    }


async def complete_structured(
    response_model: Type[T],
    system: list[SystemBlock] | str,
    user_message: str,
    *,
    model: str | None = None,
    max_tokens: int = 4096,
    temperature: float = 0.0,
) -> T:
    """Run a single-turn call that must produce a `response_model` instance.

    `system` can be a plain string (becomes one uncached block) or a list
    of SystemBlock entries when you want fine-grained caching.
    """
    if isinstance(system, str):
        system = [SystemBlock(text=system)]

    client = get_client()
    tool = _tool_for_model(response_model)
    model_id = model or settings.anthropic_model_sonnet

    log.info(
        "claude_call",
        model=model_id,
        response_model=response_model.__name__,
        system_blocks=len(system),
        cached_blocks=sum(1 for b in system if b.cache),
    )

    resp = await client.messages.create(
        model=model_id,
        max_tokens=max_tokens,
        temperature=temperature,
        system=_system_payload(system),
        tools=[tool],
        tool_choice={"type": "tool", "name": tool["name"]},
        messages=[{"role": "user", "content": user_message}],
    )

    tool_use = next(
        (b for b in resp.content if b.type == "tool_use"), None
    )
    if tool_use is None:
        raise RuntimeError(
            f"Model returned no tool_use block. stop_reason={resp.stop_reason}"
        )

    try:
        return response_model.model_validate(tool_use.input)
    except ValidationError as e:
        log.error(
            "structured_output_validation_failed",
            response_model=response_model.__name__,
            errors=e.errors(),
            raw=tool_use.input,
        )
        raise


__all__ = ["complete_structured", "SystemBlock", "get_client"]
