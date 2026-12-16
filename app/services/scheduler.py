from datetime import datetime, timedelta, timezone
from uuid import uuid4

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models.job import Job
from app.models.node import Node
from app.models.job_event import JobEvent

from app.providers.fake_provider import (
    FakeProvider,
    NODE_TYPES,
    CapacityUnavailable,
)
from sqlalchemy import select, func


MAX_NODES = 10
NODE_STARTUP_TIMEOUT_MINUTES = 15

provider = FakeProvider(seed=42)

def utc_now():
    return datetime.now(timezone.utc)


def get_node_type(gpus: int) -> str:
    """Return the smallest node type that supports the GPU request."""

    if gpus == 1:
        return "gpu-s"

    if gpus <= 4:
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

        # Case 2: Node successfully completed startup.
        elif node.ready_at is not None and now >= node.ready_at:
            node.status = "ready"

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

    return node


def schedule(
    db: Session,
    now: datetime | None = None
):
    """
    Run one scheduling cycle.

    No real waiting or sleeping occurs.
    """

    now = now or utc_now()

    # First, update node readiness and failures.
    refresh_node_states(db, now)

    jobs = get_schedulable_jobs(db)

    scheduled_count = 0
    launched_count = 0

    for job in jobs:

        # 1. Find a suitable ready node.
        node = find_available_node(db, job)

        if node:
            allocate_job(db, job, node, now)
            scheduled_count += 1
            continue

        # 2. If a suitable node is already launching,
        # leave this job queued until the node is ready.
        if has_suitable_launching_node(db, job):
            continue

        # 3. Otherwise, try launching a new node.
        node = launch_node_for_job(db, job, now)

        if node:
            launched_count += 1

    db.commit()

    return {
        "scheduled_jobs": scheduled_count,
        "launched_nodes": launched_count,
        "queued_jobs": len(get_schedulable_jobs(db))
    }