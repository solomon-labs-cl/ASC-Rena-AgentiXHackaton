from datetime import datetime
from typing import Literal

from pydantic import BaseModel, Field


TicketStatus = Literal["Open", "Triaged", "In Progress", "Resolved"]
TicketSeverity = Literal["Low", "Medium", "High", "Critical"]
TicketEventType = Literal[
    "reported",
    "triaged",
    "dispatched",
    "status_changed",
    "resolved",
    "reopened",
    "reporter_notified",
    "note_added",
    "team_notified",
    "customer_emailed",
]


class ReporterUpdate(BaseModel):
    channel: str
    recipient: str | None
    subject: str
    message: str
    created_at: datetime


class TicketEvent(BaseModel):
    type: TicketEventType
    message: str
    created_at: datetime


class DispatchRecord(BaseModel):
    destination_team: str
    channel: str
    status: str
    created_at: datetime | None
    preview: str


class GuardrailSummary(BaseModel):
    suspicious_input: bool
    redaction_labels: list[str]
    suspicious_patterns: list[str]
    input_modified: bool
    evidence_modified: bool
    output_validated: bool
    corrected_fields: list[str]


class StructuredProcessingSummary(BaseModel):
    normalized_intake_generated: bool
    evidence_extraction_validated: bool
    schema_validation_passed: bool
    triage_decision_persisted: bool
    validation_notes: list[str]


class TicketRecord(BaseModel):
    ticket_id: str
    incident_id: str
    title: str
    status: TicketStatus
    severity: TicketSeverity
    domain: str
    affected_service: str | None
    environment: str | None
    source: str | None
    reported_severity: str | None
    reporter_notes: str | None
    owner_team: str
    confidence: float
    summary: str
    probable_cause: str
    suggested_next_step: str
    suggested_runbook: str
    dispatch_status: str
    evidence_summary: str
    extracted_signals: list[str]
    prompt_injection_suspected: bool
    guardrails: GuardrailSummary
    structured_processing: StructuredProcessingSummary
    context_sources: list[str]
    similar_incidents: list[str]
    applied_rules: list[str]
    dispatch: DispatchRecord
    evidence_type: Literal["image", "log"]
    evidence_filename: str
    reporter_email: str | None
    reporter_updates: list[ReporterUpdate]
    created_at: datetime
    events: list[TicketEvent]


class TicketStatusUpdate(BaseModel):
    status: TicketStatus
    note: str | None = Field(default=None, max_length=300)


class TicketNoteCreate(BaseModel):
    note: str = Field(min_length=3, max_length=600)


class TicketCommunicationCreate(BaseModel):
    channel: Literal["slack", "email"]
    recipient: str | None = Field(default=None, max_length=255)
    subject: str | None = Field(default=None, max_length=180)
    message: str = Field(min_length=3, max_length=1200)
