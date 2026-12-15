from pydantic import validate_call
from sqlalchemy.exc import IntegrityError

from ..db.session import Session
from ..repositories.inventory import InventoryRepository
from ..schemas.inventory import Amount, Name, ProductInput, Status, VariantInput


@validate_call
def search(*, name: Name | None = None, sku: Name | None = None,
           category: Name | None = None, status: Status | None = None,
           min_price_paise: Amount | None = None, max_price_paise: Amount | None = None):
    if min_price_paise is not None and max_price_paise is not None and min_price_paise > max_price_paise:
        raise ValueError("Minimum price exceeds maximum price")
    with Session.begin() as session:
        return InventoryRepository(session).search(
            name=name, sku=sku, category=category, status=status,
            min_price_paise=min_price_paise, max_price_paise=max_price_paise
        )


@validate_call
def get_details(sku: Name):
    with Session.begin() as session:
        return InventoryRepository(session).get_details(sku)


@validate_call
def update_stock(sku: Name, quantity: Amount):
    with Session.begin() as session:
        return InventoryRepository(session).update_stock(sku, quantity)


@validate_call
def create_product(data: ProductInput):
    return _create(data=data)


@validate_call
def create_by_category(product_name: Name, category: Name, variants: list[VariantInput],
                       description: str | None = None):
    return _create(category=category, product_name=product_name, variants=variants,
                   description=description)


def _create(data=None, category=None, **fields):
    try:
        with Session.begin() as session:
            repo = InventoryRepository(session)
            if data is None:
                data = ProductInput(category_id=repo.category_id(category), **fields)
            return repo.create_product(data)
    except IntegrityError as exc:
        if "UNIQUE constraint failed: ProductVariants.sku" in str(exc.orig):
            raise ValueError("Duplicate SKU") from exc
        raise


def categories():
    with Session.begin() as session:
        return InventoryRepository(session).categories()


def alerts():
    with Session.begin() as session:
        return InventoryRepository(session).alerts()


def summary():
    with Session.begin() as session:
        return InventoryRepository(session).summary()
