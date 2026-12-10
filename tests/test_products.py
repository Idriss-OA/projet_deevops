"""API tests using an isolated, temporary SQLite database."""

from collections.abc import Generator
from contextlib import asynccontextmanager

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import Session, sessionmaker

from app.database import Base, get_db
from app.main import app
from app.models import Product


class TrackedSession(Session):
    """Session that records whether request cleanup called close()."""

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.was_closed = False

    def close(self) -> None:
        self.was_closed = True
        super().close()


@pytest.fixture
def client(tmp_path) -> Generator[TestClient, None, None]:
    """Provide a client backed only by a disposable per-test database."""
    test_database = tmp_path / "test_products.sqlite"
    test_engine = create_engine(
        f"sqlite:///{test_database.as_posix()}",
        connect_args={"check_same_thread": False},
    )
    Base.metadata.create_all(bind=test_engine)
    TestSession = sessionmaker(bind=test_engine, class_=TrackedSession, expire_on_commit=False)
    request_sessions: list[TrackedSession] = []

    def override_get_db() -> Generator[Session, None, None]:
        db = TestSession()
        request_sessions.append(db)
        try:
            yield db
        finally:
            db.close()

    with TestSession() as db:
        db.add_all(
            [
                Product(
                    name="Test Phone Alpha",
                    description="First searchable phone",
                    category="Electronics",
                    price=199.99,
                    quantity=12,
                ),
                Product(
                    name="Test Phone Beta",
                    description="Second searchable phone",
                    category="Electronics",
                    price=249.50,
                    quantity=0,
                ),
                Product(
                    name="Test Laptop",
                    description="A test computer",
                    category="Computers",
                    price=899.00,
                    quantity=4,
                ),
            ]
        )
        db.commit()

    original_lifespan = app.router.lifespan_context

    @asynccontextmanager
    async def isolated_lifespan(_app):
        """Skip production table creation and seeding while testing."""
        yield

    app.router.lifespan_context = isolated_lifespan
    app.dependency_overrides[get_db] = override_get_db
    try:
        with TestClient(app) as test_client:
            yield test_client
        assert all(session.was_closed for session in request_sessions), (
            "Every request-scoped SQLAlchemy session must be closed"
        )
    finally:
        app.dependency_overrides.pop(get_db, None)
        app.router.lifespan_context = original_lifespan
        Base.metadata.drop_all(bind=test_engine)
        test_engine.dispose()


def valid_product(**overrides) -> dict:
    product = {
        "name": "Test Accessory",
        "description": "An accessory created by an API test",
        "category": "Electronics",
        "price": 19.99,
        "quantity": 8,
    }
    product.update(overrides)
    return product


def test_welcome_and_health(client: TestClient) -> None:
    welcome = client.get("/")
    health = client.get("/health")

    assert welcome.status_code == 200
    assert welcome.json()["docs"] == "/docs"
    assert health.status_code == 200
    assert health.json() == {"status": "healthy"}


def test_list_products_and_pagination(client: TestClient) -> None:
    first_page = client.get("/products", params={"page": 1, "page_size": 2})
    second_page = client.get("/products", params={"page": 2, "page_size": 2})

    assert first_page.status_code == 200
    assert first_page.json()["total"] == 3
    assert first_page.json()["page"] == 1
    assert first_page.json()["page_size"] == 2
    assert len(first_page.json()["items"]) == 2
    assert second_page.json()["page"] == 2
    assert [item["name"] for item in second_page.json()["items"]] == ["Test Laptop"]


def test_get_existing_product(client: TestClient) -> None:
    response = client.get("/products/1")

    assert response.status_code == 200
    assert response.json()["name"] == "Test Phone Alpha"
    assert response.json()["price"] == 199.99


def test_get_missing_product_returns_404(client: TestClient) -> None:
    assert client.get("/products/9999").status_code == 404


def test_search_products_by_name(client: TestClient) -> None:
    response = client.get("/products/search", params={"name": "phone"})

    assert response.status_code == 200
    assert response.json()["total"] == 2
    assert all("Phone" in item["name"] for item in response.json()["items"])


def test_search_with_blank_name_returns_422(client: TestClient) -> None:
    response = client.get("/products/search", params={"name": "   "})

    assert response.status_code == 422


def test_filter_products_by_category(client: TestClient) -> None:
    response = client.get("/products/category/Electronics")

    assert response.status_code == 200
    assert response.json()["total"] == 2
    assert all(item["category"] == "Electronics" for item in response.json()["items"])


def test_check_product_stock(client: TestClient) -> None:
    response = client.get("/products/1/stock")

    assert response.status_code == 200
    assert response.json() == {
        "product_id": 1,
        "product_name": "Test Phone Alpha",
        "quantity": 12,
        "in_stock": True,
    }


def test_check_missing_product_stock_returns_404(client: TestClient) -> None:
    assert client.get("/products/9999/stock").status_code == 404


def test_create_product(client: TestClient) -> None:
    response = client.post("/products", json=valid_product())

    assert response.status_code == 201
    assert response.json()["name"] == "Test Accessory"
    assert response.json()["id"] == 4
    assert "created_at" in response.json()


@pytest.mark.parametrize(
    "overrides",
    [
        {"name": "   "},
        {"price": 0},
        {"quantity": -1},
        {"category": ""},
    ],
)
def test_create_rejects_invalid_product_data(client: TestClient, overrides: dict) -> None:
    response = client.post("/products", json=valid_product(**overrides))

    assert response.status_code == 422


def test_update_product(client: TestClient) -> None:
    response = client.put(
        "/products/1",
        json=valid_product(name="Updated Phone", price=299.99, quantity=20),
    )

    assert response.status_code == 200
    assert response.json()["name"] == "Updated Phone"
    assert response.json()["quantity"] == 20


@pytest.mark.parametrize("method", ["put", "delete"])
def test_mutation_of_missing_product_returns_404(client: TestClient, method: str) -> None:
    if method == "put":
        response = client.put("/products/9999", json=valid_product())
    else:
        response = client.delete("/products/9999")

    assert response.status_code == 404


def test_delete_product(client: TestClient) -> None:
    response = client.delete("/products/1")

    assert response.status_code == 204
    assert response.content == b""
    assert client.get("/products/1").status_code == 404
