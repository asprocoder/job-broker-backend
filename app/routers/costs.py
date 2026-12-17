from datetime import datetime, timezone

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.database.database import get_db
from app.services.cost_tracker import get_cost_report
from app.services.simulation_service import get_simulation_time


router = APIRouter(
    prefix="/costs",
    tags=["costs"]
)


def utc_now():
    return datetime.now(
        timezone.utc
    ).replace(tzinfo=None)


@router.get("")
def get_cost_report_endpoint(
    team: str | None = None,
    db: Session = Depends(get_db)
):

    now = get_simulation_time(db) or utc_now()

    report = get_cost_report(
        db,
        now
    )

    if team:
        filtered_teams = [
            item
            for item in report["teams"]
            if item["team"] == team
        ]

        report["teams"] = filtered_teams

        report["total_infrastructure_cost"] = round(
            sum(
                item["infrastructure_cost"]
                for item in filtered_teams
            ),
            2
        )

    return report