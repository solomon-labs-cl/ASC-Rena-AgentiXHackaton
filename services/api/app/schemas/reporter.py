from datetime import datetime

from pydantic import BaseModel


class ReporterUpdateRecord(BaseModel):
    incident_id: str
    ticket_id: str
    ticket_title: str
    ticket_status: str
    channel: str
    recipient: str | None
    subject: str
    message: str
    created_at: datetime
