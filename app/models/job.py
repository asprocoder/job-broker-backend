import uuid

from datetime import datetime, timezone

from sqlalchemy import (
    String,
    Integer,
    DateTime,
    ForeignKey,
    UniqueConstraint,
    Index
)

from sqlalchemy.orm import Mapped, mapped_column

from app.database.database import Base


def utc_now():
    return datetime.now(timezone.utc)


class Job(Base):

    __tablename__ = "jobs"

    __table_args__ = (
        UniqueConstraint(
            "team",
            "idempotency_key",
            name="uq_team_idempotency_key"
        ),
        Index("ix_jobs_status", "status"),
        Index("ix_jobs_team", "team"),
    )

    id: Mapped[str] = mapped_column(
        String(36),
        primary_key=True,
        default=lambda: str(uuid.uuid4())
    )

    team: Mapped[str] = mapped_column(
        String(100),
        nullable=False
    )

    gpus: Mapped[int] = mapped_column(
        Integer,
        nullable=False
    )

    estimated_minutes: Mapped[int] = mapped_column(
        Integer,
        nullable=False
    )

    actual_minutes: Mapped[int | None] = mapped_column(
        Integer,
        nullable=True
    )

    priority: Mapped[str] = mapped_column(
        String(20),
        default="normal",
        nullable=False
    )

    status: Mapped[str] = mapped_column(
        String(20),
        default="queued",
        nullable=False
    )

    node_id: Mapped[str | None] = mapped_column(
        String(36),
        ForeignKey("nodes.id"),
        nullable=True
    )

    idempotency_key: Mapped[str] = mapped_column(
        String(255),
        nullable=False
    )

    submitted_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        default=utc_now,
        nullable=False
    )

    started_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True),
        nullable=True
    )

    completed_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True),
        nullable=True
    )