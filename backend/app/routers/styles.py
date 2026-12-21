import os
import re
import zipfile
from datetime import datetime
from functools import lru_cache
from pathlib import Path
from urllib.parse import quote

import pypdfium2 as pdfium
from fastapi import APIRouter, Depends, Form, HTTPException, Response, UploadFile
from fastapi.responses import FileResponse
from pydantic import BaseModel
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from .. import documents, export, extraction, models, schemas, services
from ..auth import current_user, require_customer
from ..db import BACKEND_DIR, get_db
from ..product_data import ProductData

router = APIRouter(prefix="/api/styles", tags=["styles and costing"])

UPLOAD_DIR = Path(os.environ.get("UPLOAD_DIR", BACKEND_DIR / "data" / "uploads"))
DOCUMENT_KINDS = {"design", "techpack", "measurements", "artwork"}

# Costing approval (maker-checker): target status -> (required current status, roles allowed).
TRANSITIONS = {
    "submitted": ("draft", {"maker", "checker", "admin"}),
    "approved": ("submitted", {"checker", "admin"}),
    "rejected": ("submitted", {"checker", "admin"}),
    "released": ("approved", {"checker", "admin"}),
}


def _style(db: Session, style_id: int, user: models.User) -> models.Style:
    style = db.get(models.Style, style_id)
    if style is None:
        raise HTTPException(404, "style not found")
    require_customer(user, style.customer_id)
    return style


def _check_block(db: Session, block_id: int | None) -> None:
    if block_id is not None and db.get(models.Block, block_id) is None:
        raise HTTPException(422, "block not found")


@router.get("", response_model=list[schemas.StyleOut])
def list_styles(status: str = "", customer_id: int | None = None, db: Session = Depends(get_db),
                user: models.User = Depends(current_user)):
    """Inquiries the user can see, newest first, optionally by inquiry status and customer."""
    query = select(models.Style).order_by(models.Style.id.desc())
    if user.role != "admin":
        query = query.where(models.Style.customer_id.in_(user.customer_ids))
    if status:
        query = query.where(models.Style.inquiry_status == status)
    if customer_id:
        query = query.where(models.Style.customer_id == customer_id)
    return db.scalars(query).all()


@router.post("", response_model=schemas.StyleOut, status_code=201)
def create_style(body: schemas.StyleIn, db: Session = Depends(get_db), user: models.User = Depends(current_user)):
    if db.get(models.Customer, body.customer_id) is None:
        raise HTTPException(422, "customer not found")
    require_customer(user, body.customer_id)
    _check_block(db, body.block_id)
    style = models.Style(**body.model_dump(exclude_none=True), fsb_ref=services.next_fsb_ref(db, body.season),
                         created_by_id=user.id)
    db.add(style)
    db.commit()
    return style


@router.get("/{style_id}", response_model=schemas.StyleOut)
def get_style(style_id: int, db: Session = Depends(get_db), user: models.User = Depends(current_user)):
    return _style(db, style_id, user)


@router.patch("/{style_id}", response_model=schemas.StyleOut)
def update_style(style_id: int, body: schemas.StyleUpdate, db: Session = Depends(get_db),
                 user: models.User = Depends(current_user)):
    """Change the inquiry's status, reference, block or what it is for. Only the fields sent change."""
    style = _style(db, style_id, user)
    changes = body.model_dump(exclude_unset=True)
    if "block_id" in changes:
        _check_block(db, changes["block_id"])
    if "product_draft" in changes and changes["product_draft"] is not None:
        draft = ProductDraft.model_validate(changes["product_draft"])
        changes["product_draft"] = {**draft.model_dump(), "saved_at": datetime.now().isoformat(timespec="seconds")}
    if changes.get("product_data") is not None:
        changes["product_draft"] = None  # saved: the draft has served its purpose
    for key, value in changes.items():
        setattr(style, key, value)
    db.commit()
    return style


class ProductDraft(BaseModel):
    """Unsaved analysis: the product data as last edited, and what the AI reading said about it."""
    product_data: ProductData
    read: dict | None = None


@router.get("/{style_id}/similar", response_model=list[schemas.SimilarProduct])
def similar_products(style_id: int, db: Session = Depends(get_db), user: models.User = Depends(current_user)):
    """The closest existing costed products by product data, with their latest cost."""
    style = _style(db, style_id, user)
    if not style.product_data:
        raise HTTPException(422, "enter the product data first")
    return services.similar_products(db, style, user)


@router.post("/{style_id}/extract", response_model=extraction.TechPackExtract)
def extract_product_data(style_id: int, body: schemas.ExtractRequest, db: Session = Depends(get_db),
                         user: models.User = Depends(current_user)):
    """Read the product data from the style's tech pack with AI. Returns a proposal; nothing is saved."""
    _style(db, style_id, user)
    docs = db.scalars(select(models.StyleDocument).filter_by(style_id=style_id)).all()
    if body.document_ids:
        docs = [d for d in docs if d.id in body.document_ids]
    else:
        docs = [d for d in docs if d.kind in ("techpack", "design", "artwork")]
    try:
        result = extraction.extract([Path(d.stored_path) for d in docs])
    except extraction.ExtractionError as e:
        raise HTTPException(422, str(e))
    # Keep the reading as a draft, so it is not lost if the page is left before saving.
    style = _style(db, style_id, user)
    style.product_draft = {"product_data": result.product_data.model_dump(),
                           "read": result.model_dump(exclude={"product_data"}),
                           "saved_at": datetime.now().isoformat(timespec="seconds")}
    db.commit()
    return result


@router.post("/{style_id}/clone", response_model=schemas.StyleOut, status_code=201)
def clone_style(style_id: int, body: schemas.StyleClone, db: Session = Depends(get_db),
                user: models.User = Depends(current_user)):
    """A variant of the style (other colour, shade or trims): a new FSB reference whose first draft
    revision copies the source's latest costing."""
    source = _style(db, style_id, user)
    keep = ("customer_id", "department", "line", "season", "phase", "pack_description", "costing_enquiry",
            "submission_3d", "sample_development", "reference_no", "block_id")
    data = {k: getattr(source, k) for k in keep}
    data.update(body.model_dump(exclude_none=True))
    clone = models.Style(**data, fsb_ref=services.next_fsb_ref(db, source.season), cloned_from_id=source.id,
                         created_by_id=user.id)
    db.add(clone)
    db.flush()
    latest = db.scalar(select(models.Costing).filter_by(style_id=source.id).order_by(models.Costing.revision.desc()))
    if latest is not None:
        db.add(models.Costing(style_id=clone.id, revision=1, note=f"Cloned from {source.fsb_ref} rev {latest.revision}",
                              inputs=latest.inputs, result=latest.result, fob=latest.fob, landed_fc=latest.landed_fc,
                              created_by_id=user.id))
    db.commit()
    return clone


# --- Documents --------------------------------------------------------------

@router.get("/{style_id}/documents", response_model=list[schemas.DocumentOut])
def list_documents(style_id: int, db: Session = Depends(get_db), user: models.User = Depends(current_user)):
    _style(db, style_id, user)
    return db.scalars(select(models.StyleDocument).filter_by(style_id=style_id)).all()


@router.post("/{style_id}/documents", response_model=schemas.DocumentOut, status_code=201)
async def upload_document(style_id: int, file: UploadFile, kind: str = Form("design"),
                          db: Session = Depends(get_db), user: models.User = Depends(current_user)):
    _style(db, style_id, user)
    if kind not in DOCUMENT_KINDS:
        raise HTTPException(422, f"kind must be one of {sorted(DOCUMENT_KINDS)}")
    safe_name = re.sub(r"[^\w.\- ]", "_", Path(file.filename or "upload").name)
    folder = UPLOAD_DIR / str(style_id)
    folder.mkdir(parents=True, exist_ok=True)
    doc = models.StyleDocument(style_id=style_id, kind=kind, filename=safe_name, stored_path="")
    db.add(doc)
    db.flush()
    target = folder / f"{doc.id}_{safe_name}"
    target.write_bytes(await file.read())
    doc.stored_path = str(target)
    db.commit()
    return doc


# How each kind of upload is opened. A browser shows PDFs, images and text itself; an Illustrator file saved with
# PDF compatibility (the default) is a PDF; a TIFF or BMP is converted to an image the browser can show; anything
# else (Excel, Word, PowerPoint, zip) is downloaded to open in its own program.
INLINE_TYPES = {".pdf": "application/pdf", ".ai": "application/pdf", ".png": "image/png", ".jpg": "image/jpeg",
                ".jpeg": "image/jpeg", ".gif": "image/gif", ".webp": "image/webp", ".svg": "image/svg+xml",
                ".txt": "text/plain; charset=utf-8", ".csv": "text/plain; charset=utf-8"}
CONVERTED_TYPES = {".tif", ".tiff", ".bmp"}


@router.get("/{style_id}/documents/{document_id}/file")
def document_file(style_id: int, document_id: int, db: Session = Depends(get_db),
                  user: models.User = Depends(current_user)):
    """The uploaded file, to view in the browser where it can show it, otherwise to download."""
    _style(db, style_id, user)
    doc = db.get(models.StyleDocument, document_id)
    if doc is None or doc.style_id != style_id:
        raise HTTPException(404, "document not found")
    path = Path(doc.stored_path)
    if not path.is_file():
        raise HTTPException(404, "the file is no longer on the server")
    suffix = path.suffix.lower()
    quoted = quote(doc.filename)
    if suffix in CONVERTED_TYPES:
        try:
            data = _picture(str(path), path.stat().st_mtime, "", 0, "", 3000)
        except (OSError, ValueError) as e:
            raise HTTPException(422, "this image could not be converted for viewing") from e
        return Response(data, media_type="image/jpeg",
                        headers={"Content-Disposition": f"inline; filename*=UTF-8''{quote(path.stem)}.jpg"})
    if suffix in INLINE_TYPES:
        return FileResponse(path, media_type=INLINE_TYPES[suffix],
                            headers={"Content-Disposition": f"inline; filename*=UTF-8''{quoted}"})
    return FileResponse(path, media_type="application/octet-stream",
                        headers={"Content-Disposition": f"attachment; filename*=UTF-8''{quoted}"})


@lru_cache(maxsize=64)
def _picture(path: str, modified: float, member: str, page: int, box: str,
             edge: int = documents.PICTURE_EDGE) -> bytes:
    """Cut-outs are cached: a page of a large TIFF or PDF takes seconds to render (modified time keys a re-upload)."""
    return documents.picture(Path(path), member, page, box, edge)


@router.get("/{style_id}/garment-picture")
def garment_picture(style_id: int, source: str, page: int = 0, member: str = "", box: str = "",
                    db: Session = Depends(get_db), user: models.User = Depends(current_user)):
    """A garment's picture: the area `box` of one page of one of this style's uploaded files (or of a file in it,
    when it is a zip), as the tech pack reading recorded it."""
    _style(db, style_id, user)
    docs = db.scalars(select(models.StyleDocument).filter_by(style_id=style_id)).all()
    doc = next((d for d in docs if Path(d.stored_path).name == source), None)
    if doc is None or not Path(doc.stored_path).is_file():
        raise HTTPException(404, "the file this picture came from is no longer uploaded")
    try:
        path = Path(doc.stored_path)
        data = _picture(str(path), path.stat().st_mtime, member, page, box)
    except (OSError, KeyError, IndexError, ValueError, EOFError, zipfile.BadZipFile, pdfium.PdfiumError):
        raise HTTPException(422, "the picture could not be cut from that page")
    return Response(data, media_type="image/jpeg", headers={"Cache-Control": "private, max-age=86400"})


# --- Costing ----------------------------------------------------------------

@router.post("/{style_id}/costings/preview", response_model=schemas.CostingResult)
def preview_costing(style_id: int, body: schemas.CostingInput, db: Session = Depends(get_db),
                    user: models.User = Depends(current_user)):
    """Calculate without saving, for live recalculation while editing."""
    try:
        return services.run_costing(db, _style(db, style_id, user), body)
    except services.CostingError as e:
        raise HTTPException(422, str(e))


@router.post("/{style_id}/costings/new-product", response_model=schemas.RepriceOut)
def new_product_costing(style_id: int, db: Session = Depends(get_db), user: models.User = Depends(current_user)):
    """A first costing sheet for a new product (no similar existing one), priced from the masters. Not saved."""
    style = _style(db, style_id, user)
    if not style.product_data:
        raise HTTPException(422, "save the product data first")
    return services.new_product_costing(db, style)


@router.post("/{style_id}/costings/reprice", response_model=schemas.RepriceOut)
def reprice_costing(style_id: int, body: schemas.CostingInput, db: Session = Depends(get_db),
                    user: models.User = Depends(current_user)):
    """Fetch current prices from the masters for a costing copied from an existing product."""
    return services.reprice(db, _style(db, style_id, user), body)


@router.get("/{style_id}/costings", response_model=list[schemas.CostingOut])
def price_log(style_id: int, db: Session = Depends(get_db), user: models.User = Depends(current_user)):
    """Every saved revision, newest first: the style's price log."""
    _style(db, style_id, user)
    return db.scalars(select(models.Costing).filter_by(style_id=style_id)
                      .order_by(models.Costing.revision.desc())).all()


@router.post("/{style_id}/costings", response_model=schemas.CostingOut, status_code=201)
def save_costing(style_id: int, body: schemas.CostingSave, db: Session = Depends(get_db),
                 user: models.User = Depends(current_user)):
    style = _style(db, style_id, user)
    try:
        result = services.run_costing(db, style, body.inputs)
    except services.CostingError as e:
        raise HTTPException(422, str(e))
    round_off = next((line.amount for line in result.lines if line.key == "round_off"), 0)
    if abs(round_off) > 0.005 and not body.change_reason.strip():
        raise HTTPException(422, "give a reason for changing the proposed cost")
    inputs = body.inputs.model_dump(mode="json")
    # Pin the terms version actually used, so later term changes don't rewrite history.
    inputs["terms_id"] = result.terms_id
    revision = (db.scalar(select(func.max(models.Costing.revision)).filter_by(style_id=style_id)) or 0) + 1
    costing = models.Costing(style_id=style_id, revision=revision, note=body.note, inputs=inputs,
                             result=result.model_dump(mode="json"), fob=result.fob, landed_fc=result.landed_fc,
                             created_by_id=user.id, change_reason=body.change_reason.strip())
    db.add(costing)
    db.commit()
    return costing


@router.get("/{style_id}/costings/{revision}/export.xlsx")
def export_costing(style_id: int, revision: int, currency: str = "", db: Session = Depends(get_db),
                   user: models.User = Depends(current_user)):
    """The revision's cost sheet as Excel, optionally with a column in another currency."""
    style = _style(db, style_id, user)
    costing = db.scalar(select(models.Costing).filter_by(style_id=style_id, revision=revision))
    if costing is None:
        raise HTTPException(404, "costing revision not found")
    rate = 0.0
    if currency and currency.upper() != "INR":
        row = services.currency_rate(db, currency.upper(), style.season)
        if row is None:
            raise HTTPException(422, f"no {currency.upper()} rate in the currency master")
        rate = row.inr_per_unit
    body = export.cost_sheet_xlsx(style, costing, currency.upper() if rate else "", rate)
    return Response(body, media_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
                    headers={"Content-Disposition": f'attachment; filename="{style.fsb_ref}-rev{revision}.xlsx"'})


@router.patch("/{style_id}/costings/{revision}", response_model=schemas.CostingOut)
def set_costing_status(style_id: int, revision: int, body: schemas.StatusUpdate, db: Session = Depends(get_db),
                       user: models.User = Depends(current_user)):
    """Move a revision through submit -> approve or reject -> release."""
    _style(db, style_id, user)
    costing = db.scalar(select(models.Costing).filter_by(style_id=style_id, revision=revision))
    if costing is None:
        raise HTTPException(404, "costing revision not found")
    from_status, roles = TRANSITIONS[body.status]
    if costing.status != from_status:
        raise HTTPException(409, f"a {costing.status} costing can't be marked {body.status}")
    if user.role not in roles:
        raise HTTPException(403, f"a {user.role} can't mark a costing {body.status}")
    if body.status in ("approved", "rejected"):
        if costing.created_by_id == user.id:
            raise HTTPException(403, "a costing must be checked by someone other than the person who made it")
        if body.status == "rejected" and not body.note.strip():
            raise HTTPException(422, "give a reason for rejecting")
        costing.reviewed_by_id, costing.reviewed_at, costing.review_note = user.id, datetime.now(), body.note
    costing.status = body.status
    db.commit()
    return costing
