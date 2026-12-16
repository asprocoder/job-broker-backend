from datetime import datetime, timezone
from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session
from app.database.database import get_db
from app.services.scheduler import schedule


router = APIRouter(
    prefix="/scheduler",
    tags=["Scheduler"]
)


@router.post("/run")
def run_scheduler(
    simulated_now: datetime | None = None,
    db: Session = Depends(get_db)
):
    if simulated_now and simulated_now.tzinfo is not None:
        simulated_now = simulated_now.astimezone(
            timezone.utc
        ).replace(tzinfo=None)

    return schedule(
        db=db,
        now=simulated_now
    )