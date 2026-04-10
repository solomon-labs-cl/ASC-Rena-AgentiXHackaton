from datetime import datetime
from typing import Any

from pydantic import BaseModel, Field


class RuleRecord(BaseModel):
    rule_id: str
    kind: str
    enabled: bool
    priority: int
    when: dict[str, Any]
    then: dict[str, Any]


class RuleUpdate(BaseModel):
    enabled: bool
    priority: int = Field(ge=0, le=1000)
    when: dict[str, Any]
    then: dict[str, Any]


class AdminIncidentRecord(BaseModel):
    incident_id: str
    ticket_id: str
    affected_area: str
    status: str
    severity: str
    owner_team: str
    confidence: float
    created_at: datetime


class KnowledgeSourceRecord(BaseModel):
    source_id: str
    title: str
    source_type: str
    domain: str | None
    owner_team: str | None
    snippet: str
    path: str


class KnowledgeOverview(BaseModel):
    collection_name: str
    backend: str
    status: str
    total_documents: int
    total_chunks: int
    last_indexed_at: datetime | None
    last_error: str | None = None
    sources: list[KnowledgeSourceRecord]


class OwnershipRecord(BaseModel):
    team_name: str
    domains: list[str]


class ExecutionRecord(BaseModel):
    incident_id: str
    ticket_id: str | None
    event_type: str
    summary: str
    created_at: datetime
