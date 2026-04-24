from typing import List, Optional

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session

from app.database import get_db
from app.deps import get_current_user
from app.models import Analysis, Candidate, User
from app.schemas.analysis import AnalysisCompareRow, AnalysisOut
from app.services import analysis_service

router = APIRouter()


def _analysis_to_out(a: Analysis) -> AnalysisOut:
    data = {c.name: getattr(a, c.name) for c in a.__table__.columns}
    r = data.get("salary_risk")
    if r is not None and hasattr(r, "value"):
        data["salary_risk"] = r.value
    return AnalysisOut.model_validate(data)


@router.get("/compare", response_model=List[AnalysisCompareRow])
def compare(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
    ids: list[int] = Query(..., min_length=2),
) -> list[AnalysisCompareRow]:
    seen: set[int] = set()
    for i in ids:
        if i in seen:
            raise HTTPException(400, "Duplicate candidate ids")
        seen.add(i)
    out: list[AnalysisCompareRow] = []
    for cid in ids:
        c = (
            db.query(Candidate)
            .filter(Candidate.id == cid, Candidate.user_id == current_user.id)
            .first()
        )
        if not c:
            raise HTTPException(404, f"Candidate {cid} not found")
        a = analysis_service.latest_analysis(db, current_user.id, cid)
        out.append(
            AnalysisCompareRow(
                candidate_id=c.id,
                full_name=c.full_name,
                analysis=_analysis_to_out(a) if a else None,
            )
        )
    return out


@router.post("/run/{candidate_id}", response_model=AnalysisOut, status_code=201)
def run_analysis(
    candidate_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> AnalysisOut:
    a = analysis_service.run_for_candidate(db, current_user.id, candidate_id, job=None)
    return _analysis_to_out(a)


@router.post(
    "/match/{candidate_id}/{job_id}", response_model=AnalysisOut, status_code=201
)
def run_match(
    candidate_id: int,
    job_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> AnalysisOut:
    job = analysis_service.get_job_owned(db, current_user.id, job_id)
    if not job:
        raise HTTPException(404, "Job not found")
    a = analysis_service.run_for_candidate(db, current_user.id, candidate_id, job=job)
    return _analysis_to_out(a)


@router.get("/{candidate_id}", response_model=Optional[AnalysisOut])
def get_analysis(
    candidate_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> Optional[AnalysisOut]:
    """Returns null when no report exists yet (upload/parse do not run analysis)."""
    a = analysis_service.latest_analysis(db, current_user.id, candidate_id)
    if not a:
        return None
    return _analysis_to_out(a)
