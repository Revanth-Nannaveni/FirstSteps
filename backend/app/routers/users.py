from fastapi import APIRouter, Cookie, Depends, HTTPException, Request, Response
from sqlalchemy import delete, func, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from .. import models, schemas
from ..auth import COOKIE, SESSION_HOURS, current_user, hash_password, require_admin, sign_in, sign_out
from ..db import get_db

router = APIRouter(prefix="/api", tags=["users"])


@router.post("/login", response_model=schemas.UserOut)
def login(body: schemas.LoginIn, request: Request, response: Response, db: Session = Depends(get_db)):
    user, token = sign_in(db, body.email, body.password)
    response.set_cookie(COOKIE, token, max_age=SESSION_HOURS * 3600, path="/api", httponly=True, samesite="strict",
                        secure=request.url.scheme == "https")
    return user


@router.post("/logout", status_code=204)
def logout(response: Response, fs_session: str | None = Cookie(None), db: Session = Depends(get_db)):
    sign_out(db, fs_session)
    response.delete_cookie(COOKIE, path="/api", httponly=True, samesite="strict")


@router.get("/me", response_model=schemas.UserOut)
def me(user: models.User = Depends(current_user)):
    return user


@router.get("/users", response_model=list[schemas.UserOut], dependencies=[Depends(require_admin)])
def list_users(db: Session = Depends(get_db)):
    return db.scalars(select(models.User).order_by(models.User.username)).all()


def _apply(db: Session, user: models.User, body: schemas.UserIn) -> None:
    customers = db.scalars(select(models.Customer).where(models.Customer.id.in_(body.customer_ids))).all()
    if len(customers) != len(set(body.customer_ids)):
        raise HTTPException(422, "unknown customer id")
    email = body.email.lower() if body.email else None
    if email and db.scalar(select(models.User.id).where(func.lower(models.User.email) == email, models.User.id != (user.id or 0))):
        raise HTTPException(409, f"another user already signs in with {email}")
    user.username, user.name, user.role, user.active = body.username, body.name, body.role, body.active
    user.email = email
    if body.password:
        user.password_hash = hash_password(body.password)
        if user.id:  # a new password signs the user out everywhere
            db.execute(delete(models.LoginSession).where(models.LoginSession.user_id == user.id))
    user.customers = list(customers)


@router.post("/users", response_model=schemas.UserOut, status_code=201, dependencies=[Depends(require_admin)])
def create_user(body: schemas.UserIn, db: Session = Depends(get_db)):
    user = models.User()
    _apply(db, user, body)
    db.add(user)
    try:
        db.commit()
    except IntegrityError:
        raise HTTPException(409, f"username {body.username} already exists")
    return user


@router.put("/users/{user_id}", response_model=schemas.UserOut)
def update_user(user_id: int, body: schemas.UserIn, db: Session = Depends(get_db),
                admin: models.User = Depends(require_admin)):
    user = db.get(models.User, user_id)
    if user is None:
        raise HTTPException(404, "user not found")
    if user.id == admin.id and (body.role != "admin" or not body.active):
        raise HTTPException(422, "you can't remove your own admin access")
    _apply(db, user, body)
    try:
        db.commit()
    except IntegrityError:
        raise HTTPException(409, f"username {body.username} already exists")
    return user
