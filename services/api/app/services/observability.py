from __future__ import annotations

import json
from statistics import median
from uuid import uuid4

from prometheus_client import Counter, Histogram
from sqlalchemy.orm import Session

from app.core.config import settings
from app.models.audit import AuditEvent
from app.models.observability import IncidentObservabilityRun
from app.schemas.observability import (
    ObservabilityProcessingSummary,
    ObservabilityRunRecord,
    ObservabilitySafetySummary,
    ObservabilitySummary,
)

incident_stage_duration_ms = Histogram(
    "incident_stage_duration_ms",
    "Stage execution time for incident runtime steps in milliseconds.",
    ["stage"],
    buckets=(10, 50, 100, 250, 500, 1000, 2000, 4000, 8000, 12000),
)
incident_runtime_duration_ms = Histogram(
    "incident_runtime_duration_ms",
    "Total runtime duration for incident processing in milliseconds.",
    buckets=(100, 250, 500, 1000, 2000, 4000, 8000, 12000, 20000),
)
incident_retrieval_hits = Histogram(
    "incident_retrieval_hits",
    "Number of retrieval hits used during incident triage.",
    buckets=(0, 1, 2, 3, 5, 8, 13),
)
incident_estimated_cost_usd_total = Counter(
    "incident_estimated_cost_usd_total",
    "Estimated total LLM cost in USD across all incident runs.",
)
incident_llm_requests_total = Counter(
    "incident_llm_requests_total",
    "Total number of LLM requests issued across incident runs.",
)
incident_tokens_total = Counter(
    "incident_tokens_total",
    "Total number of tokens used across incident runs.",
    ["direction"],
)
incident_runtime_runs_total = Counter(
    "incident_runtime_runs_total",
    "Total number of incident runtime executions.",
    ["status", "retrieval_backend", "llm_mode"],
)


def estimate_usage_cost_usd(input_tokens: int, output_tokens: int) -> float:
    input_cost = (input_tokens / 1_000_000) * settings.observability_input_cost_per_million_usd
    output_cost = (output_tokens / 1_000_000) * settings.observability_output_cost_per_million_usd
    return round(input_cost + output_cost, 6)


def upsert_incident_observability_run(
    db: Session,
    *,
    incident_id: str,
    ticket_id: str | None,
    ticket_title: str | None,
    issue_summary: str | None,
    trace_id: str,
    status: str,
    retrieval_backend: str,
    retrieval_hits: int,
    llm_requests: int,
    input_tokens: int,
    output_tokens: int,
    total_tokens: int,
    total_duration_ms: int,
    stage_timings: dict[str, int],
    llm_usage: list[dict[str, int | str]],
    created_at,
) -> IncidentObservabilityRun:
    estimated_cost_usd = estimate_usage_cost_usd(input_tokens, output_tokens)
    record = db.query(IncidentObservabilityRun).filter(IncidentObservabilityRun.incident_id == incident_id).one_or_none()
    if record is None:
        record = IncidentObservabilityRun(
            id=f"OBS-{uuid4().hex[:8].upper()}",
            incident_id=incident_id,
            ticket_id=ticket_id,
            ticket_title=ticket_title,
            issue_summary=issue_summary,
            trace_id=trace_id,
            status=status,
            retrieval_backend=retrieval_backend,
            retrieval_hits=retrieval_hits,
            llm_requests=llm_requests,
            input_tokens=input_tokens,
            output_tokens=output_tokens,
            total_tokens=total_tokens,
            estimated_cost_usd=estimated_cost_usd,
            total_duration_ms=total_duration_ms,
            stage_timings_json=json.dumps(stage_timings),
            llm_usage_json=json.dumps(llm_usage),
            created_at=created_at,
        )
    else:
        record.ticket_id = ticket_id
        record.ticket_title = ticket_title
        record.issue_summary = issue_summary
        record.trace_id = trace_id
        record.status = status
        record.retrieval_backend = retrieval_backend
        record.retrieval_hits = retrieval_hits
        record.llm_requests = llm_requests
        record.input_tokens = input_tokens
        record.output_tokens = output_tokens
        record.total_tokens = total_tokens
        record.estimated_cost_usd = estimated_cost_usd
        record.total_duration_ms = total_duration_ms
        record.stage_timings_json = json.dumps(stage_timings)
        record.llm_usage_json = json.dumps(llm_usage)
        record.created_at = created_at

    db.add(record)
    _record_prometheus_metrics(
        status=status,
        retrieval_backend=retrieval_backend,
        llm_requests=llm_requests,
        retrieval_hits=retrieval_hits,
        input_tokens=input_tokens,
        output_tokens=output_tokens,
        total_tokens=total_tokens,
        estimated_cost_usd=estimated_cost_usd,
        total_duration_ms=total_duration_ms,
        stage_timings=stage_timings,
    )
    return record


def _record_prometheus_metrics(
    *,
    status: str,
    retrieval_backend: str,
    llm_requests: int,
    retrieval_hits: int,
    input_tokens: int,
    output_tokens: int,
    total_tokens: int,
    estimated_cost_usd: float,
    total_duration_ms: int,
    stage_timings: dict[str, int],
) -> None:
    incident_runtime_runs_total.labels(
        status=status,
        retrieval_backend=retrieval_backend or "unknown",
        llm_mode="live" if llm_requests else "fallback",
    ).inc()
    incident_runtime_duration_ms.observe(total_duration_ms)
    incident_retrieval_hits.observe(retrieval_hits)
    incident_llm_requests_total.inc(llm_requests)
    incident_tokens_total.labels(direction="input").inc(input_tokens)
    incident_tokens_total.labels(direction="output").inc(output_tokens)
    incident_tokens_total.labels(direction="total").inc(total_tokens)
    incident_estimated_cost_usd_total.inc(estimated_cost_usd)
    for stage, duration_ms in stage_timings.items():
        incident_stage_duration_ms.labels(stage=stage).observe(duration_ms)


def list_recent_observability_runs(db: Session, limit: int = 20) -> list[ObservabilityRunRecord]:
    rows = (
        db.query(IncidentObservabilityRun)
        .order_by(IncidentObservabilityRun.created_at.desc())
        .limit(limit)
        .all()
    )
    incident_ids = [row.incident_id for row in rows]
    audit_rows = (
        db.query(AuditEvent)
        .filter(AuditEvent.incident_id.in_(incident_ids))
        .order_by(AuditEvent.created_at.desc())
        .all()
        if incident_ids
        else []
    )
    audits_by_incident: dict[str, list[AuditEvent]] = {}
    for audit_row in audit_rows:
        audits_by_incident.setdefault(audit_row.incident_id, []).append(audit_row)
    return [
        ObservabilityRunRecord(
            incident_id=row.incident_id,
            ticket_id=row.ticket_id,
            ticket_title=row.ticket_title,
            issue_summary=row.issue_summary,
            trace_id=row.trace_id,
            status=row.status,
            retrieval_backend=row.retrieval_backend,
            retrieval_hits=row.retrieval_hits,
            llm_requests=row.llm_requests,
            input_tokens=row.input_tokens,
            output_tokens=row.output_tokens,
            total_tokens=row.total_tokens,
            estimated_cost_usd=row.estimated_cost_usd,
            total_duration_ms=row.total_duration_ms,
            stage_timings=_parse_json_object(row.stage_timings_json),
            llm_usage=_parse_json_list(row.llm_usage_json),
            safety_summary=_build_safety_summary(audits_by_incident.get(row.incident_id, [])),
            processing_summary=_build_processing_summary(audits_by_incident.get(row.incident_id, [])),
            top_context_sources=_build_top_context_sources(audits_by_incident.get(row.incident_id, [])),
            created_at=row.created_at,
        )
        for row in rows
    ]


def fallback_issue_summary(*, title: str, summary: str, owner_team: str) -> str:
    base = (summary or title or "").strip()
    if not base:
        return f"Routed to {owner_team}".strip()
    compact = " ".join(base.split())
    if len(compact) <= 72:
        return compact
    trimmed = compact[:69].rsplit(" ", 1)[0].strip()
    return f"{trimmed}..." if trimmed else compact[:72]


def get_observability_summary(db: Session) -> ObservabilitySummary:
    rows = db.query(IncidentObservabilityRun).order_by(IncidentObservabilityRun.created_at.desc()).all()
    if not rows:
        return ObservabilitySummary(
            total_runs=0,
            llm_backed_runs=0,
            qdrant_backed_runs=0,
            median_duration_ms=0,
            average_duration_ms=0,
            average_retrieval_hits=0.0,
            average_estimated_cost_usd=0.0,
            total_estimated_cost_usd=0.0,
            total_tokens=0,
            last_recorded_at=None,
        )

    durations = [row.total_duration_ms for row in rows]
    total_cost = round(sum(row.estimated_cost_usd for row in rows), 6)
    total_tokens = sum(row.total_tokens for row in rows)
    llm_backed_runs = sum(1 for row in rows if row.llm_requests > 0)
    qdrant_backed_runs = sum(1 for row in rows if row.retrieval_backend.startswith("qdrant"))

    return ObservabilitySummary(
        total_runs=len(rows),
        llm_backed_runs=llm_backed_runs,
        qdrant_backed_runs=qdrant_backed_runs,
        median_duration_ms=int(median(durations)),
        average_duration_ms=int(sum(durations) / len(durations)),
        average_retrieval_hits=round(sum(row.retrieval_hits for row in rows) / len(rows), 2),
        average_estimated_cost_usd=round(total_cost / len(rows), 6),
        total_estimated_cost_usd=total_cost,
        total_tokens=total_tokens,
        last_recorded_at=rows[0].created_at,
    )


def _parse_json_object(raw: str) -> dict[str, int]:
    try:
        payload = json.loads(raw)
    except json.JSONDecodeError:
        return {}
    return {str(key): int(value) for key, value in payload.items()}


def _parse_json_list(raw: str) -> list[dict[str, int | str | bool]]:
    try:
        payload = json.loads(raw)
    except json.JSONDecodeError:
        return []
    if not isinstance(payload, list):
        return []
    normalized: list[dict[str, int | str | bool]] = []
    for item in payload:
        if not isinstance(item, dict):
            continue
        normalized.append({str(key): value for key, value in item.items() if isinstance(value, (str, int, bool))})
    return normalized


def _build_safety_summary(audit_events: list[AuditEvent]) -> ObservabilitySafetySummary:
    suspicious_input = False
    redaction_count = 0
    validation_passed = False
    corrected_fields = 0

    for audit_event in audit_events:
        try:
            payload = json.loads(audit_event.payload_json)
        except json.JSONDecodeError:
            continue
        if audit_event.event_type == "guardrails.input_evaluated":
            suspicious_input = bool(payload.get("prompt_injection_suspected", False))
            redaction_count = len(payload.get("description_redactions", [])) + len(payload.get("evidence_redactions", []))
        if audit_event.event_type == "guardrails.output_validated":
            validation_passed = True
            corrected_fields = (
                len(payload.get("evidence_corrected_fields", []))
                + len(payload.get("intake_corrected_fields", []))
                + len(payload.get("triage_corrected_fields", []))
                + len(payload.get("evidence_issues", []))
                + len(payload.get("intake_issues", []))
                + len(payload.get("triage_issues", []))
            )
            break

    return ObservabilitySafetySummary(
        suspicious_input=suspicious_input,
        redaction_count=redaction_count,
        validation_passed=validation_passed,
        corrected_fields=corrected_fields,
    )


def _build_processing_summary(audit_events: list[AuditEvent]) -> ObservabilityProcessingSummary:
    event_types = {event.event_type for event in audit_events}
    return ObservabilityProcessingSummary(
        normalized_intake_generated="intake.normalized" in event_types,
        evidence_extraction_validated="evidence.extracted" in event_types,
        structured_triage_persisted="triage.completed" in event_types,
    )


def _build_top_context_sources(audit_events: list[AuditEvent]) -> list[str]:
    for audit_event in audit_events:
        if audit_event.event_type != "triage.completed":
            continue
        try:
            payload = json.loads(audit_event.payload_json)
        except json.JSONDecodeError:
            return []
        return [str(value) for value in payload.get("context_sources", [])[:3]]
    return []
