from datetime import datetime
from typing import Literal

from pydantic import BaseModel, Field


AffectedArea = Literal["Checkout", "Cart", "Catalog", "Auth", "Orders", "Promotions", "Media"]


class IncidentCreate(BaseModel):
    title: str | None = Field(default=None, min_length=4, max_length=160)
    description: str = Field(min_length=10, max_length=5000)
    affected_service: str | None = Field(default=None, max_length=120)
    affected_area: AffectedArea | None = None
    reported_severity: Literal["Low", "Medium", "High", "Critical"] | None = None
    source: str | None = Field(default=None, max_length=80)
    environment: str | None = Field(default=None, max_length=80)
    notes: str | None = Field(default=None, max_length=2000)
    evidence_type: Literal["image", "log"]
    reporter_email: str | None = None


class IncidentResponse(BaseModel):
    incident_id: str
    ticket_id: str
    title: str
    status: Literal["received", "triaged"]
    severity: str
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
    context_sources: list[str]
    similar_incidents: list[str]
    applied_rules: list[str]
    created_at: datetime


class IncidentDetail(BaseModel):
    incident_id: str
    title: str | None
    description: str
    affected_service: str | None
    affected_area: str
    reported_severity: str | None
    source: str | None
    environment: str | None
    notes: str | None
    evidence_type: Literal["image", "log"]
    reporter_email: str | None
    evidence_filename: str
    evidence_path: str
    created_at: datetime
