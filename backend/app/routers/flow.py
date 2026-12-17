# from fastapi import APIRouter, Depends

# from .. import product_data
# from ..auth import current_user

# router = APIRouter(prefix="/api", tags=["costing flow"], dependencies=[Depends(current_user)])


# @router.get("/product-data/options")
# def product_data_options():
#     """Choices for each product data field, from First Steps' tech pack analysis checklist."""
#     return product_data.OPTIONS

from fastapi import APIRouter, Depends

from .. import product_data
from ..auth import current_user

router = APIRouter(prefix="/api", tags=["costing flow"], dependencies=[Depends(current_user)])


@router.get("/product-data/options")
def product_data_options():
    """Choices for each product data field, from First Steps' tech pack analysis checklist, plus which fields
    must use a listed value (`strict_fields`; the others also take the tech pack's own wording) and the kinds of
    component line (`component_kind`)."""
    return {**product_data.OPTIONS, "strict_fields": list(product_data.STRICT_FIELDS),
            "component_kind": product_data.COMPONENT_KINDS}