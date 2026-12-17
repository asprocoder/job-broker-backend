from sqlalchemy import Integer, DateTime, String
from sqlalchemy.orm import Mapped, mapped_column
from datetime import datetime
from app.database.database import Base


class SimulationState(Base):
    __tablename__ = "simulation_state"

    id: Mapped[int] = mapped_column(
        Integer,
        primary_key=True
    )

    current_time: Mapped[datetime] = mapped_column(
        DateTime,
        nullable=False
    )

    last_scheduled_team: Mapped[str | None] = mapped_column(
        String,
        nullable=True
    )