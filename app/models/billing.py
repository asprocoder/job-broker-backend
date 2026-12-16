from datetime import datetime, timezone

from sqlalchemy import (
    String,
    Integer,
    Float,
    DateTime,
    ForeignKey
)

from sqlalchemy.orm import Mapped, mapped_column

from app.database.database import Base


def utc_now():
    return datetime.now(timezone.utc)


class NodeBilling(Base):

    __tablename__ = "node_billing"

    id: Mapped[int] = mapped_column(
        Integer,
        primary_key=True,
        autoincrement=True
    )

    node_id: Mapped[str] = mapped_column(
        String(36),
        ForeignKey("nodes.id"),
        nullable=False
    )

    team: Mapped[str] = mapped_column(
        String(100),
        nullable=False
    )

    billing_started_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        default=utc_now,
        nullable=False
    )

    billing_ended_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True),
        nullable=True
    )

    hourly_rate: Mapped[float] = mapped_column(
        Float,
        nullable=False
    )

    billed_seconds: Mapped[int] = mapped_column(
        Integer,
        default=0,
        nullable=False
    )

    total_cost: Mapped[float] = mapped_column(
        Float,
        default=0.0,
        nullable=False
    )