from datetime import datetime

from sqlalchemy import DateTime, Float, ForeignKey, Integer, String, Text
from sqlalchemy.orm import Mapped, mapped_column

from app.core.db import Base


class IncidentObservabilityRun(Base):
    __tablename__ = "incident_observability_runs"

    id: Mapped[str] = mapped_column(String(32), primary_key=True)
    incident_id: Mapped[str] = mapped_column(ForeignKey("incidents.id", ondelete="CASCADE"), unique=True)
    ticket_id: Mapped[str | None] = mapped_column(String(32), nullable=True)
    ticket_title: Mapped[str | None] = mapped_column(String(255), nullable=True)
    issue_summary: Mapped[str | None] = mapped_column(String(255), nullable=True)
    trace_id: Mapped[str] = mapped_column(String(64))
    status: Mapped[str] = mapped_column(String(32))
    retrieval_backend: Mapped[str] = mapped_column(String(64))
    retrieval_hits: Mapped[int] = mapped_column(Integer)
    llm_requests: Mapped[int] = mapped_column(Integer)
    input_tokens: Mapped[int] = mapped_column(Integer)
    output_tokens: Mapped[int] = mapped_column(Integer)
    total_tokens: Mapped[int] = mapped_column(Integer)
    estimated_cost_usd: Mapped[float] = mapped_column(Float)
    total_duration_ms: Mapped[int] = mapped_column(Integer)
    stage_timings_json: Mapped[str] = mapped_column(Text)
    llm_usage_json: Mapped[str] = mapped_column(Text)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))
