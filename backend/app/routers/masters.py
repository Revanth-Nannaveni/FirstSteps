from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import func, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from .. import models, schemas, services
from ..auth import current_user, require_admin, require_customer
from ..db import get_db

# Any signed-in user can read master data; only admins change it.
router = APIRouter(prefix="/api", tags=["master data"], dependencies=[Depends(current_user)])
ADMIN = [Depends(require_admin)]


def _versioned(path: str, model, schema_in, schema_out, key_fields: tuple[str, ...]):
    """GET lists the latest version per key; POST with an existing key adds a new version."""

    def list_rows(all_versions: bool = False, db: Session = Depends(get_db)):
        order = [getattr(model, k) for k in key_fields] + [model.version.desc()]
        rows = db.scalars(select(model).order_by(*order)).all()
        if all_versions:
            return rows
        seen, latest = set(), []
        for row in rows:
            key = tuple(getattr(row, k) for k in key_fields)
            if key not in seen:
                seen.add(key)
                latest.append(row)
        return latest

    def create_row(body: schema_in, db: Session = Depends(get_db)):
        data = body.model_dump(exclude_none=True)
        key = {k: data[k] for k in key_fields}
        current = db.scalar(select(func.max(model.version)).filter_by(**key)) or 0
        row = model(**data, version=current + 1)
        db.add(row)
        db.commit()
        return row

    def history(id: int, db: Session = Depends(get_db)):
        row = db.get(model, id)
        if row is None:
            raise HTTPException(404)
        key = {k: getattr(row, k) for k in key_fields}
        return db.scalars(select(model).filter_by(**key).order_by(model.version.desc())).all()

    router.add_api_route(path, list_rows, methods=["GET"], response_model=list[schema_out])
    router.add_api_route(path, create_row, methods=["POST"], response_model=schema_out, status_code=201,
                         dependencies=ADMIN)
    router.add_api_route(f"{path}/{{id}}/history", history, methods=["GET"], response_model=list[schema_out])


_versioned("/yarn-prices", models.YarnPrice, schemas.YarnPriceIn, schemas.YarnPriceOut, ("code", "season"))
_versioned("/fabric-processes", models.FabricProcess, schemas.FabricProcessIn, schemas.FabricProcessOut, ("code",))
_versioned("/trims", models.Trim, schemas.TrimIn, schemas.TrimOut, ("code",))
_versioned("/cpm-rates", models.CpmRate, schemas.CpmRateIn, schemas.CpmRateOut, ("product_category",))
_versioned("/shade-rates", models.ShadeRate, schemas.ShadeRateIn, schemas.ShadeRateOut, ("code",))
_versioned("/currency-rates", models.CurrencyRate, schemas.CurrencyRateIn, schemas.CurrencyRateOut, ("code", "season"))


@router.get("/customers", response_model=list[schemas.CustomerOut])
def list_customers(db: Session = Depends(get_db), user: models.User = Depends(current_user)):
    """The customers this user works on; admins see all."""
    if user.role == "admin":
        return db.scalars(select(models.Customer).order_by(models.Customer.name)).all()
    return user.customers


@router.post("/customers", response_model=schemas.CustomerOut, status_code=201, dependencies=ADMIN)
def create_customer(body: schemas.CustomerIn, db: Session = Depends(get_db)):
    row = models.Customer(**body.model_dump())
    db.add(row)
    try:
        db.commit()
    except IntegrityError:
        raise HTTPException(409, f"customer code {body.code} already exists")
    return row


@router.get("/customers/{customer_id}/terms", response_model=list[schemas.TermsOut])
def list_terms(customer_id: int, db: Session = Depends(get_db), user: models.User = Depends(current_user)):
    """All versions of a customer's commercial terms, newest first."""
    require_customer(user, customer_id)
    return db.scalars(select(models.CommercialTerms).filter_by(customer_id=customer_id)
                      .order_by(models.CommercialTerms.version.desc())).all()


@router.post("/customers/{customer_id}/terms", response_model=schemas.TermsOut, status_code=201, dependencies=ADMIN)
def add_terms(customer_id: int, body: schemas.TermsIn, db: Session = Depends(get_db)):
    if db.get(models.Customer, customer_id) is None:
        raise HTTPException(404, "customer not found")
    current = db.scalar(select(func.max(models.CommercialTerms.version)).filter_by(customer_id=customer_id)) or 0
    row = models.CommercialTerms(**body.model_dump(exclude_none=True), customer_id=customer_id, version=current + 1)
    db.add(row)
    db.commit()
    return row


@router.get("/process-templates", response_model=list[schemas.ProcessTemplateOut])
def list_templates(db: Session = Depends(get_db)):
    return db.scalars(select(models.ProcessTemplate).order_by(models.ProcessTemplate.name)).all()


@router.post("/process-templates", response_model=schemas.ProcessTemplateOut, status_code=201, dependencies=ADMIN)
def create_template(body: schemas.ProcessTemplateIn, db: Session = Depends(get_db)):
    row = models.ProcessTemplate(
        **body.model_dump(exclude={"steps"}),
        steps=[models.ProcessTemplateStep(**s.model_dump()) for s in body.steps],
    )
    db.add(row)
    try:
        db.commit()
    except IntegrityError:
        raise HTTPException(409, f"template {body.name} already exists")
    return row


@router.get("/matching-settings", response_model=schemas.MatchingSettings)
def get_matching_settings(db: Session = Depends(get_db)):
    """How similar products are found: the criteria compared, GSM tolerance and minimum match."""
    return services.matching_settings(db)


@router.put("/matching-settings", response_model=schemas.MatchingSettings, dependencies=ADMIN)
def set_matching_settings(body: schemas.MatchingSettings, db: Session = Depends(get_db)):
    from ..product_data import Garment
    unknown = [c for c in body.criteria if c not in Garment.model_fields]
    if unknown or not (body.criteria or body.pack_type):
        raise HTTPException(422, f"unknown criteria: {', '.join(unknown)}" if unknown else "choose at least one criterion")
    row = db.get(models.AppSetting, "matching") or models.AppSetting(key="matching")
    row.value = body.model_dump()
    db.add(row)
    db.commit()
    return body


@router.post("/fabric-rate", response_model=schemas.FabricRateOut)
def calculate_fabric_rate(body: schemas.FabricRateRequest, db: Session = Depends(get_db)):
    try:
        return services.fabric_rate(db, body)
    except services.CostingError as e:
        raise HTTPException(422, str(e))
