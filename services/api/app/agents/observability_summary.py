from __future__ import annotations

from pydantic import BaseModel, Field

from app.agents.common import AgentExecutionResult, AgentUsageSnapshot, run_with_retry
from app.core.config import settings


class ObservabilityIssueSummary(BaseModel):
    summary: str = Field(description="A very short phrase describing what the issue was about.")


def maybe_generate_issue_summary(
    *,
    title: str,
    summary: str,
    probable_cause: str,
    owner_team: str,
    severity: str,
) -> AgentExecutionResult[ObservabilityIssueSummary]:
    if not settings.openai_api_key:
        return AgentExecutionResult()

    from openai.types.shared import Reasoning
    from agents import Agent, ModelSettings, Runner

    instructions = (
        "Write a micro-summary for an incident observability table. "
        "Keep it under 8 words. "
        "Use plain operational English. "
        "Describe what happened, not the remediation. "
        "Do not include IDs, punctuation-heavy text, or filler."
    )
    prompt = (
        f"Title: {title}\n"
        f"Summary: {summary}\n"
        f"Probable cause: {probable_cause}\n"
        f"Owner team: {owner_team}\n"
        f"Severity: {severity}\n"
        "Return the structured micro-summary."
    )

    try:
        agent = Agent(
            name="ASC Observability Summary Agent",
            instructions=instructions,
            model=settings.openai_model_triage,
            output_type=ObservabilityIssueSummary,
            model_settings=ModelSettings(
                reasoning=Reasoning(effort="low"),
                verbosity="low",
            ),
        )
        run_result = run_with_retry(lambda: Runner.run_sync(agent, input=prompt, max_turns=3), timeout_seconds=12, attempts=2)
        result = run_result.value
        usage = getattr(getattr(result, "context_wrapper", None), "usage", None)
        usage_snapshot = AgentUsageSnapshot(
            model=settings.openai_model_triage,
            requests=getattr(usage, "requests", 0) or 0,
            input_tokens=getattr(usage, "input_tokens", 0) or 0,
            output_tokens=getattr(usage, "output_tokens", 0) or 0,
            total_tokens=getattr(usage, "total_tokens", 0) or 0,
        )
        if isinstance(result.final_output, ObservabilityIssueSummary):
            return AgentExecutionResult(output=result.final_output, usage=usage_snapshot, meta=run_result.meta)
        return AgentExecutionResult(
            usage=usage_snapshot,
            meta=run_result.meta,
            error="Observability summary returned an unexpected payload.",
        )
    except Exception as exc:
        return AgentExecutionResult(error=str(exc))
