from typing import List

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.schemas.candidate import CandidateListItem

from app.database import get_db
from app.deps import get_current_user
from app.models import Analysis, JobPosition, User
from app.schemas.job import JobCreate, JobOut, JobUpdate

router = APIRouter()


@router.post("", response_model=JobOut, status_code=201)
def create_job(
    data: JobCreate,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> JobPosition:
    j = JobPosition(
        user_id=current_user.id,
        title=data.title,
        description=data.description or "",
        salary_min=data.salary_min,
        salary_max=data.salary_max,
    )
    db.add(j)
    db.commit()
    db.refresh(j)
    return j


@router.get("", response_model=List[JobOut])
def list_jobs(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> List[JobPosition]:
    return (
        db.query(JobPosition)
        .filter(JobPosition.user_id == current_user.id)
        .order_by(JobPosition.created_at.desc())
        .all()
    )


@router.get("/{job_id}/matches", response_model=List[CandidateListItem])
def job_matches(
    job_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> List[CandidateListItem]:
    j = (
        db.query(JobPosition)
        .filter(JobPosition.id == job_id, JobPosition.user_id == current_user.id)
        .first()
    )
    if not j:
        raise HTTPException(404, "Not found")
    rows = (
        db.query(Analysis)
        .filter(Analysis.job_position_id == job_id)
        .all()
    )
    out: list[CandidateListItem] = []
    seen: set[int] = set()
    for a in rows:
        c = a.candidate
        if c.user_id != current_user.id or c.id in seen:
            continue
        seen.add(c.id)
        out.append(CandidateListItem.model_validate(c))
    return out


@router.get("/{job_id}", response_model=JobOut)
def get_job(
    job_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> JobPosition:
    j = (
        db.query(JobPosition)
        .filter(JobPosition.id == job_id, JobPosition.user_id == current_user.id)
        .first()
    )
    if not j:
        raise HTTPException(404, "Not found")
    return j


@router.put("/{job_id}", response_model=JobOut)
def update_job(
    job_id: int,
    data: JobUpdate,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> JobPosition:
    j = (
        db.query(JobPosition)
        .filter(JobPosition.id == job_id, JobPosition.user_id == current_user.id)
        .first()
    )
    if not j:
        raise HTTPException(404, "Not found")
    if data.title is not None:
        j.title = data.title
    if data.description is not None:
        j.description = data.description
    if data.salary_min is not None:
        j.salary_min = data.salary_min
    if data.salary_max is not None:
        j.salary_max = data.salary_max
    db.commit()
    db.refresh(j)
    return j


@router.delete("/{job_id}", status_code=204)
def delete_job(
    job_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> None:
    j = (
        db.query(JobPosition)
        .filter(JobPosition.id == job_id, JobPosition.user_id == current_user.id)
        .first()
    )
    if not j:
        raise HTTPException(404, "Not found")
    db.delete(j)
    db.commit()
    return None
