from datetime import datetime, timezone
from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session
from app.database.database import get_db
from app.services.scheduler import schedule
from sqlalchemy import select
from app.models.node import Node
from app.services.simulation_service import get_simulation_time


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

@router.get("/nodes")
def get_nodes(db: Session = Depends(get_db)):
    return db.scalars(select(Node).order_by(Node.launched_at)).all()

@router.get("/simulation")
def get_simulation(db: Session = Depends(get_db)):
    return {"current_time": get_simulation_time(db)}