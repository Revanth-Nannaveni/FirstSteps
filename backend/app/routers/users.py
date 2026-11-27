from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from .. import models, schemas
from ..auth import current_user, require_admin
from ..db import get_db

router = APIRouter(prefix="/api", tags=["users"])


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
    user.username, user.name, user.role, user.active = body.username, body.name, body.role, body.active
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
