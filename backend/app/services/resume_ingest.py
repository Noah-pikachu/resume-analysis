from __future__ import annotations

from sqlalchemy.orm import Session

from app.models import Candidate, CandidateStatus
from app.services import gemini_service
from app.services.resume_parser import extract_text_from_path


def parse_and_structurize(db: Session, c: Candidate) -> None:
    try:
        text = extract_text_from_path(c.raw_file_path)
    except Exception as e:
        c.status = CandidateStatus.FAILED
        c.raw_text = c.raw_text or f""
        db.commit()
        raise e

    c.raw_text = text
    db.commit()
    try:
        structured = gemini_service.parse_resume_to_structured(text)
    except Exception:
        c.status = CandidateStatus.FAILED
        db.commit()
        raise
    c.structured_data = structured
    c.full_name = str(
        structured.get("full_name")
        or structured.get("name")
        or c.full_name
        or "Unknown"
    )[:255]
    c.email = (structured.get("email") and str(structured.get("email"))[:255]) or c.email
    c.phone = (structured.get("phone") and str(structured.get("phone"))[:50]) or c.phone
    c.status = CandidateStatus.PARSED
    db.commit()
    db.refresh(c)
