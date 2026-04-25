from __future__ import annotations

import logging
import random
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
from app.services import dsea_credit_service
from app.services.scoring_service import (
    compute_candidate_credit_score,
    salary_risk_to_match_score,
)

log = logging.getLogger(__name__)


def _as_float(x: Any, default: float = 0.0) -> float:
    try:
        v = float(x)
        if v != v:  # NaN
            return default
        return v
    except (TypeError, ValueError):
        return default


def _work_history_nonempty(structured: dict[str, Any]) -> bool:
    wh = structured.get("work_history") or structured.get("workHistory") or []
    return bool(isinstance(wh, list) and len(wh) > 0)


def _normalize_experience_credibility(
    structured: dict[str, Any],
    out: dict[str, Any],
) -> dict[str, Any]:
    has_work = _work_history_nonempty(structured)
    raw = out.get("work_experience_credibility")
    default_lim = (
        "Resume-only; does not contact employers, search the web, or check company registries. "
        "Not proof of real employment."
    )
    if not has_work:
        return {
            "real_vs_fake": "unable_to_detect",
            "company_exists": "unable_to_detect",
            "summary": "No work history in structured data; cannot assess if experience is genuine or fabricated.",
            "inconsistencies": [],
            "limitations": default_lim,
        }
    d: dict[str, Any] = raw if isinstance(raw, dict) else {}
    for k in ("summary", "limitations"):
        v = d.get(k)
        if v is not None and not str(v).strip():
            d.pop(k, None)
    rf = (d.get("real_vs_fake") or "").strip().lower().replace(" ", "_")
    ce = (d.get("company_exists") or "").strip().lower().replace(" ", "_")
    if rf not in (
        "unable_to_detect",
        "inconclusive",
        "generally_plausible",
        "possible_red_flags",
    ):
        d["real_vs_fake"] = "unable_to_detect"
    else:
        d["real_vs_fake"] = rf
    if ce not in ("unable_to_verify", "unable_to_detect"):
        d["company_exists"] = "unable_to_verify"
    else:
        d["company_exists"] = ce
    if not d.get("summary") or not str(d["summary"]).strip():
        d["summary"] = (
            "Not enough signal for a clear authenticity verdict; treat as "
            "unable to detect true vs false from the resume text alone."
        )
    inc = d.get("inconsistencies")
    if not isinstance(inc, list):
        d["inconsistencies"] = [] if inc is None else [str(inc)]
    else:
        d["inconsistencies"] = [str(x) for x in inc if str(x).strip()]
    d["limitations"] = (d.get("limitations") and str(d["limitations"]).strip()) or default_lim
    return d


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
    resume_credit = compute_candidate_credit_score(st, job_fit, sm, cp)
    loan_h: dict[str, Any] = {}
    dsea_adj = 0
    credit = resume_credit
    if c.ic and str(c.ic).strip():
        try:
            loan_h, credit, dsea_adj = dsea_credit_service.apply_to_resume_credit(
                c.ic, resume_credit
            )
        except Exception:
            log.exception("DSEA credit step failed; using resume-only score candidate_id=%s", c.id)
            loan_h = {"dsea": {"fetched": False, "error": "exception"}}
            credit = round(min(100.0, max(0.0, float(resume_credit))), 2)
            dsea_adj = 0
    st_detail_raw = out.get("stability_detail")
    st_detail: dict[str, Any] = st_detail_raw if isinstance(st_detail_raw, dict) else {}
    st_detail = {**st_detail, "career_tenure_metrics": {
        "short_role_threshold_months": 12,
        "roles_under_12_months": career.get("roles_under_12_months", 0),
        "total_employed_months": career.get("total_employed_months", 0.0),
        "median_tenure_months": career.get("median_tenure_months", 0.0),
        "career_span_months": career.get("career_span_months", 0.0),
        "per_role_tenures": career.get("per_role_tenures", []),
        # TODO: replace with real registry / API lookup; placeholder for UI + contract
        "company_exists": random.random() < 0.75,
    }}
    st_detail["work_experience_credibility"] = _normalize_experience_credibility(
        c.structured_data,
        out,
    )
    _reset_previous(db, candidate_id, job_id)
    credit_detail: dict[str, Any] = {
        "form_version": "phase1+dsea" if loan_h else "phase1",
        "stability": st,
        "job_fit": job_fit,
        "salary_match_score": sm,
        "career_progression": cp,
        "resume_composite": resume_credit,
    }
    if loan_h:
        d = loan_h.get("dsea") or {}
        credit_detail["dsea_tier"] = d.get("tier")
        credit_detail["dsea_score_adjustment"] = dsea_adj
        credit_detail["dsea_fetched"] = d.get("fetched")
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
        credit_score_detail=credit_detail,
        loan_history=loan_h,
    )
    db.add(a)
    c.status = CandidateStatus.ANALYZED
    db.commit()
    db.refresh(a)
    return a


def run_full_analysis_background(user_id: int, candidate_id: int) -> None:
    """Run the same job-agnostic full analysis as POST /api/analysis/run/{id} after the HTTP response.
    Uses a new DB session; failures are logged (e.g. Gemini 503) and do not affect the client.
    """
    from app.database import SessionLocal

    db = SessionLocal()
    try:
        run_for_candidate(db, user_id, candidate_id, None)
    except Exception:
        log.exception(
            "Background full analysis failed: candidate_id=%s user_id=%s",
            candidate_id,
            user_id,
        )
        try:
            db.rollback()
        except Exception:  # pragma: no cover
            pass
    finally:
        db.close()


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
