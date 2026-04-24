"""
Verify GEMINI_API_KEY and model. Run from backend/:

  python scripts/check_gemini.py

Exits 0 on success, 1 on error. Does not print the API key.
"""
from __future__ import annotations

import sys
from pathlib import Path

_ROOT = Path(__file__).resolve().parent.parent
if str(_ROOT) not in sys.path:
    sys.path.insert(0, str(_ROOT))


def main() -> int:
    from app.config import get_settings  # noqa: E402

    s = get_settings()
    key = (s.gemini_api_key or "").strip()
    if not key:
        print("FAIL: GEMINI_API_KEY is empty. Set it in the repo .env (or environment).")
        return 1

    model_name = (s.gemini_model or "gemini-1.5-flash").strip() or "gemini-1.5-flash"

    try:
        import google.generativeai as genai
    except ImportError:
        print("FAIL: install the SDK: pip install google-generativeai")
        return 1

    def _parts_text(resp) -> str:
        out: list[str] = []
        for c in getattr(resp, "candidates", None) or []:
            content = getattr(c, "content", None)
            if not content or not getattr(content, "parts", None):
                continue
            for p in content.parts:
                t = getattr(p, "text", None)
                if t:
                    out.append(t)
        return "".join(out).strip()

    try:
        genai.configure(api_key=key)
        model = genai.GenerativeModel(
            model_name,
            generation_config=genai.GenerationConfig(
                max_output_tokens=256,
                temperature=0.0,
            ),
        )
        r = model.generate_content("Reply with a single word: OK")
        text = _parts_text(r)
        if not text:
            # Fall back to quick accessor (can raise if blocked / no parts)
            try:
                text = (getattr(r, "text", None) or "").strip()
            except Exception:
                text = ""
    except Exception as e:
        err = str(e)
        if "API key" in err or "API_KEY" in err or "401" in err or "403" in err:
            print("FAIL: Authentication error — check GEMINI_API_KEY and billing/quota.")
        else:
            print("FAIL: Gemini call raised an error:")
        if len(err) > 800:
            err = err[:800] + "…"
        print(f"  {err}")
        return 1

    if not text:
        print("NOTE: The API accepted the key, but the model returned no text (safety block or model name issue).")
        print("  If your key is new, wait a few minutes, confirm billing for this API, and try again.")
        return 0

    print("OK: Gemini API key is working.")
    print(f"  Model: {model_name}")
    print(f"  Response preview: {text[:200]!r}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
