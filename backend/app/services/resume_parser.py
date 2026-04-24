from pathlib import Path

import docx
import pdfplumber


def extract_text_from_path(file_path: str) -> str:
    path = Path(file_path)
    suffix = path.suffix.lower()
    if suffix == ".pdf":
        return _extract_pdf(path)
    if suffix == ".docx":
        return _extract_docx(path)
    raise ValueError(f"Unsupported file type: {suffix}")


def _extract_pdf(path: Path) -> str:
    parts: list[str] = []
    with pdfplumber.open(str(path)) as pdf:
        for page in pdf.pages:
            t = page.extract_text()
            if t:
                parts.append(t)
    return "\n\n".join(parts).strip()


def _extract_docx(path: Path) -> str:
    d = docx.Document(str(path))
    return "\n\n".join(p.text for p in d.paragraphs if p.text).strip()
