from datetime import datetime, timedelta
from decimal import Decimal, ROUND_HALF_UP

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.config import settings
from app.models.billing import NodeBilling
from app.models.job import Job
from app.models.node import Node


def calculate_node_cost(hourly_rate: float, billed_seconds: int) -> float:
    billed_hours = Decimal(billed_seconds) / Decimal(3600)

    cost = Decimal(str(hourly_rate)) * billed_hours

    return float(
        cost.quantize(
            Decimal("0.01"),
            rounding=ROUND_HALF_UP
        )
    )


def calculate_billed_seconds(
    actual_seconds: int,
    minimum_minutes: int | None = None
) -> int:
    minimum_minutes = (
        minimum_minutes
        if minimum_minutes is not None
        else settings.MIN_BILLING_MINUTES
    )

    minimum_seconds = minimum_minutes * 60

    return max(actual_seconds, minimum_seconds)


def start_node_billing(
    db: Session,
    node: Node,
    now: datetime
):
    existing = db.scalar(
        select(NodeBilling).where(
            NodeBilling.node_id == node.id,
            NodeBilling.billing_ended_at.is_(None)
        )
    )

    if existing:
        return existing

    billing = NodeBilling(
        node_id=node.id,
        team=node.team,
        billing_started_at=now,
        billing_ended_at=None,
        hourly_rate=node.hourly_price,
        billed_seconds=0,
        total_cost=0.0
    )

    db.add(billing)
    db.flush()

    return billing


def finish_node_billing(
    db: Session,
    node: Node,
    now: datetime
):
    billing = db.scalar(
        select(NodeBilling).where(
            NodeBilling.node_id == node.id,
            NodeBilling.billing_ended_at.is_(None)
        )
    )

    if billing is None:
        return None

    actual_seconds = max(
        0,
        int(
            (now - billing.billing_started_at).total_seconds()
        )
    )

    billing.billed_seconds = calculate_billed_seconds(
        actual_seconds
    )

    billing.billing_ended_at = now

    billing.total_cost = calculate_node_cost(
        billing.hourly_rate,
        billing.billed_seconds
    )

    db.flush()

    return billing


def get_billing_duration(
    billing: NodeBilling,
    now: datetime
) -> int:
    if billing.billing_ended_at:
        return billing.billed_seconds

    actual_seconds = max(
        0,
        int(
            (now - billing.billing_started_at).total_seconds()
        )
    )

    return calculate_billed_seconds(actual_seconds)


def get_billing_cost(
    billing: NodeBilling,
    now: datetime
) -> float:
    if billing.billing_ended_at:
        return billing.total_cost

    billed_seconds = get_billing_duration(
        billing,
        now
    )

    return calculate_node_cost(
        billing.hourly_rate,
        billed_seconds
    )


def get_job_runtime_seconds(job: Job, now: datetime) -> int:
    if job.started_at is None:
        return 0

    end_time = job.completed_at or now

    return max(
        0,
        int(
            (end_time - job.started_at).total_seconds()
        )
    )


def get_team_gpu_hours(
    db: Session,
    now: datetime
):
    jobs = db.scalars(
        select(Job).where(
            Job.started_at.is_not(None)
        )
    ).all()

    team_gpu_hours = {}

    for job in jobs:
        runtime_seconds = get_job_runtime_seconds(
            job,
            now
        )

        gpu_hours = (
            job.gpus * runtime_seconds / 3600
        )

        team_gpu_hours[job.team] = (
            team_gpu_hours.get(job.team, 0.0)
            + gpu_hours
        )

    return team_gpu_hours


def merge_intervals(intervals):
    if not intervals:
        return []

    intervals.sort(key=lambda item: item[0])

    merged = [intervals[0]]

    for start, end in intervals[1:]:
        previous_start, previous_end = merged[-1]

        if start <= previous_end:
            merged[-1] = (
                previous_start,
                max(previous_end, end)
            )
        else:
            merged.append((start, end))

    return merged


def get_node_busy_seconds(
    db: Session,
    billing: NodeBilling,
    now: datetime
) -> int:
    jobs = db.scalars(
        select(Job).where(
            Job.node_id == billing.node_id,
            Job.started_at.is_not(None)
        )
    ).all()

    billing_end = billing.billing_ended_at or now

    intervals = []

    for job in jobs:
        start = max(
            job.started_at,
            billing.billing_started_at
        )

        end = min(
            job.completed_at or now,
            billing_end
        )

        if end > start:
            intervals.append((start, end))

    merged = merge_intervals(intervals)

    busy_seconds = sum(
        int((end - start).total_seconds())
        for start, end in merged
    )

    return busy_seconds


def get_node_idle_cost(
    db: Session,
    billing: NodeBilling,
    now: datetime
):
    billed_seconds = get_billing_duration(
        billing,
        now
    )

    busy_seconds = get_node_busy_seconds(
        db,
        billing,
        now
    )

    idle_seconds = max(
        0,
        billed_seconds - busy_seconds
    )

    idle_cost = calculate_node_cost(
        billing.hourly_rate,
        idle_seconds
    )

    return {
        "idle_seconds": idle_seconds,
        "idle_hours": round(idle_seconds / 3600, 4),
        "idle_cost": idle_cost
    }


def get_cost_report(
    db: Session,
    now: datetime
):
    billings = db.scalars(
        select(NodeBilling).order_by(
            NodeBilling.billing_started_at
        )
    ).all()

    team_reports = {}

    for billing in billings:
        team = billing.team

        if team not in team_reports:
            team_reports[team] = {
                "team": team,
                "node_count": 0,
                "infrastructure_cost": 0.0,
                "idle_cost": 0.0,
                "running_cost": 0.0,
                "gpu_hours": 0.0,
                "billed_hours": 0.0
            }

        billed_seconds = get_billing_duration(
            billing,
            now
        )

        total_cost = get_billing_cost(
            billing,
            now
        )

        idle_data = get_node_idle_cost(
            db,
            billing,
            now
        )

        idle_cost = min(
            total_cost,
            idle_data["idle_cost"]
        )

        running_cost = max(
            0.0,
            round(total_cost - idle_cost, 2)
        )

        report = team_reports[team]

        report["node_count"] += 1

        report["infrastructure_cost"] += total_cost

        report["idle_cost"] += idle_cost

        report["running_cost"] += running_cost

        report["billed_hours"] += (
            billed_seconds / 3600
        )

    team_gpu_hours = get_team_gpu_hours(
        db,
        now
    )

    for team, gpu_hours in team_gpu_hours.items():
        if team not in team_reports:
            team_reports[team] = {
                "team": team,
                "node_count": 0,
                "infrastructure_cost": 0.0,
                "idle_cost": 0.0,
                "running_cost": 0.0,
                "gpu_hours": 0.0,
                "billed_hours": 0.0
            }

        team_reports[team]["gpu_hours"] = round(
            gpu_hours,
            4
        )

    for report in team_reports.values():
        report["infrastructure_cost"] = round(
            report["infrastructure_cost"],
            2
        )

        report["idle_cost"] = round(
            report["idle_cost"],
            2
        )

        report["running_cost"] = round(
            report["running_cost"],
            2
        )

        report["billed_hours"] = round(
            report["billed_hours"],
            4
        )

    total_cost = round(
        sum(
            report["infrastructure_cost"]
            for report in team_reports.values()
        ),
        2
    )

    return {
        "total_infrastructure_cost": total_cost,
        "teams": list(team_reports.values())
    }