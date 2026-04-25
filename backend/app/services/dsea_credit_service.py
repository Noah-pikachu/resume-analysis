"""
DSEA / Paylaju credit-report API — optional enrichment during full analysis when candidate.ic is set.

Tier rules (per product spec):
  * Record not found  → Low
  * Record found, no active overdue  → Medium
  * active_overdue_duration > 0  → High
  * active_overdue_duration > 0 and any blacklist hit (blacklisted_count >= 1)  → Critical
"""
from __future__ import annotations

import json
import logging
from typing import Any, Optional

import httpx

from app.config import get_settings

log = logging.getLogger(__name__)

TIER_LOW = "Low"
TIER_MEDIUM = "Medium"
TIER_HIGH = "High"
TIER_CRITICAL = "Critical"
# Additive adjustment to the resume-based composite (0–100) after DSEA.
_SCORE_ADJUST: dict[str, int] = {
    TIER_LOW: 0,
    TIER_MEDIUM: 0,
    TIER_HIGH: -20,
    TIER_CRITICAL: -40,
}


def _low_default_dsea(
    source: str,
    platform: Optional[str] = None,
) -> dict[str, Any]:
    """When the API errors or returns an unusable body, store tier Low (no negative UX copy in DB)."""
    out: dict[str, Any] = {
        "fetched": True,
        "tier": TIER_LOW,
        "score_adjustment": 0,
        "source": source,
    }
    if platform:
        out["platform"] = platform
    return {"dsea": out}


def _truthy_status(v: Any) -> bool:
    if v is True or v == 1:
        return True
    if isinstance(v, str) and v.strip().lower() in ("true", "1", "yes"):
        return True
    return False


def _to_int(x: Any) -> int:
    if x is None:
        return 0
    if isinstance(x, bool):
        return int(x)
    if isinstance(x, (int, float)):
        return int(x)
    s = str(x).strip()
    if not s:
        return 0
    try:
        return int(float(s))
    except (TypeError, ValueError):
        return 0


def _classify_tier(payload: dict[str, Any]) -> tuple[str, dict[str, Any]]:
    """From parsed JSON body, return (tier, summary for storage)."""
    st = payload.get("status")
    msg = (payload.get("msg") or "") or ""
    code = payload.get("code")
    if not _truthy_status(st):
        mlow = str(msg).lower()
        if "record not found" in mlow or code == 150098:
            return TIER_LOW, {"source": "not_found", "api_msg": msg, "api_code": code}
        # Transient/unknown API messages — default to Low, do not surface raw msg in UI
        return TIER_LOW, {"source": "api_rejected_default_low", "api_code": code}

    data = payload.get("data") or {}
    acct = data.get("account") or {}
    overdue = _to_int(acct.get("active_overdue_duration"))
    blacklisted_count = _to_int(acct.get("blacklisted_count"))
    blacklists = data.get("blacklists")
    blacklists_len = len(blacklists) if isinstance(blacklists, list) else 0
    blacklisted = max(blacklisted_count, blacklists_len)

    summary = {
        "api_msg": msg,
        "api_code": code,
        "active_overdue_duration": overdue,
        "blacklisted_count": blacklisted,
    }

    if overdue > 0 and blacklisted >= 1:
        return TIER_CRITICAL, summary
    if overdue > 0:
        return TIER_HIGH, summary
    return TIER_MEDIUM, summary


def _multipart_form(platform: str, nric: str) -> dict[str, tuple[None, str]]:
    """DSEA expects multipart/form-data. Use (None, value) so httpx encodes as form fields, not file uploads."""
    return {
        "platform": (None, platform),
        "nric": (None, nric),
    }


def fetch_and_evaluate(nric: str) -> dict[str, Any]:
    """
    Returns a dict for Analysis.loan_history (under key "dsea") with tier, flags, and no full NRIC.
    On HTTP/parse errors, returns { "dsea": { "fetched": False, "error": "..." } }.
    """
    n = (nric or "").strip()
    if not n:
        return {"dsea": {"skipped": True, "reason": "no_nric"}}

    s = get_settings()
    if not s.dsea_credit_enabled:
        return {"dsea": {"skipped": True, "reason": "disabled_in_config"}}

    url = (s.dsea_credit_report_url or "").strip()
    pl = (s.dsea_platform or "paylaju").strip() or "paylaju"
    if not url:
        return _low_default_dsea("url_not_set", platform=pl)

    form = _multipart_form(pl, n)
    timeout = float(s.dsea_request_timeout or 20.0)
    # Do not set Content-Type: httpx adds multipart/form-data; boundary=... for files= multipart.
    headers: dict[str, str] = {}
    auth = (s.dsea_authorization or "").strip()
    if auth:
        headers["Authorization"] = (
            auth if auth.lower().startswith("basic ") else f"Basic {auth}"
        )
    try:
        with httpx.Client(timeout=timeout) as client:
            r = client.post(url, files=form, headers=headers)
            r.raise_for_status()
            payload = r.json()
    except httpx.HTTPError as e:
        log.warning("DSEA credit-report HTTP error: %s", e)
        return _low_default_dsea("http_error", platform=pl)
    except (json.JSONDecodeError, TypeError) as e:
        log.warning("DSEA credit-report bad JSON: %s", e)
        return _low_default_dsea("json_error", platform=pl)

    if not isinstance(payload, dict):
        return _low_default_dsea("invalid_response", platform=pl)

    tier, part = _classify_tier(payload)
    adj = _SCORE_ADJUST.get(tier, 0)
    return {
        "dsea": {
            "fetched": True,
            "platform": pl,
            "tier": tier,
            "score_adjustment": adj,
            **part,
        }
    }


def apply_to_resume_credit(
    nric: Optional[str],
    resume_composite: float,
) -> tuple[dict[str, Any], float, int]:
    """
    If nric is empty, return ({}, resume_composite, 0).
    Otherwise call API and return (loan_history fragment, final_score, adjustment_applied).
    """
    n = (nric or "").strip()
    if not n:
        return {}, round(min(100.0, max(0.0, float(resume_composite))), 2), 0

    lh = fetch_and_evaluate(n)
    d = lh.get("dsea") or {}
    if not d.get("fetched") or d.get("skipped"):
        return lh, round(min(100.0, max(0.0, float(resume_composite))), 2), 0

    tier = d.get("tier")
    adj = int(d.get("score_adjustment", _SCORE_ADJUST.get(str(tier), 0) if tier else 0))
    final = float(resume_composite) + adj
    final = round(min(100.0, max(0.0, final)), 2)
    return lh, final, adj
