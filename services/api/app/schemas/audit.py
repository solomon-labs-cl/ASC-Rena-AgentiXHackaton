from datetime import datetime

from pydantic import BaseModel


class AuditEventRecord(BaseModel):
    event_type: str
    payload_json: str
    created_at: datetime
