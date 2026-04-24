from __future__ import annotations

from app.models import SalaryRisk


def salary_risk_to_match_score(risk: str | None) -> float:
    if not risk:
        return 50.0
    r = risk.lower() if isinstance(risk, str) else ""
    if r == SalaryRisk.FAIR.value:
        return 100.0
    if r == SalaryRisk.OVERPAID.value:
        return 70.0
    if r == SalaryRisk.UNDERPAID.value:
        return 60.0
    return 50.0


def compute_candidate_credit_score(
    stability: float,
    job_fit: float,
    salary_match: float,
    career_progression: float,
) -> float:
    """Phase 1 formula from plan: weights 0.40, 0.30, 0.15, 0.15."""
    total = (
        max(0.0, min(100.0, float(stability))) * 0.40
        + max(0.0, min(100.0, float(job_fit))) * 0.30
        + max(0.0, min(100.0, float(salary_match))) * 0.15
        + max(0.0, min(100.0, float(career_progression))) * 0.15
    )
    return round(min(100.0, max(0.0, total)), 2)
