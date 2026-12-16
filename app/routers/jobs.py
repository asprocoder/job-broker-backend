from typing import Annotated

from fastapi import APIRouter, Depends, Header, Query, status
from sqlalchemy.orm import Session

from app.database.database import get_db
from app.schemas.job import JobCreate, JobRead
from app.services import job_service


router = APIRouter(
    prefix="/jobs",
    tags=["Jobs"]
)


@router.post(
    "",
    response_model=JobRead,
    status_code=status.HTTP_201_CREATED
)
def submit_job(
    job_data: JobCreate,
    idempotency_key: Annotated[
        str,
        Header(alias="Idempotency-Key", min_length=1, max_length=255)
    ],
    db: Session = Depends(get_db)
):
    return job_service.create_job(
        db,
        job_data,
        idempotency_key
    )


@router.get("", response_model=list[JobRead])
def get_jobs(
    team: str | None = None,
    job_status: str | None = Query(default=None, alias="status"),
    limit: int = Query(default=50, ge=1, le=100),
    offset: int = Query(default=0, ge=0),
    db: Session = Depends(get_db)
):
    return job_service.list_jobs(
        db,
        team=team,
        job_status=job_status,
        limit=limit,
        offset=offset
    )


@router.get("/{job_id}", response_model=JobRead)
def get_job(
    job_id: str,
    db: Session = Depends(get_db)
):
    return job_service.get_job(db, job_id)


@router.post("/{job_id}/cancel", response_model=JobRead)
def cancel_job(
    job_id: str,
    db: Session = Depends(get_db)
):
    return job_service.cancel_job(db, job_id)