from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.database import get_db
from app.deps import get_current_user
from app.models import User
from app.schemas.common import LoginRequest, RegisterRequest, TokenResponse, UserPublic
from app.utils.auth import create_access_token, get_user_by_email, hash_password, verify_password

router = APIRouter()


@router.post("/register", response_model=UserPublic, status_code=201)
def register(data: RegisterRequest, db: Session = Depends(get_db)) -> UserPublic:
    if get_user_by_email(db, str(data.email)):
        raise HTTPException(400, "Email already registered")
    u = User(
        email=str(data.email).lower().strip(),
        name=data.name,
        password=hash_password(data.password),
    )
    db.add(u)
    db.commit()
    db.refresh(u)
    return UserPublic.model_validate(u)


@router.post("/login", response_model=TokenResponse)
def login(data: LoginRequest, db: Session = Depends(get_db)) -> TokenResponse:
    u = get_user_by_email(db, str(data.email).lower().strip())
    if not u or not verify_password(data.password, u.password):
        raise HTTPException(status.HTTP_401_UNAUTHORIZED, "Invalid credentials")
    token = create_access_token({"sub": str(u.id)})
    return TokenResponse(access_token=token)


@router.get("/me", response_model=UserPublic)
def me(user: User = Depends(get_current_user)) -> UserPublic:
    return UserPublic.model_validate(user)
