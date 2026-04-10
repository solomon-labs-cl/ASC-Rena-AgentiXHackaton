from __future__ import annotations

from pydantic import BaseModel, Field

from app.agents.common import AgentExecutionResult, AgentUsageSnapshot, run_with_retry
from app.agents.evidence import EvidenceExtraction
from app.core.config import settings
from app.agents.intake import IntakeDecision
from app.schemas.incident import IncidentCreate
from app.services.guardrails import allowed_owner_teams
from app.services.knowledge import RetrievalHit


class AgentTriageDecision(BaseModel):
    severity: str = Field(description="One of Low, Medium, High, or Critical.")
    owner_team: str = Field(description="The team that should own the incident.")
    summary: str = Field(description="A concise operational summary for the ticket.")
    probable_cause: str = Field(description="Most likely cause of the incident.")
    suggested_next_step: str = Field(description="The next operational action support should take.")
    suggested_runbook: str = Field(description="The runbook title that best matches the issue.")
    confidence: float = Field(ge=0.0, le=1.0, description="Confidence score between 0 and 1.")


def maybe_run_triage_agent(
    payload: IncidentCreate,
    intake: IntakeDecision | None,
    evidence: EvidenceExtraction | None,
    retrieval_hits: list[RetrievalHit],
    applied_rules: list[str],
) -> AgentExecutionResult[AgentTriageDecision]:
    if not settings.openai_api_key:
        return AgentExecutionResult()

    from openai.types.shared import Reasoning
    from agents import Agent, ModelSettings, Runner

    context_lines = []
    for hit in retrieval_hits[:5]:
        context_lines.append(
            f"- [{hit.source_type}] {hit.title}"
            f" | domain={hit.domain or 'General'}"
            f" | owner={hit.owner_team or 'Unknown'}"
            f" | snippet={hit.snippet}"
        )

    owner_candidates = [hit.owner_team for hit in retrieval_hits if hit.owner_team]
    allowed_teams = allowed_owner_teams()
    fallback_map = {
        "Checkout": "Checkout Ops",
        "Promotions": "Promotions Ops",
        "Orders": "Orders Platform",
        "Auth": "Identity",
        "Catalog": "Commerce Platform",
        "Cart": "Commerce Platform",
        "Media": "Commerce Platform",
    }
    domain_hint = evidence.suggested_domain if evidence and evidence.suggested_domain else (intake.suspected_domain if intake else (payload.affected_area or "Catalog"))
    default_owner = fallback_map.get(domain_hint, "Commerce Platform")

    instructions = (
        "You are the ASC Triage Agent for Luma Home. "
        "Classify incidents conservatively, prefer deterministic context already provided, "
        "and produce concise operations-ready outputs. "
        "Never invent teams or runbooks beyond the provided context unless required to complete triage. "
        f"Allowed owner teams: {', '.join(allowed_teams)}. "
        f"If no stronger ownership signal is present, default to {default_owner} for the current domain hint. "
        "summary must be under 18 words. "
        "probable_cause must be under 24 words. "
        "suggested_next_step must be under 16 words. "
        "suggested_runbook must be a short title, not a sentence. "
        "Prefer owner teams found in retrieved context first, then the allowed owner team mapped to the domain. "
        "Do not mention uncertainty in the summary field. "
        "Do not output generic teams like Engineering, Platform, or Support unless they appear in the allowed owner teams list."
    )
    input_text = (
        f"Incident title: {payload.title or 'Unavailable'}\n"
        f"Reporter description: {payload.description}\n"
        f"Affected service: {payload.affected_service or 'Unknown'}\n"
        f"Normalized summary: {intake.normalized_summary if intake else 'Unavailable'}\n"
        f"Normalized description: {intake.normalized_description if intake else 'Unavailable'}\n"
        f"Suspected domain from intake: {intake.suspected_domain if intake else 'Unavailable'}\n"
        f"Severity hint from intake: {intake.severity_hint if intake else 'Unavailable'}\n"
        f"Reported severity: {payload.reported_severity or 'Unavailable'}\n"
        f"Source: {payload.source or 'Unknown'}\n"
        f"Environment: {payload.environment or 'Unknown'}\n"
        f"Notes: {payload.notes or 'None'}\n"
        f"Evidence summary: {intake.evidence_summary if intake else 'Unavailable'}\n"
        f"Customer impact: {intake.customer_impact if intake else 'Unavailable'}\n"
        f"Suspicious instructions: {intake.suspicious_instructions if intake else False}\n"
        f"Extracted evidence summary: {evidence.evidence_summary if evidence else 'Unavailable'}\n"
        f"Extracted signals: {', '.join(evidence.extracted_signals) if evidence else 'Unavailable'}\n"
        f"Visible error text: {', '.join(evidence.visible_error_text) if evidence else 'Unavailable'}\n"
        f"Likely user action: {evidence.likely_user_action if evidence else 'Unavailable'}\n"
        f"Prompt injection suspected in evidence: {evidence.prompt_injection_suspected if evidence else False}\n"
        f"Affected area: {payload.affected_area or 'Unknown'}\n"
        f"Evidence type: {payload.evidence_type}\n"
        f"Allowed owner teams: {', '.join(allowed_teams)}\n"
        f"Owner candidates from retrieval: {', '.join(owner_candidates) if owner_candidates else 'none'}\n"
        f"Default owner for this domain: {default_owner}\n"
        f"Applied rules: {', '.join(applied_rules) if applied_rules else 'none'}\n"
        "Retrieved context:\n"
        f"{chr(10).join(context_lines) if context_lines else '- No retrieval hits were found.'}"
    )

    try:
        agent = Agent(
            name="ASC Triage Agent",
            instructions=instructions,
            model=settings.openai_model_triage,
            output_type=AgentTriageDecision,
            model_settings=ModelSettings(
                reasoning=Reasoning(effort="low"),
                verbosity="low",
            ),
        )
        run_result = run_with_retry(lambda: Runner.run_sync(agent, input=input_text, max_turns=6), timeout_seconds=18, attempts=2)
        result = run_result.value
        usage = getattr(getattr(result, "context_wrapper", None), "usage", None)
        usage_snapshot = AgentUsageSnapshot(
            model=settings.openai_model_triage,
            requests=getattr(usage, "requests", 0) or 0,
            input_tokens=getattr(usage, "input_tokens", 0) or 0,
            output_tokens=getattr(usage, "output_tokens", 0) or 0,
            total_tokens=getattr(usage, "total_tokens", 0) or 0,
        )
        if isinstance(result.final_output, AgentTriageDecision):
            return AgentExecutionResult(output=result.final_output, usage=usage_snapshot, meta=run_result.meta)
        return AgentExecutionResult(
            usage=usage_snapshot,
            meta=run_result.meta,
            error="Triage returned an unexpected payload.",
        )
    except Exception as exc:
        return AgentExecutionResult(error=str(exc))

    return AgentExecutionResult()
