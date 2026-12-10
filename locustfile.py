
from locust import HttpUser, task, between


class ProductUser(HttpUser):

    # Wait between 1 and 3 seconds between tasks
    wait_time = between(1, 3)

    @task(5)
    def get_products(self):
        self.client.get("/products", name="/products")

    @task(3)
    def get_product(self):
        self.client.get("/products/1", name="/products/{id}")

    @task(2)
    def search_products(self):
        self.client.get(
            "/products/search",
            params={"name": "Laptop"},
            name="/products/search"
        )

    @task(2)
    def get_products_by_category(self):
        self.client.get(
            "/products/category/electronics",
            name="/products/category/{category}"
        )

    @task(1)
    def check_stock(self):
        self.client.get("/products/1/stock", name="/products/{id}/stock")
