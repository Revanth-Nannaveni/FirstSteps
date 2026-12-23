"""Who is calling, and what they may do.

Sign-in is by email and password. The browser then holds a random session token in an HttpOnly cookie; the
database keeps only its hash. Company single sign-on can replace `/api/login` later: the role and customer checks
below stay the same.
"""
import hashlib
import hmac
import os
import secrets
import time
from datetime import datetime, timedelta

from fastapi import Cookie, Depends, HTTPException
from sqlalchemy import delete, func, or_, select
from sqlalchemy.orm import Session

from . import models
from .db import get_db

ROLES = ("maker", "checker", "admin")
COOKIE = "fs_session"
SESSION_HOURS = 12

# The seed's sample users, for development. Change their passwords (or make them inactive) before go-live.
SAMPLE_USERS = ("admin", "maker1", "checker1", "maker2", "checker2")
SAMPLE_DOMAIN = "firststeps.biz"
SAMPLE_PASSWORD = os.environ.get("SAMPLE_PASSWORD", "firststeps-dev")

MAX_FAILURES, FAILURE_WINDOW = 8, 300  # wrong passwords for one email, per seconds
_failures: dict[str, list[float]] = {}


def hash_password(password: str) -> str:
    salt = secrets.token_bytes(16)
    return f"scrypt${salt.hex()}${_scrypt(password, salt).hex()}"


def _scrypt(password: str, salt: bytes) -> bytes:
    return hashlib.scrypt(password.encode(), salt=salt, n=2**14, r=8, p=1)


def check_password(password: str, stored: str | None) -> bool:
    if not stored:
        _scrypt(password, b"0" * 16)  # take as long as a real check, so timing does not tell who has an account
        return False
    _, salt, expected = stored.split("$")
    return hmac.compare_digest(_scrypt(password, bytes.fromhex(salt)).hex(), expected)


def _token_hash(token: str) -> str:
    return hashlib.sha256(token.encode()).hexdigest()


def sign_in(db: Session, login: str, password: str) -> tuple[models.User, str]:
    """Check an email (or username) and password; returns the user and a new session token."""
    login = login.strip().lower()
    recent = [t for t in _failures.get(login, []) if time.monotonic() - t < FAILURE_WINDOW]
    if len(recent) >= MAX_FAILURES:
        raise HTTPException(429, "too many wrong passwords; wait a few minutes and try again")
    user = db.scalar(select(models.User).where(or_(func.lower(models.User.email) == login, models.User.username == login)))
    if not check_password(password, user.password_hash if user else None) or not user.active:
        _failures[login] = [*recent, time.monotonic()]
        raise HTTPException(401, "wrong email or password")
    _failures.pop(login, None)
    token = secrets.token_urlsafe(32)
    db.execute(delete(models.LoginSession).where(models.LoginSession.expires_at < datetime.now()))
    db.add(models.LoginSession(token_hash=_token_hash(token), user_id=user.id,
                               expires_at=datetime.now() + timedelta(hours=SESSION_HOURS)))
    db.commit()
    return user, token


def sign_out(db: Session, token: str | None) -> None:
    if token:
        db.execute(delete(models.LoginSession).where(models.LoginSession.token_hash == _token_hash(token)))
        db.commit()


def give_sample_users_a_login(db: Session) -> None:
    """Sample users without a password get the development email and password; real users are never touched."""
    users = db.scalars(select(models.User).where(models.User.username.in_(SAMPLE_USERS),
                                                 models.User.password_hash.is_(None))).all()
    if users:
        hashed = hash_password(SAMPLE_PASSWORD)
        for user in users:
            user.email = user.email or f"{user.username}@{SAMPLE_DOMAIN}"
            user.password_hash = hashed
        db.commit()


def current_user(fs_session: str | None = Cookie(None), db: Session = Depends(get_db)) -> models.User:
    if not fs_session:
        raise HTTPException(401, "not signed in")
    user = db.scalar(select(models.User).join(models.LoginSession, models.LoginSession.user_id == models.User.id)
                     .where(models.LoginSession.token_hash == _token_hash(fs_session),
                            models.LoginSession.expires_at > datetime.now()))
    if user is None or not user.active:
        raise HTTPException(401, "your sign-in has ended; sign in again")
    return user


def require_admin(user: models.User = Depends(current_user)) -> models.User:
    if user.role != "admin":
        raise HTTPException(403, "only an admin can change master data")
    return user


def require_customer(user: models.User, customer_id: int) -> None:
    if not user.can_access(customer_id):
        raise HTTPException(403, "you don't have access to this customer")
