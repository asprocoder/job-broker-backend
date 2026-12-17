from datetime import datetime, timedelta, timezone
from uuid import uuid4

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models.job import Job
from app.models.node import Node
from app.models.job_event import JobEvent

from sqlalchemy import select, func
from app.providers.fake_provider import (
    provider,
    NODE_TYPES,
    CapacityUnavailable,
)
from app.services.fairness_service import round_robin_jobs
from app.services.idle_reaper import reap_idle_nodes
from app.services.simulation_service import (
    get_simulation_time,
    set_simulation_time,
)
from app.models.simulation_state import SimulationState
from app.services.job_service import transition_job
from app.services.cost_tracker import (
    start_node_billing,
    finish_node_billing
)


MAX_NODES = 10
NODE_STARTUP_TIMEOUT_MINUTES = 15

def utc_now():
    return datetime.now(timezone.utc)


def get_node_type(gpus: int) -> str:
    """Return the smallest node type that supports the GPU request."""

    if gpus == 1:
        return "gpu-s"

    if gpus in (2, 4):
        return "gpu-m"

    if gpus <= 8:
        return "gpu-l"

    raise ValueError(f"Unsupported GPU requirement: {gpus}")


def get_schedulable_jobs(db: Session):
    """Return queued jobs in priority and submission order."""

    priority_order = {
        "high": 0,
        "normal": 1,
        "low": 2,
    }

    jobs = db.scalars(
        select(Job).where(Job.status == "queued")
    ).all()

    return sorted(
        jobs,
        key=lambda job: (
            priority_order.get(job.priority, 3),
            job.submitted_at
        )
    )


def refresh_node_states(db: Session, now: datetime):
    """Update launching nodes based on simulated time."""

    launching_nodes = db.scalars(
        select(Node).where(Node.status == "launching")
    ).all()

    for node in launching_nodes:

        # Case 1: Node failed to become ready within 15 minutes.
        if (
            node.ready_at is None
            and now >= node.launched_at
            + timedelta(minutes=NODE_STARTUP_TIMEOUT_MINUTES)
        ):
            node.status = "failed"
            finish_node_billing(
                    db,
                    node,
                    now
                )

        # Case 2: Node successfully completed startup.
        elif node.ready_at is not None and now >= node.ready_at:
            node.status = "ready"
            if (
                node.used_gpus == 0
                and node.idle_since is None
            ):

                node.idle_since = node.ready_at

    db.flush()

def find_available_node(
    db: Session,
    job: Job
) -> Node | None:

    nodes = db.scalars(
        select(Node).where(
            Node.team == job.team,
            Node.status == "ready"
        )
    ).all()

    available_nodes = [
        node for node in nodes
        if node.total_gpus - node.used_gpus >= job.gpus
    ]

    if not available_nodes:
        return None

    # Best fit: leave the smallest amount of unused capacity.
    return min(
        available_nodes,
        key=lambda node: (
            node.total_gpus - node.used_gpus - job.gpus
        )
    )


def has_suitable_launching_node(
    db: Session,
    job: Job
) -> bool:
    """Avoid launching duplicate nodes for jobs already awaiting capacity."""

    nodes = db.scalars(
        select(Node).where(
            Node.team == job.team,
            Node.status == "launching"
        )
    ).all()

    return any(
        node.total_gpus - node.used_gpus >= job.gpus
        for node in nodes
    )


def allocate_job(
    db: Session,
    job: Job,
    node: Node,
    now: datetime
):
    """Allocate GPUs and transition the job to running."""

    node.used_gpus += job.gpus
    node.last_used_at = now

    job.node_id = node.id
    job.status = "running"
    job.started_at = now

    db.add(JobEvent(
        job_id=job.id,
        event_type="running",
        timestamp=now,
        metadata_json={
            "node_id": node.id,
            "allocated_gpus": job.gpus
        }
    ))

    db.flush()


def launch_node_for_job(
    db: Session,
    job: Job,
    now: datetime
):
    """Request a new node from the fake provider."""

    active_node_count = db.scalar(
    select(func.count()).select_from(Node).where(
        Node.status.in_(["launching", "ready"])
    )) or 0

    if active_node_count >= MAX_NODES:
        return None

    node_type = get_node_type(job.gpus)
    node_config = NODE_TYPES[node_type]

    node_id = str(uuid4())

    try:
        result = provider.launch_node(
            node_type=node_type,
            launched_at=now
        )

    except CapacityUnavailable:
        # Job remains queued for a future scheduling attempt.
        return None

    node = Node(
        id=node_id,
        node_type=node_type,
        team=job.team,
        total_gpus=node_config["gpus"],
        used_gpus=0,
        status="launching",
        hourly_price=node_config["hourly_price"],
        launched_at=now,
        ready_at=result.ready_at,
        last_used_at=now
    )

    db.add(node)
    db.flush()

    # Start infrastructure billing.
    start_node_billing(
        db,
        node,
        now
    )

    return node

def complete_due_jobs(db: Session, now: datetime):
    running = db.scalars(select(Job).where(Job.status == "running")).all()
    completed = 0
    for job in running:
        duration = job.actual_minutes if job.actual_minutes is not None else job.estimated_minutes
        if job.started_at and now >= job.started_at + timedelta(minutes=duration):
            transition_job(db, job, "succeeded", now)
            completed


def schedule(
    db: Session,
    now: datetime | None = None
):
    # Restore the previous simulated time if no time was supplied.
    if now is None:
        now = get_simulation_time(db) or utc_now()
    previous_time = get_simulation_time(db)
    if previous_time and now < previous_time:
        raise ValueError("Simulated time cannot move backwards")


    # Update node readiness and failures.
    refresh_node_states(db, now)

    completed_count = complete_due_jobs(db, now)

    # Terminate nodes that have been idle too long.
    terminated_count = reap_idle_nodes(db, now)

    # Get queued jobs.
    jobs = get_schedulable_jobs(db)

    # Restore the last scheduled team.
    state = db.get(SimulationState, 1)

    last_team = (
        state.last_scheduled_team
        if state is not None
        else None
    )

    # Apply team round-robin and priority aging.
    ordered_jobs = round_robin_jobs(
        jobs=jobs,
        now=now,
        last_scheduled_team=last_team
    )

    scheduled_count = 0
    launched_count = 0
    last_scheduled_team = last_team

    for job in ordered_jobs:

        node = find_available_node(db, job)

        if node:
            allocate_job(db, job, node, now)

            scheduled_count += 1
            last_scheduled_team = job.team

            continue

        if has_suitable_launching_node(db, job):
            continue

        node = launch_node_for_job(db, job, now)

        if node:
            launched_count += 1

    # Persist scheduler progress.
    set_simulation_time(db, now)

    state = db.get(SimulationState, 1)
    state.last_scheduled_team = last_scheduled_team

    db.commit()
    queued_count = db.scalar(select(func.count()).select_from(Job).where(Job.status == "queued")) or 0

    return {
        "scheduled_jobs": scheduled_count,
        "launched_nodes": launched_count,
        "terminated_nodes": terminated_count,
        "queued_jobs": queued_count,
        "simulated_time": now.isoformat(),
        "completed_jobs": completed_count,
    }