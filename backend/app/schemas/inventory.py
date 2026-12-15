from typing import Annotated, Literal

from pydantic import BaseModel, ConfigDict, Field, StringConstraints

from ..db.models import DEFAULT_REORDER, DEFAULT_VARIANT

Amount = Annotated[int, Field(strict=True, ge=0, le=2**63 - 1)]
Name = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=256)]
Status = Literal["out_of_stock", "low_stock", "in_stock", "available"]


class VariantInput(BaseModel):
    model_config = ConfigDict(extra="forbid")
    sku: Name
    price_paise: Amount
    quantity: Amount
    variant_name: Name = DEFAULT_VARIANT
    reorder_level: Amount = DEFAULT_REORDER


class ProductInput(BaseModel):
    model_config = ConfigDict(extra="forbid")
    category_id: Annotated[int, Field(strict=True, gt=0, le=2**63 - 1)]
    product_name: Name
    description: str | None = None
    variants: list[VariantInput] = Field(min_length=1)
