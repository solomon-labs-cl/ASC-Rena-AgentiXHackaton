from __future__ import annotations

import json
from typing import Literal

from pydantic import BaseModel, Field

from app.agents.common import AgentExecutionResult, AgentUsageSnapshot, run_with_retry
from app.core.config import settings
from app.services.support_config import get_resolved_support_prompt


class SupportDecision(BaseModel):
    intent: Literal["create_issue", "check_status", "clarify"] = Field(
        description="Primary next action for the support assistant."
    )
    response_message: str = Field(description="Brief assistant reply for the user.")
    title: str | None = Field(default=None, description="Issue title when an issue should be created.")
    affected_area: str | None = Field(default=None, description="Best-fit area such as Checkout or Orders.")
    affected_service: str | None = Field(default=None, description="Likely affected service.")
    severity_hint: str | None = Field(default=None, description="Low, Medium, High, or Critical.")
    issue_reference: str | None = Field(default=None, description="Tracking or ticket reference if present.")
    tags: list[str] = Field(default_factory=list, description="Short tags for this issue.")


def _render_support_context_instructions(
    retrieved_context: list[dict[str, str | list[str]]] | None,
) -> str:
    if not retrieved_context:
        return ""

    lines = [
        "Active governance context:",
    ]
    for entry in retrieved_context[:4]:
        title = str(entry.get("title", "Untitled context")).strip()
        tags = ", ".join(str(tag) for tag in entry.get("tags", [])[:4]) or "none"
        snippet = str(entry.get("snippet", "")).strip()
        if len(snippet) > 320:
            snippet = f"{snippet[:317].rstrip()}..."
        lines.append(f"- {title} | tags: {tags} | guidance: {snippet}")
    return "\n".join(lines)


def maybe_run_support_agent(
    *,
    message: str,
    shortcut: str | None = None,
    issue_reference: str | None = None,
    conversation_history: list[dict[str, str]] | None = None,
    known_reporter_email: str | None = None,
    known_order_reference: str | None = None,
    known_problem_description: str | None = None,
    retrieved_context: list[dict[str, str | list[str]]] | None = None,
) -> AgentExecutionResult[SupportDecision]:
    if not settings.openai_api_key:
        return AgentExecutionResult()

    from openai.types.shared import Reasoning
    from agents import Agent, ModelSettings, Runner

    _profile, _presets, base_instructions = get_resolved_support_prompt()

    history_block = json.dumps(conversation_history or [], indent=2)
    has_prior_turns = bool(conversation_history)
    context_block = _render_support_context_instructions(retrieved_context)
    instructions = base_instructions
    if context_block:
        instructions = f"{base_instructions}\n\n{context_block}"
    prompt = (
        "Support request evaluation\n\n"
        f"Current user message:\n{message}\n\n"
        f"Shortcut hint: {shortcut or 'none'}\n"
        f"Issue reference hint: {issue_reference or 'none'}\n"
        f"Known reporter email: {known_reporter_email or 'unknown'}\n"
        f"Known order reference: {known_order_reference or 'unknown'}\n"
        f"Known problem description: {known_problem_description or 'unknown'}\n\n"
        f"Conversation already started: {'yes' if has_prior_turns else 'no'}\n\n"
        "Recent conversation history:\n"
        f"{history_block}\n\n"
        "Retrieved support context is already active in your instructions.\n\n"
        "Decide whether to clarify, check status, or create an issue. "
        "Use retrieved context and the active governance instructions. "
        "Treat this as one continuous conversation, not a fresh chat on every turn. "
        "Only greet or introduce yourself on the first assistant reply of a new conversation. "
        "If conversation already started is yes, do not greet again and do not reintroduce yourself. "
        "If the user is only greeting you or asking for help in general, respond naturally and ask what happened first. "
        "Do not ask for email and order number in the first reply unless there is already a concrete issue to work on. "
        "If required details are missing, ask only for the smallest missing detail. "
        "If enough information is already present, do not ask again. "
        "Email plus a concrete problem description is usually enough to open the issue. "
        "Treat order number and phone number as helpful enrichment, not a hard blocker, unless the conversation is only about status tracking. "
        "If the conversation already includes enough operational context to open the issue, choose create_issue instead of asking the user to repeat details. "
        "Avoid repeating the same template across turns. "
        "Vary your wording slightly while staying brief and professional. "
        "Return the structured support decision."
    )

    try:
        agent = Agent(
            name="ASC Support Assistant",
            instructions=instructions,
            model=settings.openai_model_triage,
            output_type=SupportDecision,
            model_settings=ModelSettings(
                reasoning=Reasoning(effort="low"),
                verbosity="low",
            ),
        )
        run_result = run_with_retry(lambda: Runner.run_sync(agent, prompt, max_turns=4), timeout_seconds=18, attempts=2)
        result = run_result.value
        usage = getattr(getattr(result, "context_wrapper", None), "usage", None)
        usage_snapshot = AgentUsageSnapshot(
            model=settings.openai_model_triage,
            requests=getattr(usage, "requests", 0) or 0,
            input_tokens=getattr(usage, "input_tokens", 0) or 0,
            output_tokens=getattr(usage, "output_tokens", 0) or 0,
            total_tokens=getattr(usage, "total_tokens", 0) or 0,
        )
        if isinstance(result.final_output, SupportDecision):
            return AgentExecutionResult(output=result.final_output, usage=usage_snapshot, meta=run_result.meta)
        return AgentExecutionResult(
            usage=usage_snapshot,
            meta=run_result.meta,
            error="Support assistant returned an unexpected payload.",
        )
    except Exception as exc:
        return AgentExecutionResult(error=str(exc))
