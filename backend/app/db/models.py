from __future__ import annotations

from sqlalchemy import CheckConstraint, ForeignKey, String
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column, relationship

DEFAULT_REORDER = 10
DEFAULT_VARIANT = "Standard"


class Base(DeclarativeBase):
    pass


class Category(Base):
    __tablename__ = "Categories"
    category_id: Mapped[int] = mapped_column(primary_key=True)
    category_name: Mapped[str] = mapped_column(String(collation="NOCASE"), unique=True)
    products: Mapped[list[Product]] = relationship(back_populates="category")
    __table_args__ = (CheckConstraint("length(trim(category_name)) > 0"),)


class Product(Base):
    __tablename__ = "Products"
    product_id: Mapped[int] = mapped_column(primary_key=True)
    category_id: Mapped[int] = mapped_column(ForeignKey("Categories.category_id"))
    product_name: Mapped[str]
    description: Mapped[str | None]
    category: Mapped[Category] = relationship(back_populates="products")
    variants: Mapped[list[ProductVariant]] = relationship(back_populates="product")
    __table_args__ = (CheckConstraint("length(trim(product_name)) > 0"),)


class ProductVariant(Base):
    __tablename__ = "ProductVariants"
    variant_id: Mapped[int] = mapped_column(primary_key=True)
    product_id: Mapped[int] = mapped_column(ForeignKey("Products.product_id"))
    sku: Mapped[str] = mapped_column(String(collation="NOCASE"), unique=True)
    variant_name: Mapped[str] = mapped_column(server_default=DEFAULT_VARIANT)
    price: Mapped[int]  # paise
    product: Mapped[Product] = relationship(back_populates="variants")
    inventory: Mapped[Inventory] = relationship(back_populates="variant")
    __table_args__ = (
        CheckConstraint("typeof(price) = 'integer' AND price >= 0"),
        CheckConstraint("length(trim(sku)) > 0 AND sku = trim(sku)"),
        CheckConstraint("length(trim(variant_name)) > 0"),
    )


class Inventory(Base):
    __tablename__ = "Inventory"
    inventory_id: Mapped[int] = mapped_column(primary_key=True)
    variant_id: Mapped[int] = mapped_column(ForeignKey("ProductVariants.variant_id"), unique=True)
    quantity: Mapped[int]
    reorder_level: Mapped[int] = mapped_column(server_default=str(DEFAULT_REORDER))
    variant: Mapped[ProductVariant] = relationship(back_populates="inventory")
    __table_args__ = (
        CheckConstraint("typeof(quantity) = 'integer' AND quantity >= 0"),
        CheckConstraint("typeof(reorder_level) = 'integer' AND reorder_level >= 0"),
    )
