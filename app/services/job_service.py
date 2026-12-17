from datetime import datetime, timezone
from uuid import uuid4

from fastapi import HTTPException, status
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.models.job import Job
from app.models.node import Node
from app.models.job_event import JobEvent
from app.schemas.job import JobCreate


def utc_now():
    return datetime.now(timezone.utc)

ALLOWED_TRANSITIONS = {
    "queued": {"running", "cancelled"},
    "running": {"succeeded", "failed", "cancelled"},
    "succeeded": set(),
    "failed": set(),
    "cancelled": set()
}



def create_job(
    db: Session,
    job_data: JobCreate,
    idempotency_key: str
) -> Job:

    # Check whether this request was already submitted.
    existing_job = db.scalar(
        select(Job).where(
            Job.team == job_data.team,
            Job.idempotency_key == idempotency_key
        )
    )

    if existing_job:
        return existing_job, False

    job = Job(
        id=str(uuid4()),
        team=job_data.team,
        gpus=job_data.gpus,
        estimated_minutes=job_data.estimated_minutes,
        priority=job_data.priority,
        status="queued",
        idempotency_key=idempotency_key,
        submitted_at=utc_now()
    )

    db.add(job)

    try:
        db.flush()

        event = JobEvent(
            job_id=job.id,
            event_type="submitted",
            timestamp=utc_now(),
            metadata_json={}
        )

        db.add(event)
        db.commit()
        db.refresh(job)

        return job, True

    except IntegrityError:
        # Handles concurrent requests using the same idempotency key.
        db.rollback()

        existing_job = db.scalar(
            select(Job).where(
                Job.team == job_data.team,
                Job.idempotency_key == idempotency_key
            )
        )

        if existing_job:
            return existing_job

        raise


def get_job(db: Session, job_id: str) -> Job:

    job = db.get(Job, job_id)

    if not job:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Job not found"
        )

    return job


def list_jobs(
    db: Session,
    team: str | None = None,
    job_status: str | None = None,
    limit: int = 50,
    offset: int = 0
):
    query = select(Job)

    if team:
        query = query.where(Job.team == team)

    if job_status:
        query = query.where(Job.status == job_status)

    query = (
        query
        .order_by(Job.submitted_at.desc())
        .limit(limit)
        .offset(offset)
    )

    return db.scalars(query).all()


def cancel_job(db: Session, job_id: str, now=None):
    job = get_job(db, job_id)
    transition_job(db, job, "cancelled", now)
    db.commit()
    db.refresh(job)
    return job

def transition_job(
    db: Session,
    job_id: str,
    new_status: str,
    actual_minutes: int | None = None,
    now: datetime | None = None
) -> Job:

    allowed = {
        "queued": {"running", "cancelled"},
        "running": {"succeeded", "failed", "cancelled"},
    }
    if new_status not in allowed.get(job_id.status, set()):
        raise HTTPException(409, f"Cannot transition job from {job_id.status} to {new_status}")

    now = now or utc_now()
    previous = job_id.status
    if previous == "running" and job_id.node_id:
        node = db.get(Node, job_id.node_id)
        if node:
            if node.used_gpus < job_id.gpus:
                raise RuntimeError(f"GPU allocation underflow on node {node.id}")
            node.used_gpus -= job_id.gpus
            node.idle_since = now if node.used_gpus == 0 else None

    job_id.status = new_status
    if new_status == "running":
        job_id.started_at = now
    if new_status in {"succeeded", "failed", "cancelled"}:
        job_id.completed_at = now

    db.add(JobEvent(job_id=job_id.id, event_type=new_status, timestamp=now))
    db.flush()
    return job_id