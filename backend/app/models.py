"""SQLAlchemy ORM tables for HackForge validation sessions and execution logs."""

from datetime import datetime, timezone
from typing import Optional

from sqlalchemy import DateTime, ForeignKey, Integer, String, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database import Base


def _utcnow() -> datetime:
    return datetime.now(timezone.utc)


class ValidationSession(Base):
    """Persisted HackForge validation run and structured agent outputs."""

    __tablename__ = "validation_sessions"

    id: Mapped[str] = mapped_column(String(36), primary_key=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_utcnow)
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=_utcnow, onupdate=_utcnow
    )
    title: Mapped[Optional[str]] = mapped_column(String(255), nullable=True)
    problem_statement: Mapped[str] = mapped_column(Text, nullable=False)
    duration_hours: Mapped[int] = mapped_column(Integer, nullable=False, default=24)
    team_members_json: Mapped[str] = mapped_column(Text, nullable=False)
    custom_constraints: Mapped[Optional[str]] = mapped_column(Text, nullable=True)

    status: Mapped[str] = mapped_column(String(32), nullable=False, default="RUNNING")
    pivot_count: Mapped[int] = mapped_column(Integer, default=0)
    novelty_score: Mapped[Optional[int]] = mapped_column(Integer, nullable=True)

    problem_brief_json: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    market_report_json: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    mvp_spec_json: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    pitch_blueprint_json: Mapped[Optional[str]] = mapped_column(Text, nullable=True)

    total_tokens_used: Mapped[int] = mapped_column(Integer, default=0)
    execution_time_ms: Mapped[Optional[int]] = mapped_column(Integer, nullable=True)
    error_message: Mapped[Optional[str]] = mapped_column(Text, nullable=True)

    logs: Mapped[list["AgentExecutionLog"]] = relationship(
        back_populates="session",
        cascade="all, delete-orphan",
        order_by="AgentExecutionLog.id",
    )


class AgentExecutionLog(Base):
    """Per-node telemetry record for observability and latency tracking."""

    __tablename__ = "agent_execution_logs"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    session_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("validation_sessions.id", ondelete="CASCADE"), nullable=False
    )
    node_name: Mapped[str] = mapped_column(String(64), nullable=False)
    attempt_number: Mapped[int] = mapped_column(Integer, default=1)
    started_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    completed_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True)
    latency_ms: Mapped[Optional[int]] = mapped_column(Integer, nullable=True)
    model_used: Mapped[Optional[str]] = mapped_column(String(64), nullable=True)
    input_tokens: Mapped[int] = mapped_column(Integer, default=0)
    output_tokens: Mapped[int] = mapped_column(Integer, default=0)
    status: Mapped[str] = mapped_column(String(32), nullable=False)
    error_detail: Mapped[Optional[str]] = mapped_column(Text, nullable=True)

    session: Mapped[ValidationSession] = relationship(back_populates="logs")
