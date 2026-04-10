from datetime import datetime

from pydantic import BaseModel


class ObservabilitySummary(BaseModel):
    total_runs: int
    llm_backed_runs: int
    qdrant_backed_runs: int
    median_duration_ms: int
    average_duration_ms: int
    average_retrieval_hits: float
    average_estimated_cost_usd: float
    total_estimated_cost_usd: float
    total_tokens: int
    last_recorded_at: datetime | None


class ObservabilitySafetySummary(BaseModel):
    suspicious_input: bool
    redaction_count: int
    validation_passed: bool
    corrected_fields: int


class ObservabilityProcessingSummary(BaseModel):
    normalized_intake_generated: bool
    evidence_extraction_validated: bool
    structured_triage_persisted: bool


class ObservabilityRunRecord(BaseModel):
    incident_id: str
    ticket_id: str | None
    ticket_title: str | None
    issue_summary: str | None
    trace_id: str
    status: str
    retrieval_backend: str
    retrieval_hits: int
    llm_requests: int
    input_tokens: int
    output_tokens: int
    total_tokens: int
    estimated_cost_usd: float
    total_duration_ms: int
    stage_timings: dict[str, int]
    llm_usage: list[dict[str, int | str | bool]]
    safety_summary: ObservabilitySafetySummary
    processing_summary: ObservabilityProcessingSummary
    top_context_sources: list[str]
    created_at: datetime
