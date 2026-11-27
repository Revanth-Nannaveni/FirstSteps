import os
import re
from pathlib import Path

from fastapi import APIRouter, Depends, HTTPException, UploadFile
from fastapi.responses import FileResponse
from sqlalchemy import or_, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from .. import models, schemas, services
from ..auth import current_user, require_admin
from ..db import BACKEND_DIR, get_db

router = APIRouter(prefix="/api/blocks", tags=["block master"], dependencies=[Depends(current_user)])

IMAGE_DIR = Path(os.environ.get("UPLOAD_DIR", BACKEND_DIR / "data" / "uploads")) / "blocks"
IMAGE_TYPES = {".png", ".jpg", ".jpeg", ".webp"}


@router.get("", response_model=list[schemas.BlockOut])
def list_blocks(q: str = "", db: Session = Depends(get_db)):
    """All blocks, or those whose number, description or category contains `q` (manual block search)."""
    query = select(models.Block).order_by(models.Block.block_no)
    if q.strip():
        like = f"%{q.strip()}%"
        query = query.where(or_(models.Block.block_no.ilike(like), models.Block.description.ilike(like),
                                models.Block.product_category.ilike(like)))
    return db.scalars(query).all()


@router.post("/suggest", response_model=list[schemas.BlockMatch])
def suggest_blocks(body: schemas.BlockSuggestRequest, db: Session = Depends(get_db)):
    """Blocks ranked by attribute match, with a confidence score."""
    return services.suggest_blocks(db, body)


@router.get("/{block_id}", response_model=schemas.BlockOut)
def get_block(block_id: int, db: Session = Depends(get_db)):
    block = db.get(models.Block, block_id)
    if block is None:
        raise HTTPException(404, "block not found")
    return block


def _apply(block: models.Block, body: schemas.BlockIn) -> None:
    for key, value in body.model_dump(exclude={"components", "operations"}).items():
        setattr(block, key, value)
    block.components = [models.BlockComponent(**c.model_dump()) for c in body.components]
    block.operations = [models.BlockOperation(**o.model_dump()) for o in body.operations]


@router.post("", response_model=schemas.BlockOut, status_code=201, dependencies=[Depends(require_admin)])
def create_block(body: schemas.BlockIn, db: Session = Depends(get_db)):
    block = models.Block()
    _apply(block, body)
    db.add(block)
    try:
        db.commit()
    except IntegrityError:
        raise HTTPException(409, f"block {body.block_no} already exists")
    return block


@router.put("/{block_id}", response_model=schemas.BlockOut, dependencies=[Depends(require_admin)])
def update_block(block_id: int, body: schemas.BlockIn, db: Session = Depends(get_db)):
    block = db.get(models.Block, block_id)
    if block is None:
        raise HTTPException(404, "block not found")
    _apply(block, body)
    try:
        db.commit()
    except IntegrityError:
        raise HTTPException(409, f"block {body.block_no} already exists")
    return block


@router.post("/{block_id}/images", response_model=schemas.BlockOut, status_code=201, dependencies=[Depends(require_admin)])
async def add_image(block_id: int, file: UploadFile, db: Session = Depends(get_db)):
    """Attach a reference picture of the block."""
    block = db.get(models.Block, block_id)
    if block is None:
        raise HTTPException(404, "block not found")
    safe_name = re.sub(r"[^\w.\- ]", "_", Path(file.filename or "image").name)
    if Path(safe_name).suffix.lower() not in IMAGE_TYPES:
        raise HTTPException(422, f"image must be one of {sorted(IMAGE_TYPES)}")
    folder = IMAGE_DIR / str(block_id)
    folder.mkdir(parents=True, exist_ok=True)
    image = models.BlockImage(filename=safe_name, stored_path="")
    block.images.append(image)
    db.flush()
    target = folder / f"{image.id}_{safe_name}"
    target.write_bytes(await file.read())
    image.stored_path = str(target)
    db.commit()
    return block


@router.get("/{block_id}/images/{image_id}")
def get_image(block_id: int, image_id: int, db: Session = Depends(get_db)):
    image = db.get(models.BlockImage, image_id)
    if image is None or image.block_id != block_id:
        raise HTTPException(404, "image not found")
    return FileResponse(image.stored_path)
