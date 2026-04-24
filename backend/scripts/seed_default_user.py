"""
Create a default login if it does not exist. Run from repo root or backend/:

  cd backend && source .venv/bin/activate
  python scripts/seed_default_user.py

Override with env: DEFAULT_USER_EMAIL, DEFAULT_USER_NAME, DEFAULT_USER_PASSWORD
"""
from __future__ import annotations

import os
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from app.database import SessionLocal  # noqa: E402
from app.models import User  # noqa: E402
from app.utils.auth import get_user_by_email, hash_password  # noqa: E402


def main() -> None:
    email = (os.environ.get("DEFAULT_USER_EMAIL", "admin@example.com") or "").lower().strip()
    name = os.environ.get("DEFAULT_USER_NAME", "Admin") or "Admin"
    password = os.environ.get("DEFAULT_USER_PASSWORD", "qweqwe11")
    if len(password) < 6:
        print("Password must be at least 6 characters", file=sys.stderr)
        sys.exit(1)
    db = SessionLocal()
    try:
        if get_user_by_email(db, email):
            print(f"User already exists: {email} (no changes)")
            return
        u = User(email=email, name=name, password=hash_password(password))
        db.add(u)
        db.commit()
        print(f"Created user: {email} (name: {name})")
    finally:
        db.close()


if __name__ == "__main__":
    main()
