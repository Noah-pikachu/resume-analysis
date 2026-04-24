"""
Compute job_count, tenure stats, and gap months from structured resume work history.
Expected date format in structured_data: YYYY-MM for start/end, or "present" for end.
"""
from __future__ import annotations

import re
from datetime import date, datetime
from typing import Any, Optional


def _parse_ym(s: str | None) -> Optional[date]:
    if not s or not str(s).strip():
        return None
    t = str(s).strip().lower()
    if t in ("present", "current", "now", "n/a", "—", "-"):
        return date.today()
    t = t.replace(" ", "")
    m = re.match(r"^(\d{4})-(\d{1,2})$", t)
    if m:
        y, mon = int(m.group(1)), int(m.group(2))
        return date(y, min(max(mon, 1), 12), 1)
    m2 = re.match(r"^(\d{4})$", t)
    if m2:
        y = int(m2.group(1))
        return date(y, 1, 1)
    try:
        d = datetime.fromisoformat(t[:10])
        return d.date()
    except Exception:
        return None


def _tenure_months(start: date, end: date) -> float:
    if end < start:
        return 0.0
    return max(0.0, (end.year - start.year) * 12.0 + (end.month - start.month) + 1.0)


def _median_float(xs: list[float]) -> float:
    if not xs:
        return 0.0
    s = sorted(xs)
    n = len(s)
    mid = n // 2
    if n % 2:
        return float(s[mid])
    return (s[mid - 1] + s[mid]) / 2.0


# Roles shorter than this count toward "short stint" / job-hopping style signals.
SHORT_ROLE_THRESHOLD_MONTHS = 12.0


def compute_career_metrics(structured: dict[str, Any]) -> dict[str, float | int | list]:
    work = structured.get("work_history") or structured.get("workHistory") or []
    if not isinstance(work, list) or not work:
        return {
            "job_count": 0,
            "avg_tenure_months": 0.0,
            "max_tenure_months": 0.0,
            "min_tenure_months": 0.0,
            "gap_months": 0.0,
            "roles_under_12_months": 0,
            "total_employed_months": 0.0,
            "median_tenure_months": 0.0,
            "career_span_months": 0.0,
            "per_role_tenures": [],
        }

    jobs: list[tuple[date, date, str, str]] = []
    for w in work:
        if not isinstance(w, dict):
            continue
        s = w.get("start") or w.get("start_date") or w.get("from")
        e = w.get("end") or w.get("end_date") or w.get("to")
        co = str(w.get("company") or "").strip() or "—"
        title = str(w.get("title") or "").strip() or "—"
        sd = _parse_ym(str(s) if s is not None else "")
        ed = _parse_ym(str(e) if e is not None else "")
        if not sd and not ed:
            continue
        if not ed:
            ed = date.today()
        if not sd:
            continue
        if ed < sd:
            ed = sd
        jobs.append((sd, ed, co, title))

    if not jobs:
        return {
            "job_count": 0,
            "avg_tenure_months": 0.0,
            "max_tenure_months": 0.0,
            "min_tenure_months": 0.0,
            "gap_months": 0.0,
            "roles_under_12_months": 0,
            "total_employed_months": 0.0,
            "median_tenure_months": 0.0,
            "career_span_months": 0.0,
            "per_role_tenures": [],
        }

    jobs.sort(key=lambda x: x[0])
    count = len(jobs)
    tenures = [_tenure_months(a, b) for a, b, _c, _t in jobs]
    per_role_tenures: list[dict[str, str | float]] = []
    for a, b, co, title in jobs:
        mo = _tenure_months(a, b)
        per_role_tenures.append(
            {
                "company": co,
                "title": title,
                "tenure_months": round(mo, 2),
            }
        )
    roles_short = sum(1 for t in tenures if t < SHORT_ROLE_THRESHOLD_MONTHS and t > 0)
    total_employed = sum(tenures)
    career_span = _tenure_months(jobs[0][0], jobs[-1][1])

    total_gap = 0.0
    for i in range(1, len(jobs)):
        prev_end = jobs[i - 1][1]
        cur_start = jobs[i][0]
        if cur_start > prev_end:
            total_gap += (cur_start.year - prev_end.year) * 12.0
            total_gap += cur_start.month - prev_end.month
            if cur_start.day < prev_end.day:
                total_gap -= 1.0
            total_gap = max(0.0, total_gap)

    avg = sum(tenures) / len(tenures) if tenures else 0.0
    med = _median_float(tenures)
    return {
        "job_count": int(count),
        "avg_tenure_months": round(avg, 2),
        "max_tenure_months": round(max(tenures), 2) if tenures else 0.0,
        "min_tenure_months": round(min(tenures), 2) if tenures else 0.0,
        "gap_months": round(total_gap, 2),
        "roles_under_12_months": int(roles_short),
        "total_employed_months": round(total_employed, 2),
        "median_tenure_months": round(med, 2),
        "career_span_months": round(career_span, 2),
        "per_role_tenures": per_role_tenures,
    }
