from datetime import datetime
from typing import Literal

from pydantic import BaseModel, Field


SupportShortcut = Literal["checkout_failed", "order_issue", "catalog_issue", "track_issue", "create_issue"]
SupportAction = Literal["issue_created", "status_shared", "clarification", "message"]


class SupportConversationTurn(BaseModel):
    role: Literal["assistant", "user"]
    content: str = Field(min_length=1, max_length=2000)


class SupportChatResponse(BaseModel):
    action: SupportAction
    message: str
    issue_key: str | None = None
    incident_id: str | None = None
    ticket_id: str | None = None
    issue_status: str | None = None
    title: str | None = None
    severity: str | None = None
    owner_team: str | None = None
    created_at: datetime | None = None
    related_tags: list[str] = Field(default_factory=list)
