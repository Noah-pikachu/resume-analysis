from __future__ import annotations

import json
import re
from typing import Any, Optional

from fastapi import HTTPException

from app.config import get_settings

# Lazy import: avoids crashing app startup if the venv is missing
# `google-generativeai` (e.g. wrong Python / no `pip install -r requirements.txt`).
_genai: Optional[Any] = None


def _get_genai() -> Any:
    global _genai
    if _genai is not None:
        return _genai
    try:
        import google.generativeai as genai  # noqa: PLC0415
    except ImportError as e:  # pragma: no cover
        raise HTTPException(
            503,
            "The Gemini SDK is not installed. In the project backend, run: "
            "pip install -r requirements.txt (or: pip install google-generativeai)",
        ) from e
    _genai = genai
    return genai

PARSE_SYSTEM = """You extract structured resume data from raw text. Output a single valid JSON object only, no markdown.
Use these keys:
- full_name, email, phone (strings, may be empty)
- work_history: array of { "company", "title", "start" (YYYY-MM), "end" (YYYY-MM or "present"), "responsibilities" (string) }
- education: array of { "institution", "degree", "year" (optional, string) }
- skills: array of strings
Dates in work history MUST be YYYY-MM. If only year known, use YYYY-01. Derive from text carefully."""

ANALYSIS_SYSTEM = """You analyze a candidate (structured JSON) for HR in Malaysia. Output a single valid JSON object only, no markdown.

Include:
- job_fit_percentage: number 0-100
- job_fit_detail: { "summary": string, "strengths": [strings], "gaps": [strings] }
- salary_estimated_min, salary_estimated_max: positive numbers in MYR per month (gross, reasonable for Malaysia market for this profile)
- salary_risk: one of "overpaid", "underpaid", "fair" (compare implied current/market to estimated fair range; if unknown, use "fair")
- salary_detail: { "reasoning": string }
- stability_score: 0-100 (tenure patterns, gaps, job-hopping / short-stay signals, progression; use provided computed_career_metrics: job_count, avg_tenure_months, min/max/median, gap_months, roles_under_12_months, total_employed_months, career_span_months, per_role_tenures in your reasoning)
- stability_detail: { "summary": string, "factors": [strings], "job_hopping": { "outlook": string, "per_role_working_periods": string } } — outlook: whether the pattern suggests frequent job changes (many stints under ~12 months) or relatively stable tenures, grounded in the metrics. per_role_working_periods: one short paragraph on working period per role (typical months per role, notable very short or long stints) using per_role_tenures when available.
- career_progression_score: 0-100 (upward trajectory, title growth, skill depth)
- work_experience_credibility: { "real_vs_fake": string, "company_exists": string, "summary": string, "inconsistencies": [strings], "limitations": string } — assess internal consistency of work history (dates, titles, role progression) only. You have NO access to the web, company registries, or employer verification. Never claim you proved employment or that a company "exists" in the real world. For "real vs fake" use EXACTLY one of: "unable_to_detect" (insufficient or no work history, or not enough to judge), "inconclusive" (some signals but not enough to call), "generally_plausible" (no major internal contradictions in the text), "possible_red_flags" (e.g. overlapping full-time dates, implausible title jumps, vague or copy-paste blocks). For company existence use EXACTLY one of: "unable_to_verify" (default — you cannot search), "unable_to_detect" (no company names in data). If work_history is empty, set both to unable_to_detect / unable_to_detect and a short summary saying so. limitations: one sentence that this is resume-only and not a fact-check of employers.

If no job description is given, set job fit to "general employability" vs a typical next role in their field."""


def _get_model():
    genai = _get_genai()
    s = get_settings()
    if not s.gemini_api_key or not s.gemini_api_key.strip():
        raise HTTPException(503, "Gemini API key is not configured")
    genai.configure(api_key=s.gemini_api_key)
    return genai.GenerativeModel(
        s.gemini_model,
        generation_config=genai.GenerationConfig(
            response_mime_type="application/json",
            temperature=0.2,
        ),
    )


def _parse_json_text(text: str) -> dict[str, Any]:
    text = text.strip()
    m = re.search(r"```(?:json)?\s*([\s\S]*?)\s*```", text)
    if m:
        text = m.group(1)
    try:
        out = json.loads(text)
    except json.JSONDecodeError as e:
        raise HTTPException(500, f"Model returned invalid JSON: {e}") from e
    if not isinstance(out, dict):
        raise HTTPException(500, "Model did not return a JSON object")
    return out


def parse_resume_to_structured(raw_text: str) -> dict[str, Any]:
    if not raw_text or not raw_text.strip():
        raise HTTPException(400, "No text extracted from file")
    model = _get_model()
    user = f"{PARSE_SYSTEM}\n\n---\n\nResume text:\n{raw_text[:100000]}"
    resp = model.generate_content(user)
    text = getattr(resp, "text", None) or ""
    if not text and resp.candidates:
        parts: list[str] = []
        for c in resp.candidates:
            for p in c.content.parts:
                if getattr(p, "text", None):
                    parts.append(p.text)
        text = "".join(parts)
    return _parse_json_text(text)


def analyze_candidate(
    structured: dict[str, Any],
    career: dict[str, float | int],
    job_title: str | None,
    job_description: str | None,
) -> dict[str, Any]:
    model = _get_model()
    job_block = ""
    if job_title or job_description:
        job_block = f"\nTarget job title: {job_title or 'N/A'}\nJob description:\n{job_description or ''}\n"
    else:
        job_block = "\nNo specific target job: assess general employability in Malaysia.\n"

    payload = {
        "structured_resume": structured,
        "computed_career_metrics": career,
    }
    user = (
        f"{ANALYSIS_SYSTEM}\n\n{job_block}\n"
        f"Data:\n{json.dumps(payload, ensure_ascii=False)[:120000]}"
    )
    resp = model.generate_content(user)
    text = getattr(resp, "text", None) or ""
    if not text and resp.candidates:
        parts: list[str] = []
        for c in resp.candidates:
            for p in c.content.parts:
                if getattr(p, "text", None):
                    parts.append(p.text)
        text = "".join(parts)
    return _parse_json_text(text)
