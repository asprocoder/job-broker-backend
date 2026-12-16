from datetime import datetime
from typing import Literal
from pydantic import BaseModel, ConfigDict, Field


class JobCreate(BaseModel):
    team: str = Field(min_length=1, max_length=100)
    gpus: Literal[1, 2, 4, 8]
    estimated_minutes: int = Field(gt=0)
    priority: Literal["low", "normal", "high"] = "normal"


class JobRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    team: str
    gpus: int
    estimated_minutes: int
    actual_minutes: int | None
    priority: str
    status: str
    node_id: str | None
    submitted_at: datetime
    started_at: datetime | None
    completed_at: datetime | None