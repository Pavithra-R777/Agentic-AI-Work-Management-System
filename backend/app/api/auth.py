import hashlib
import hmac
import secrets
from typing import Literal
from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, EmailStr
from sqlalchemy.orm import Session
from app.database.database import get_db
from app.models.auth_user import AuthUser

router = APIRouter(prefix="/auth", tags=["Authentication"])


def hash_password(password: str, salt: str | None = None) -> str:
    salt = salt or secrets.token_hex(16)
    dk = hashlib.pbkdf2_hmac("sha256", password.encode("utf-8"), salt.encode("utf-8"), 100000)
    return f"{salt}${dk.hex()}"


def verify_password(password: str, stored_hash: str) -> bool:
    try:
        salt, hex_digest = stored_hash.split("$", 1)
    except ValueError:
        return False
    expected = hash_password(password, salt).split("$", 1)[1]
    return hmac.compare_digest(expected, hex_digest)


class RegisterRequest(BaseModel):
    name: str
    email: EmailStr
    password: str
    role: Literal["manager", "employee"] = "employee"


class LoginRequest(BaseModel):
    email: EmailStr
    password: str
    role: Literal["manager", "employee"] | None = None


@router.post("/register")
def register(payload: RegisterRequest, db: Session = Depends(get_db)):
    email = payload.email.strip().lower()
    if len(payload.password) < 4:
        raise HTTPException(status_code=400, detail="Password must be at least 4 characters")

    if db.query(AuthUser).filter(AuthUser.email == email).first():
        raise HTTPException(status_code=400, detail="An account with this email already exists")

    user = AuthUser(
        name=payload.name.strip(),
        email=email,
        password_hash=hash_password(payload.password),
        role=payload.role,
    )
    db.add(user)
    db.commit()
    db.refresh(user)

    return {
        "id": user.id,
        "name": user.name,
        "email": user.email,
        "role": user.role,
        "token": secrets.token_urlsafe(24),
    }


@router.post("/login")
def login(payload: LoginRequest, db: Session = Depends(get_db)):
    email = payload.email.strip().lower()
    user = db.query(AuthUser).filter(AuthUser.email == email).first()
    if not user or not verify_password(payload.password, user.password_hash):
        raise HTTPException(status_code=401, detail="Invalid email or password")

    if payload.role and user.role != payload.role:
        raise HTTPException(
            status_code=403,
            detail=f"This account is registered as {user.role}, not {payload.role}",
        )

    return {
        "id": user.id,
        "name": user.name,
        "email": user.email,
        "role": user.role,
        "token": secrets.token_urlsafe(24),
    }
