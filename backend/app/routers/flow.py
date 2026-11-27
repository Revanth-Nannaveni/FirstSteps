from fastapi import APIRouter, Depends

from .. import product_data
from ..auth import current_user

router = APIRouter(prefix="/api", tags=["costing flow"], dependencies=[Depends(current_user)])


@router.get("/product-data/options")
def product_data_options():
    """Choices for each product data field, from First Steps' tech pack analysis checklist."""
    return product_data.OPTIONS
