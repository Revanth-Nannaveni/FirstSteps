"""Who is calling, and what they may do.

Development identification only: the client sends the username in an X-User
header. Real sign-in (password or SSO) replaces `current_user` later; the role
and customer checks below stay the same.
"""
from fastapi import Depends, Header, HTTPException
from sqlalchemy import select
from sqlalchemy.orm import Session

from . import models
from .db import get_db

ROLES = ("maker", "checker", "admin")


def current_user(x_user: str | None = Header(None), db: Session = Depends(get_db)) -> models.User:
    if not x_user:
        raise HTTPException(401, "not signed in")
    user = db.scalar(select(models.User).filter_by(username=x_user.strip().lower()))
    if user is None or not user.active:
        raise HTTPException(401, f"unknown or inactive user {x_user}")
    return user


def require_admin(user: models.User = Depends(current_user)) -> models.User:
    if user.role != "admin":
        raise HTTPException(403, "only an admin can change master data")
    return user


def require_customer(user: models.User, customer_id: int) -> None:
    if not user.can_access(customer_id):
        raise HTTPException(403, "you don't have access to this customer")
