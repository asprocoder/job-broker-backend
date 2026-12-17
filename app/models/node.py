import uuid

from datetime import datetime, timezone

from sqlalchemy import (
    String,
    Integer,
    DateTime,
    Float
)

from sqlalchemy.orm import Mapped, mapped_column

from app.database.database import Base


def utc_now():
    return datetime.now(timezone.utc)


class Node(Base):

    __tablename__ = "nodes"

    id: Mapped[str] = mapped_column(
        String(36),
        primary_key=True,
        default=lambda: str(uuid.uuid4())
    )

    node_type: Mapped[str] = mapped_column(
        String(20),
        nullable=False
    )

    team: Mapped[str] = mapped_column(
        String(100),
        nullable=False
    )

    total_gpus: Mapped[int] = mapped_column(
        Integer,
        nullable=False
    )

    used_gpus: Mapped[int] = mapped_column(
        Integer,
        default=0,
        nullable=False
    )

    status: Mapped[str] = mapped_column(
        String(20),
        default="launching",
        nullable=False
    )

    hourly_price: Mapped[float] = mapped_column(
        Float,
        nullable=False
    )

    launched_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        default=utc_now,
        nullable=False
    )

    ready_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True),
        nullable=True
    )

    last_used_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True),
        nullable=True
    )

    terminated_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True),
        nullable=True
    )

    idle_since: Mapped[DateTime | None] = mapped_column(
        DateTime,
        nullable=True
    )