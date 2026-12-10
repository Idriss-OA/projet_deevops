"""FastAPI application entry point."""

from contextlib import asynccontextmanager

from fastapi import FastAPI
from sqlalchemy import func, select

from app.database import Base, SessionLocal, engine
from app.models import Product
from app.routes.products import router as products_router

PRODUCT_NAMES = [
    "Wireless Mouse", "Mechanical Keyboard", "USB-C Hub", "Laptop Stand", "Webcam",
    "Bluetooth Speaker", "Noise-Cancelling Headphones", "Portable SSD", "Power Bank",
    "Smart LED Bulb", "Ceramic Mug", "Insulated Water Bottle", "Desk Lamp", "Notebook",
    "Backpack", "Running Shoes", "Cotton T-Shirt", "Yoga Mat", "Cookware Set", "Garden Shears",
]
CATEGORIES = ["Electronics", "Home & Kitchen", "Office", "Sports", "Fashion", "Garden"]
DESCRIPTIONS = {
    "Electronics": "Reliable everyday technology with tested components and a manufacturer warranty.",
    "Home & Kitchen": "A practical home essential made for regular use and easy care.",
    "Office": "A durable workspace accessory designed to keep daily tasks comfortable and organized.",
    "Sports": "A versatile piece of active gear built for training, recreation, and everyday movement.",
    "Fashion": "A comfortable wardrobe staple made with carefully selected materials.",
    "Garden": "A dependable garden tool made to help with routine outdoor projects.",
}


def seed_products() -> None:
    """Insert a deterministic catalog once, without duplicating it on restarts."""
    with SessionLocal() as db:
        if (db.scalar(select(func.count()).select_from(Product)) or 0) > 0:
            return
        products = []
        for index in range(1000):
            category = CATEGORIES[index % len(CATEGORIES)]
            name = PRODUCT_NAMES[index % len(PRODUCT_NAMES)]
            products.append(
                Product(
                    name=f"{name} {index // len(PRODUCT_NAMES) + 1:03d}",
                    description=DESCRIPTIONS[category],
                    category=category,
                    price=round(5.99 + ((index * 37) % 24000) / 100, 2),
                    quantity=(index * 13) % 101,
                )
            )
        db.add_all(products)
        db.commit()


@asynccontextmanager
async def lifespan(_app: FastAPI):
    Base.metadata.create_all(bind=engine)
    seed_products()
    yield


app = FastAPI(
    title="Product & Inventory API",
    description="A product catalog and inventory API for performance testing.",
    version="1.0.0",
    lifespan=lifespan,
)
app.include_router(products_router)


@app.get("/", tags=["general"])
def welcome() -> dict[str, str]:
    return {"message": "Welcome to the Product & Inventory API", "docs": "/docs"}


@app.get("/health", tags=["general"])
def health() -> dict[str, str]:
    return {"status": "healthy"}
