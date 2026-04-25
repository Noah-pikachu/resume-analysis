from math import ceil
from typing import Optional

from fastapi import APIRouter, BackgroundTasks, Depends, File, Form, HTTPException, Query, UploadFile
from sqlalchemy import func, or_
from sqlalchemy.orm import Session

from app.database import get_db
from app.deps import get_current_user
from app.models import Candidate, CandidateStatus, UploadBatch, UploadBatchStatus, User
from app.schemas.candidate import CandidateDetail, CandidateListItem
from app.services.analysis_service import run_full_analysis_background
from app.services.resume_ingest import parse_and_structurize
from app.utils.file_handler import save_upload_file

router = APIRouter()


def _norm_position(p: Optional[str]) -> Optional[str]:
    if not p or not str(p).strip():
        return None
    return str(p).strip()[:255]


def _norm_ic(v: Optional[str]) -> Optional[str]:
    if not v or not str(v).strip():
        return None
    return str(v).strip().replace(" ", "")[:20]


def _schedule_full_analysis(
    background_tasks: BackgroundTasks,
    user_id: int,
    candidate: Candidate,
) -> None:
    if candidate.status != CandidateStatus.PARSED or not candidate.structured_data:
        return
    background_tasks.add_task(run_full_analysis_background, user_id, candidate.id)


@router.post("/upload", response_model=CandidateDetail, status_code=201)
async def upload_resume(
    background_tasks: BackgroundTasks,
    file: UploadFile = File(...),
    position: Optional[str] = Form(None),
    ic: Optional[str] = Form(None),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> Candidate:
    path, _name = await save_upload_file(file)
    c = Candidate(
        user_id=current_user.id,
        full_name="",
        position=_norm_position(position),
        ic=_norm_ic(ic),
        email=None,
        phone=None,
        raw_file_path=path,
        raw_text="",
        structured_data={},
        status=CandidateStatus.PENDING,
    )
    db.add(c)
    db.commit()
    db.refresh(c)
    try:
        parse_and_structurize(db, c)
    except Exception:
        db.refresh(c)
        if c.status != CandidateStatus.FAILED:
            c.status = CandidateStatus.FAILED
            db.commit()
    db.refresh(c)
    _schedule_full_analysis(background_tasks, current_user.id, c)
    return c


@router.post("/upload-bulk", response_model=dict, status_code=201)
async def upload_bulk(
    background_tasks: BackgroundTasks,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
    files: list[UploadFile] = File(...),
    position: Optional[str] = Form(None),
    ic: Optional[str] = Form(None),
) -> dict:
    if not files:
        raise HTTPException(400, "No files")
    b = UploadBatch(
        user_id=current_user.id,
        total_files=len(files),
        processed=0,
        failed=0,
        status=UploadBatchStatus.PROCESSING,
    )
    db.add(b)
    db.commit()
    db.refresh(b)

    pos_bulk = _norm_position(position)
    ic_bulk = _norm_ic(ic)
    for f in files:
        try:
            path, _n = await save_upload_file(f)
        except Exception:
            b.failed += 1
            continue
        c = Candidate(
            user_id=current_user.id,
            full_name="",
            position=pos_bulk,
            ic=ic_bulk,
            email=None,
            phone=None,
            raw_file_path=path,
            raw_text="",
            structured_data={},
            status=CandidateStatus.PENDING,
        )
        db.add(c)
        db.commit()
        db.refresh(c)
        try:
            parse_and_structurize(db, c)
        except Exception:
            b.failed += 1
            c.status = CandidateStatus.FAILED
            db.commit()
        else:
            b.processed += 1
            db.commit()
            db.refresh(c)
            _schedule_full_analysis(background_tasks, current_user.id, c)
    if b.failed == 0:
        b.status = UploadBatchStatus.COMPLETED
    else:
        b.status = UploadBatchStatus.PARTIAL_FAIL
    db.commit()
    return {
        "batch_id": b.id,
        "total": b.total_files,
        "processed": b.processed,
        "failed": b.failed,
        "status": b.status.value,
    }


@router.get("", response_model=dict)
def list_resumes(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
    page: int = Query(1, ge=1),
    page_size: int = Query(20, ge=1, le=100),
    search: Optional[str] = None,
    status: Optional[str] = None,
) -> dict:
    q = db.query(Candidate).filter(Candidate.user_id == current_user.id)
    if search and search.strip():
        s = f"%{search.strip().lower()}%"
        q = q.filter(
            or_(
                func.lower(Candidate.full_name).like(s),
                func.lower(func.coalesce(Candidate.email, "")).like(s),
                func.lower(func.coalesce(Candidate.position, "")).like(s),
                func.lower(func.coalesce(Candidate.ic, "")).like(s),
            )
        )
    if status:
        try:
            st = CandidateStatus(status)
            q = q.filter(Candidate.status == st)
        except ValueError:
            pass
    total = q.count()
    items = (
        q.order_by(Candidate.created_at.desc())
        .offset((page - 1) * page_size)
        .limit(page_size)
        .all()
    )
    return {
        "items": [CandidateListItem.model_validate(x) for x in items],
        "total": total,
        "page": page,
        "page_size": page_size,
        "total_pages": ceil(total / page_size) if page_size else 0,
    }


@router.get("/{candidate_id}", response_model=CandidateDetail)
def get_resume(
    candidate_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> Candidate:
    c = (
        db.query(Candidate)
        .filter(Candidate.id == candidate_id, Candidate.user_id == current_user.id)
        .first()
    )
    if not c:
        raise HTTPException(404, "Not found")
    return c


@router.delete("/{candidate_id}", status_code=204)
def delete_resume(
    candidate_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> None:
    c = (
        db.query(Candidate)
        .filter(Candidate.id == candidate_id, Candidate.user_id == current_user.id)
        .first()
    )
    if not c:
        raise HTTPException(404, "Not found")
    db.delete(c)
    db.commit()
    return None
