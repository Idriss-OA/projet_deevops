"""Product and stock endpoints."""

from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, Query, Response, status
from sqlalchemy.orm import Session

from app import crud
from app.database import get_db
from app.schemas import ProductCreate, ProductPage, ProductRead, ProductUpdate, StockRead

router = APIRouter(prefix="/products", tags=["products"])
DbSession = Annotated[Session, Depends(get_db)]


def _page(items, total: int, page: int, page_size: int) -> ProductPage:
    return ProductPage(items=items, total=total, page=page, page_size=page_size)


@router.get("", response_model=ProductPage)
def read_products(
    db: DbSession,
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=20, ge=1, le=100),
) -> ProductPage:
    rows, total = crud.list_products(db, offset=(page - 1) * page_size, limit=page_size)
    return _page(rows, total, page, page_size)


# Keep the static /search path before /{product_id} so it is not parsed as an ID.

@router.get("/search", response_model=ProductPage)
def search_products(
    db: DbSession,
    name: str = Query(min_length=1, max_length=160),
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=20, ge=1, le=100),
) -> ProductPage:
    clean_name = name.strip()

    if not clean_name:
        raise HTTPException(
            status_code=422,
            detail="Search name must not be blank",
        )

    rows, total = crud.find_products(
        db,
        name=clean_name,
        offset=(page - 1) * page_size,
        limit=page_size,
    )

    return _page(rows, total, page, page_size)



@router.get("/category/{category}", response_model=ProductPage)
def read_category(
    category: str,
    db: DbSession,
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=20, ge=1, le=100),
) -> ProductPage:
    rows, total = crud.products_in_category(
        db, category=category, offset=(page - 1) * page_size, limit=page_size
    )
    return _page(rows, total, page, page_size)


@router.post("", response_model=ProductRead, status_code=status.HTTP_201_CREATED)
def create_product(product: ProductCreate, db: DbSession) -> ProductRead:
    return crud.create_product(db, product)


@router.get("/{product_id}/stock", response_model=StockRead)
def check_stock(product_id: int, db: DbSession) -> StockRead:
    row = crud.get_product(db, product_id)
    if row is None:
        raise HTTPException(status_code=404, detail="Product not found")
    return StockRead(
        product_id=row.id,
        product_name=row.name,
        quantity=row.quantity,
        in_stock=row.quantity > 0,
    )


@router.get("/{product_id}", response_model=ProductRead)
def read_product(product_id: int, db: DbSession) -> ProductRead:
    row = crud.get_product(db, product_id)
    if row is None:
        raise HTTPException(status_code=404, detail="Product not found")
    return row


@router.put("/{product_id}", response_model=ProductRead)
def update_product(product_id: int, product: ProductUpdate, db: DbSession) -> ProductRead:
    row = crud.get_product(db, product_id)
    if row is None:
        raise HTTPException(status_code=404, detail="Product not found")
    return crud.update_product(db, row, product)


@router.delete("/{product_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_product(product_id: int, db: DbSession) -> Response:
    row = crud.get_product(db, product_id)
    if row is None:
        raise HTTPException(status_code=404, detail="Product not found")
    crud.delete_product(db, row)
    return Response(status_code=status.HTTP_204_NO_CONTENT)
