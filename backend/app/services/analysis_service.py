from __future__ import annotations

from typing import Any, Optional

from fastapi import HTTPException
from sqlalchemy.orm import Session

from app.models import (
    Analysis,
    Candidate,
    CandidateStatus,
    JobPosition,
    SalaryRisk,
)
from app.services.career_metrics import compute_career_metrics
from app.services import gemini_service
from app.services.scoring_service import (
    compute_candidate_credit_score,
    salary_risk_to_match_score,
)


def _as_float(x: Any, default: float = 0.0) -> float:
    try:
        v = float(x)
        if v != v:  # NaN
            return default
        return v
    except (TypeError, ValueError):
        return default


def _map_salary_risk(s: str | None) -> SalaryRisk:
    if not s:
        return SalaryRisk.FAIR
    v = str(s).lower()
    for r in SalaryRisk:
        if r.value == v:
            return r
    return SalaryRisk.FAIR


def _reset_previous(
    db: Session,
    candidate_id: int,
    job_position_id: Optional[int],
) -> None:
    q = db.query(Analysis).filter(Analysis.candidate_id == candidate_id)
    if job_position_id is not None:
        q = q.filter(Analysis.job_position_id == job_position_id)
    else:
        q = q.filter(Analysis.job_position_id.is_(None))
    for row in q.all():
        db.delete(row)


def run_for_candidate(
    db: Session,
    user_id: int,
    candidate_id: int,
    job: Optional[JobPosition],
) -> Analysis:
    c = (
        db.query(Candidate)
        .filter(
            Candidate.id == candidate_id,
            Candidate.user_id == user_id,
        )
        .first()
    )
    if not c:
        raise HTTPException(404, "Candidate not found")
    if c.status not in (CandidateStatus.PARSED, CandidateStatus.ANALYZED):
        raise HTTPException(400, "Candidate must be parsed first")
    if not c.structured_data:
        raise HTTPException(400, "No structured resume data")

    job_id: Optional[int] = job.id if job else None
    career = compute_career_metrics(c.structured_data)
    out = gemini_service.analyze_candidate(
        c.structured_data,
        career,
        job.title if job else None,
        job.description if job else None,
    )

    job_fit = _as_float(out.get("job_fit_percentage") or out.get("job_fit"), 50.0)
    st = _as_float(out.get("stability_score"), 50.0)
    s_min = out.get("salary_estimated_min")
    s_max = out.get("salary_estimated_max")
    sal_risk = _map_salary_risk(
        (out.get("salary_risk") or (out.get("salary_detail") or {}).get("risk"))
    )
    cp = _as_float(out.get("career_progression_score"), 50.0)
    sm = salary_risk_to_match_score(sal_risk.value)
    credit = compute_candidate_credit_score(st, job_fit, sm, cp)
    st_detail_raw = out.get("stability_detail")
    st_detail: dict[str, Any] = st_detail_raw if isinstance(st_detail_raw, dict) else {}
    st_detail = {**st_detail, "career_tenure_metrics": {
        "short_role_threshold_months": 12,
        "roles_under_12_months": career.get("roles_under_12_months", 0),
        "total_employed_months": career.get("total_employed_months", 0.0),
        "median_tenure_months": career.get("median_tenure_months", 0.0),
        "career_span_months": career.get("career_span_months", 0.0),
        "per_role_tenures": career.get("per_role_tenures", []),
    }}
    _reset_previous(db, candidate_id, job_id)
    a = Analysis(
        candidate_id=c.id,
        job_position_id=job_id,
        job_fit_percentage=job_fit,
        job_fit_detail=(out.get("job_fit_detail") or {}) if isinstance(out.get("job_fit_detail"), dict) else {"raw": out.get("job_fit_detail")},
        salary_estimated_min=_as_float(s_min, 0) if s_min is not None else None,
        salary_estimated_max=_as_float(s_max, 0) if s_max is not None else None,
        salary_risk=sal_risk,
        salary_detail=(out.get("salary_detail") or {}) if isinstance(out.get("salary_detail"), dict) else {},
        job_count=career["job_count"] if career else None,
        avg_tenure_months=career["avg_tenure_months"] if career else None,
        max_tenure_months=career["max_tenure_months"] if career else None,
        min_tenure_months=career["min_tenure_months"] if career else None,
        gap_months=career["gap_months"] if career else None,
        stability_score=st,
        stability_detail=st_detail,
        candidate_credit_score=credit,
        credit_score_detail={
            "form_version": "phase1",
            "stability": st,
            "job_fit": job_fit,
            "salary_match_score": sm,
            "career_progression": cp,
        },
    )
    db.add(a)
    c.status = CandidateStatus.ANALYZED
    db.commit()
    db.refresh(a)
    return a


def latest_analysis(
    db: Session,
    user_id: int,
    candidate_id: int,
) -> Optional[Analysis]:
    c = (
        db.query(Candidate)
        .filter(Candidate.id == candidate_id, Candidate.user_id == user_id)
        .first()
    )
    if not c:
        return None
    return (
        db.query(Analysis)
        .filter(Analysis.candidate_id == candidate_id)
        .order_by(Analysis.created_at.desc())
        .first()
    )


def get_job_owned(db: Session, user_id: int, job_id: int) -> Optional[JobPosition]:
    return (
        db.query(JobPosition)
        .filter(JobPosition.id == job_id, JobPosition.user_id == user_id)
        .first()
    )
