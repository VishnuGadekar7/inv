from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, computed_field

from ..orchestrator import ChatResult
from ..orchestrator.provider import Message


class ChatRequest(BaseModel):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)
    message: str = Field(min_length=1, max_length=8000)
    history: list[Message] = Field(default_factory=list, max_length=50)


class ChatResponse(ChatResult):
    @computed_field
    @property
    def tool_names(self) -> list[str]:
        return [t.name for t in self.tool_results if t.status != "rejected"]


class Category(BaseModel):
    category_id: int
    category_name: str


class Variant(Category):
    product_id: int
    product_name: str
    description: str | None
    variant_id: int
    sku: str
    variant_name: str
    price_paise: int
    quantity: int
    reorder_level: int
    status: Literal["low_stock", "out_of_stock", "in_stock"]


class Summary(BaseModel):
    products: int
    variants: int
    units: int
    available: int
    low_stock: int
    out_of_stock: int
    in_stock: int
    inventory_value_paise: int


class Error(BaseModel):
    error: str
    message: str
