from sqlalchemy import select
from sqlalchemy.dialects.sqlite import insert

from .models import Category, ProductVariant
from .session import DATABASE_PATH, Session, initialize
from ..repositories.inventory import InventoryRepository
from ..schemas.inventory import ProductInput, VariantInput

# SKU, price in paise, initial quantity
CATALOG = {
    "Electronics": {
        "Laptop": ("LAP-001", 5499900, 18),
        "Wireless Mouse": ("MOU-001", 79900, 5),
        "Keyboard": ("KEY-001", 129900, 0),
        "Monitor": ("MON-001", 1199900, 10),
        "USB Hub": ("HUB-001", 94950, 23),
    },
    "Stationery": {
        "Notebook": ("NOT-001", 9950, 65),
        "Ballpoint Pen": ("PEN-001", 1250, 0),
        "Stapler": ("STA-001", 17500, 7),
        "Marker": ("MAR-001", 4500, 42),
        "Desk Calendar": ("CAL-001", 19900, 1),
    },
    "Furniture": {
        "Office Chair": ("CHA-001", 459900, 12),
        "Standing Desk": ("DES-001", 1599900, 3),
        "Bookshelf": ("SHE-001", 320000, 0),
        "Filing Cabinet": ("CAB-001", 699900, 11),
        "Footrest": ("FOO-001", 89900, 15),
    },
}


def seed():
    initialize()
    with Session.begin() as session:
        repo = InventoryRepository(session)
        for category, products in CATALOG.items():
            session.execute(insert(Category).values(category_name=category)
                            .on_conflict_do_nothing(index_elements=["category_name"]))
            category_id = session.scalar(
                select(Category.category_id).where(Category.category_name == category)
            )
            for name, (sku, price, quantity) in products.items():
                if session.scalar(select(ProductVariant.variant_id).where(ProductVariant.sku == sku)):
                    continue
                repo.create_product(ProductInput(
                    category_id=category_id, product_name=name,
                    variants=[VariantInput(sku=sku, price_paise=price, quantity=quantity)],
                ))
        return repo.summary()


if __name__ == "__main__":
    print(DATABASE_PATH, seed())
