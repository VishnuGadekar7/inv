from sqlalchemy import case, func, select, update
from sqlalchemy.orm import Session

from ..db.models import Category, Inventory, Product, ProductVariant
from ..schemas.inventory import ProductInput, Status

quantity = Inventory.quantity
stock_status = case(
    (quantity == 0, "out_of_stock"),
    (quantity <= Inventory.reorder_level, "low_stock"),
    else_="in_stock",
)
details = (
    select(
        Category.category_id, Category.category_name,
        Product.product_id, Product.product_name, Product.description,
        ProductVariant.variant_id, ProductVariant.sku, ProductVariant.variant_name,
        ProductVariant.price.label("price_paise"), quantity, Inventory.reorder_level,
        stock_status.label("status"),
    )
    .select_from(Product)
    .join(Product.category)
    .join(Product.variants)
    .join(ProductVariant.inventory)
    .order_by(ProductVariant.variant_id)
)


class InventoryRepository:
    def __init__(self, session: Session):
        self.session = session

    def search(self, *, name=None, sku=None, category=None, status: Status | None = None,
               product_id=None, min_price_paise=None, max_price_paise=None):
        query = details
        if min_price_paise is not None:
            query = query.where(ProductVariant.price >= min_price_paise)
        if max_price_paise is not None:
            query = query.where(ProductVariant.price <= max_price_paise)
        if name is not None:
            query = query.where(Product.product_name.icontains(name, autoescape=True))
        if sku is not None:
            query = query.where(ProductVariant.sku == sku)
        if category is not None:
            query = query.where(Category.category_name == category)
        if status is not None:
            query = query.where(quantity > 0 if status == "available" else stock_status == status)
        if product_id is not None:
            query = query.where(Product.product_id == product_id)
        return [dict(row) for row in self.session.execute(query).mappings()]

    def get_details(self, sku):
        rows = self.search(sku=sku)
        if not rows:
            raise LookupError("Unknown SKU")
        return rows[0]

    def update_stock(self, sku, new_quantity):
        previous = self.get_details(sku)["quantity"]
        variant = select(ProductVariant.variant_id).where(ProductVariant.sku == sku)
        self.session.execute(
            update(Inventory)
            .where(Inventory.variant_id == variant.scalar_subquery())
            .values(quantity=new_quantity)
        )
        return {**self.get_details(sku), "previous_quantity": previous,
                "updated_quantity": new_quantity}

    def categories(self):
        query = select(Category.category_id, Category.category_name).order_by(Category.category_name)
        return [dict(row) for row in self.session.execute(query).mappings()]

    def category_id(self, name):
        found = self.session.scalar(select(Category.category_id).where(Category.category_name == name))
        if found is None:
            raise ValueError("Unknown category")
        return found

    def alerts(self):
        query = details.where(stock_status.in_(("low_stock", "out_of_stock")))
        return [dict(row) for row in self.session.execute(query).mappings()]

    def create_product(self, data: ProductInput):
        if self.session.get(Category, data.category_id) is None:
            raise ValueError("Unknown category")
        product = Product(
            category_id=data.category_id, product_name=data.product_name,
            description=data.description,
            variants=[
                ProductVariant(
                    sku=v.sku, price=v.price_paise, variant_name=v.variant_name,
                    inventory=Inventory(quantity=v.quantity, reorder_level=v.reorder_level),
                )
                for v in data.variants
            ],
        )
        self.session.add(product)
        self.session.flush()
        return self.search(product_id=product.product_id)

    def summary(self):
        query = (
            select(
                func.count(func.distinct(ProductVariant.product_id)).label("products"),
                func.count().label("variants"),
                func.count().filter(quantity > 0).label("available"),
                *[func.count().filter(stock_status == state).label(state)
                  for state in ("out_of_stock", "low_stock", "in_stock")],
            )
            .select_from(ProductVariant)
            .join(ProductVariant.inventory)
        )
        result = dict(self.session.execute(query).mappings().one())
        # Python integers keep large products exact beyond SQLite's signed 64-bit range.
        prices = select(ProductVariant.price, quantity).join(ProductVariant.inventory)
        result.update(units=0, inventory_value_paise=0)
        for price, count in self.session.execute(prices):
            result["units"] += count
            result["inventory_value_paise"] += price * count
        return result
