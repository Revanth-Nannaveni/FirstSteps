from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy import select
from sqlalchemy.orm import Session

from .. import models, schemas
from ..auth import current_user, require_customer
from ..db import get_db

router = APIRouter(prefix="/api", tags=["comparison"])


@router.get("/compare", response_model=schemas.CompareOut)
def compare(ids: list[int] = Query(...), db: Session = Depends(get_db), user: models.User = Depends(current_user)):
    """Latest costing of each style side by side, for comparing products within or across customers."""
    if not 2 <= len(ids) <= 8:
        raise HTTPException(422, "compare 2 to 8 styles")
    lines: dict[str, tuple[str, str, bool]] = {}
    columns = []
    for style_id in ids:
        style = db.get(models.Style, style_id)
        if style is None:
            raise HTTPException(404, f"style {style_id} not found")
        require_customer(user, style.customer_id)
        costing = db.scalar(select(models.Costing).filter_by(style_id=style_id).order_by(models.Costing.revision.desc()))
        amounts, total_sam, fabric_kg = {}, 0.0, 0.0
        if costing is not None:
            for line in costing.result["lines"]:
                lines.setdefault(line["key"], (line["key"], line["label"], line["is_total"]))
                amounts[line["key"]] = line["amount"]
            total_sam = costing.result.get("total_sam", 0)
            fabric_kg = sum(f["consumption_kg"] for f in costing.inputs.get("fabrics", []))
        columns.append(schemas.CompareColumn(
            style=schemas.StyleOut.model_validate(style), revision=costing.revision if costing else None,
            status=costing.status if costing else None, currency=style.customer.currency, total_sam=total_sam,
            fabric_kg=fabric_kg, amounts=amounts, landed_fc=costing.landed_fc if costing else None))
    return schemas.CompareOut(lines=list(lines.values()), columns=columns)
