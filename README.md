# Product & Inventory API

A modular FastAPI REST API backed by SQLite and SQLAlchemy. It provides product catalog, search, category filtering, pagination, and stock availability endpoints. On first startup it creates the database and seeds 1,000 deterministic sample products across six categories. Existing data is preserved on later starts.

## Prerequisites

- Python 3.12
- pip

## Install and run

From the project root, create and activate a virtual environment, then install the dependencies:

```powershell
py -3.12 -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
pip install -r requirements.txt
```

Run the development server:

```powershell
uvicorn app.main:app --reload
```

The service is available at `http://127.0.0.1:8000`. Interactive Swagger documentation is at [http://127.0.0.1:8000/docs](http://127.0.0.1:8000/docs), and the alternative ReDoc page is `/redoc`. SQLite stores data in `products.db` in the current working directory.

## Endpoints

| Method | Path | Behavior |
| --- | --- | --- |
| GET | `/` | Welcome message |
| GET | `/health` | Health status |
| GET | `/products?page=1&page_size=20` | Paginated product list; page size is 1–100 |
| GET | `/products/search?name=mouse` | Case-insensitive partial name search with pagination |
| GET | `/products/category/Electronics?page=1&page_size=20` | Category filter with pagination |
| GET | `/products/{product_id}` | Read a product |
| GET | `/products/{product_id}/stock` | Stock quantity and availability |
| POST | `/products` | Create a product (201) |
| PUT | `/products/{product_id}` | Replace product fields (200) |
| DELETE | `/products/{product_id}` | Delete a product (204) |

List, search, and category endpoints return `{ "items": [...], "total": 1000, "page": 1, "page_size": 20 }`. Products require a non-empty name and category, a positive price, and a non-negative integer quantity. Missing products return 404 and invalid input returns 422.

## Example requests

```powershell
curl.exe http://127.0.0.1:8000/health
curl.exe "http://127.0.0.1:8000/products?page=1&page_size=10"
curl.exe "http://127.0.0.1:8000/products/search?name=mouse"
curl.exe http://127.0.0.1:8000/products/category/Electronics
curl.exe http://127.0.0.1:8000/products/1/stock
```

Create a product:

```powershell
curl.exe -X POST http://127.0.0.1:8000/products -H "Content-Type: application/json" -d '{"name":"Travel Adapter","description":"Universal USB-C travel adapter","category":"Electronics","price":24.99,"quantity":50}'
```

Update a product (PUT supplies all product fields):

```powershell
curl.exe -X PUT http://127.0.0.1:8000/products/1 -H "Content-Type: application/json" -d '{"name":"Wireless Mouse Updated","description":"Ergonomic wireless mouse","category":"Electronics","price":29.99,"quantity":40}'
```

Delete a product:

```powershell
curl.exe -i -X DELETE http://127.0.0.1:8000/products/1
```

## Project files

- `app/main.py`: application setup, startup database creation and seed data, root and health endpoints.
- `app/database.py`: SQLite engine, SQLAlchemy base, session factory, request session dependency.
- `app/models.py`: SQLAlchemy Product table and query indexes.
- `app/schemas.py`: Pydantic input validation and API response models.
- `app/crud.py`: database queries and create/update/delete operations.
- `app/routes/products.py`: product, search, category, and stock HTTP routes.
- `requirements.txt`: runtime dependencies.
- `.gitignore`: generated database, virtual environment, and Python cache exclusions.

## Automated tests

Install the test dependencies in the active virtual environment:

```powershell
python -m pip install -r requirements.txt
python -m pip install -r requirements-dev.txt
```

Run the API test suite from the project root:

```powershell
python -m pytest -v
```

The tests use FastAPI's `TestClient` and create a separate SQLite database in a temporary directory for each test. They override the API's `get_db` dependency and bypass the production startup lifespan, so they neither seed nor write to `products.db`. The fixture also checks that each request-scoped SQLAlchemy session is closed and removes its temporary database resources afterward.

## Continuous Integration

The GitHub Actions workflow is `.github/workflows/ci.yml`. It runs on pushes to `main` and on pull requests targeting `main`. GitHub checks out the code, installs Python 3.12, installs application and test dependencies, then runs `python -m pytest -v`. A failing test makes the workflow check fail; all tests passing makes it succeed. No deployment or Docker steps are configured.
