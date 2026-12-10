"""Database operations for products."""

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.models import Product
from app.schemas import ProductCreate, ProductUpdate


def list_products(db: Session, *, offset: int, limit: int) -> tuple[list[Product], int]:
    total = db.scalar(select(func.count()).select_from(Product)) or 0
    rows = db.scalars(select(Product).order_by(Product.id).offset(offset).limit(limit)).all()
    return rows, total


def get_product(db: Session, product_id: int) -> Product | None:
    return db.get(Product, product_id)


def find_products(db: Session, *, name: str, offset: int, limit: int) -> tuple[list[Product], int]:
    query = select(Product).where(Product.name.ilike(f"%{name}%"))
    total = db.scalar(select(func.count()).select_from(query.subquery())) or 0
    rows = db.scalars(query.order_by(Product.id).offset(offset).limit(limit)).all()
    return rows, total


def products_in_category(
    db: Session, *, category: str, offset: int, limit: int
) -> tuple[list[Product], int]:
    query = select(Product).where(func.lower(Product.category) == category.lower())
    total = db.scalar(select(func.count()).select_from(query.subquery())) or 0
    rows = db.scalars(query.order_by(Product.id).offset(offset).limit(limit)).all()
    return rows, total


def create_product(db: Session, product: ProductCreate) -> Product:
    row = Product(**product.model_dump())
    db.add(row)
    db.commit()
    db.refresh(row)
    return row


def update_product(db: Session, row: Product, product: ProductUpdate) -> Product:
    for field, value in product.model_dump().items():
        setattr(row, field, value)
    db.commit()
    db.refresh(row)
    return row


def delete_product(db: Session, row: Product) -> None:
    db.delete(row)
    db.commit()
