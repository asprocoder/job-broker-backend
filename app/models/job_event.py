from datetime import datetime, timezone

from sqlalchemy import (
    Integer,
    String,
    DateTime,
    ForeignKey,
    JSON
)

from sqlalchemy.orm import Mapped, mapped_column

from app.database.database import Base


def utc_now():
    return datetime.now(timezone.utc)


class JobEvent(Base):

    __tablename__ = "job_events"

    id: Mapped[int] = mapped_column(
        Integer,
        primary_key=True,
        autoincrement=True
    )

    job_id: Mapped[str] = mapped_column(
        String(36),
        ForeignKey("jobs.id"),
        nullable=False
    )

    event_type: Mapped[str] = mapped_column(
        String(50),
        nullable=False
    )

    timestamp: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        default=utc_now,
        nullable=False
    )

    metadata_json: Mapped[dict | None] = mapped_column(
        JSON,
        nullable=True
    )