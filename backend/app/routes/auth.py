import hashlib
import hmac
import os
from datetime import datetime, timedelta, timezone

import jwt
from fastapi import APIRouter, Depends, HTTPException
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from pydantic import BaseModel, Field
from sqlalchemy import select
from sqlalchemy.orm import Session

from app import config
from app.database import get_db
from app.models import User

router = APIRouter(prefix="/api/auth", tags=["Authentication"])
bearer = HTTPBearer(auto_error=False)


class Credentials(BaseModel):
    email: str = Field(min_length=3, max_length=200)
    password: str = Field(min_length=8, max_length=200)


def hash_password(password: str, salt: bytes) -> str:
    digest = hashlib.scrypt(password.encode(), salt=salt, n=2**14, r=8, p=1)
    return f"{salt.hex()}:{digest.hex()}"


def secret() -> str:
    if len(config.SECRET_KEY) < 32:
        raise HTTPException(500, "Set SECRET_KEY (32+ characters) in .env")
    return config.SECRET_KEY


def token(user: User) -> dict:
    expires = datetime.now(timezone.utc) + timedelta(minutes=60)
    return {"access_token": jwt.encode(
        {"sub": str(user.id), "exp": expires}, secret(), algorithm="HS256")}


def current_user(auth: HTTPAuthorizationCredentials | None = Depends(bearer),
                 db: Session = Depends(get_db)) -> User:
    try:
        data = jwt.decode(auth.credentials if auth else "", secret(),
                          algorithms=["HS256"])
        user = db.get(User, int(data["sub"]))
    except (jwt.InvalidTokenError, KeyError, ValueError):
        user = None
    if user is None:
        raise HTTPException(401, "Please log in")
    return user


@router.post("/register")
def register(body: Credentials, db: Session = Depends(get_db)):
    secret()
    if db.scalar(select(User.id).limit(1)):
        raise HTTPException(403, "An owner account already exists. Log in.")
    user = User(email=body.email.lower(),
                password_hash=hash_password(body.password, os.urandom(16)))
    db.add(user)
    db.commit()
    return token(user)


@router.post("/login")
def login(body: Credentials, db: Session = Depends(get_db)):
    user = db.scalar(select(User).where(User.email == body.email.lower()))
    if user:
        salt = bytes.fromhex(user.password_hash.split(":")[0])
        if hmac.compare_digest(hash_password(body.password, salt), user.password_hash):
            return token(user)
    raise HTTPException(401, "Wrong email or password")


@router.get("/me")
def me(user: User = Depends(current_user)):
    return {"email": user.email}
