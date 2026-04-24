import os
import re
import uuid
from pathlib import Path
from typing import Optional

from fastapi import HTTPException, UploadFile

from app.config import get_settings

ALLOWED_EXT = {".pdf", ".docx"}


def ensure_upload_dir() -> Path:
    s = get_settings()
    p = Path(s.upload_dir)
    p.mkdir(parents=True, exist_ok=True)
    return p


def _ext_from_content_type(content_type: Optional[str]) -> Optional[str]:
    if not content_type:
        return None
    ct = content_type.split(";")[0].strip().lower()
    if ct == "application/pdf":
        return ".pdf"
    if ct in (
        "application/vnd.openxmlformats-officedocument.wordprocessingml.document",
        "application/msword",
    ):
        return ".docx"
    return None


def _ext_from_basename(basename: str) -> Optional[str]:
    m = re.search(r"(\.(pdf|docx))$", basename, re.IGNORECASE)
    if not m:
        return None
    ext = m.group(1).lower()
    if ext in ALLOWED_EXT:
        return ext
    return None


def safe_stored_filename(original_name: str, content_type: Optional[str]) -> str:
    """
    Pick .pdf or .docx from filename, else from Content-Type (drag/drop, blob URLs
    often omit the extension and break validation).
    """
    base = os.path.basename(original_name) or "file"
    ext = _ext_from_basename(base) or _ext_from_content_type(content_type)
    if not ext or ext not in ALLOWED_EXT:
        raise HTTPException(
            400,
            "Upload a PDF or Word file (.pdf or .docx).",
        )
    return f"{uuid.uuid4().hex}{ext}"


async def save_upload_file(upload: UploadFile) -> tuple[str, str]:
    s = get_settings()
    name = safe_stored_filename(upload.filename or "file", upload.content_type)
    out_dir = ensure_upload_dir()
    out_path = out_dir / name
    content = await upload.read()
    if len(content) > s.max_upload_bytes:
        raise HTTPException(400, "File too large")
    out_path.write_bytes(content)
    return str(out_path), name
