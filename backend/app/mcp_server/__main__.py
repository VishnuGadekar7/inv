import logging
import sys
from functools import wraps
from typing import Annotated, Any, Literal

from mcp.server.fastmcp import FastMCP
from mcp.types import ToolAnnotations
from pydantic import Field
from sqlalchemy.exc import SQLAlchemyError

from ..schemas.inventory import Amount, Name, Status, VariantInput
from ..services import inventory

server = FastMCP("Inventory", log_level="WARNING")
READ = ToolAnnotations(readOnlyHint=True, destructiveHint=False, openWorldHint=False)
SET = ToolAnnotations(readOnlyHint=False, destructiveHint=True, idempotentHint=True,
                      openWorldHint=False)
CREATE = ToolAnnotations(readOnlyHint=False, destructiveHint=False, idempotentHint=False,
                         openWorldHint=False)


def tool(annotations):
    def register(fn):
        @wraps(fn)
        def safe_call(*args, **kwargs):
            try:
                return fn(*args, **kwargs)
            except SQLAlchemyError:
                raise RuntimeError("Inventory database unavailable. Check initialization and retry.") from None

        return server.tool(annotations=annotations)(safe_call)
    return register


@tool(READ)
def search_products(name: Name | None = None, sku: Name | None = None,
                    category: Name | None = None, status: Status | None = None,
                    min_price_paise: Amount | None = None,
                    max_price_paise: Amount | None = None) -> dict[str, Any]:
    """Find variants by partial product name, exact SKU, category name, status or price.
    Price bounds are inclusive integer paise. Multiply rupees by 100 for each bound.
    Include sold-out matches unless availability was requested.
    Available includes every positive quantity. Omit filters to list all variants.
    """
    return {"variants": inventory.search(
        name=name, sku=sku, category=category, status=status,
        min_price_paise=min_price_paise, max_price_paise=max_price_paise,
    )}


@tool(READ)
def get_stock_alerts(status: Literal["low_stock", "out_of_stock", "both"] = "both") -> dict[str, Any]:
    """List variants at zero stock or with positive stock at or below reorder level."""
    rows = inventory.alerts() if status == "both" else inventory.search(status=status)
    return {"variants": rows}


@tool(READ)
def get_product_by_sku(sku: Name) -> dict[str, Any]:
    """Look up one exact SKU for product details, price in paise, quantity and status."""
    return inventory.get_details(sku)


@tool(SET)
def update_stock(sku: Name, quantity: Amount) -> dict[str, Any]:
    """Replace stock for one SKU with an absolute non-negative count. Returns previous and updated quantities."""
    return inventory.update_stock(sku, quantity)


@tool(CREATE)
def create_product(product_name: Name, category: Name,
                   variants: Annotated[list[VariantInput], Field(min_length=1)],
                   description: str | None = None) -> dict[str, Any]:
    """Create a product in an existing category by name and all variants atomically.
    Each needs a new sku, integer price_paise (100 paise per rupee) and initial quantity.
    Optional variant_name defaults to Standard and reorder_level to 10.
    """
    return {"variants": inventory.create_by_category(product_name, category, variants, description)}


@tool(READ)
def get_inventory_summary() -> dict[str, Any]:
    """Get product and variant counts, units, stock counts including alerts, and total value in paise."""
    return inventory.summary()


if __name__ == "__main__":
    logging.basicConfig(stream=sys.stderr, level=logging.WARNING, force=True)
    server.run(transport="stdio")
