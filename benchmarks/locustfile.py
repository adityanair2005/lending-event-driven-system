from locust import HttpUser, task, constant
from uuid import uuid4


class SyncUser(HttpUser):
    wait_time = constant(1)

    @task
    def create_sync_order(self):
        self.client.post(
            "/orders/sync",
            json={
                "customer_name": f"Benchmark {uuid4().hex[:8]}",
                "shop_name": "Benchmark Store",
                "amount": 10000
            },
            name="Synchronous Order"
        )


class AsyncUser(HttpUser):
    wait_time = constant(1)

    @task
    def create_async_order(self):
        self.client.post(
            "/orders/async",
            json={
                "customer_name": f"Benchmark {uuid4().hex[:8]}",
                "shop_name": "Benchmark Store",
                "amount": 10000
            },
            name="Asynchronous Order"
        )