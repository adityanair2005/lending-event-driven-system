import time
import httpx
import statistics
import json
from pathlib import Path

BASE_URL = "http://127.0.0.1:8020"
results = {}

with httpx.Client(timeout=30) as client:
    for mode in ["sync", "async"]:
        timings = []

        for i in range(10):
            start = time.perf_counter()

            response = client.post(
                f"{BASE_URL}/orders/{mode}",
                json={
                    "customer_name": f"Completion Test {i+1}",
                    "shop_name": "Completion Benchmark",
                    "amount": 10000
                }
            )

            response.raise_for_status()
            order = response.json()
            order_id = order["id"]

            deadline = time.monotonic() + 60

            while order["status"] != "FULFILLED":
                if time.monotonic() > deadline:
                    raise TimeoutError(
                        f"Order {order_id} timed out"
                    )

                time.sleep(0.05)

                response = client.get(
                    f"{BASE_URL}/orders/{order_id}"
                )
                response.raise_for_status()
                order = response.json()

            elapsed = (time.perf_counter() - start) * 1000
            timings.append(elapsed)

            print(
                f"{mode.upper()} | Order {order_id} | "
                f"Fulfilled in {elapsed:.2f} ms"
            )

        results[mode] = {
            "orders": len(timings),
            "average_ms": round(statistics.mean(timings), 2),
            "median_ms": round(statistics.median(timings), 2),
            "minimum_ms": round(min(timings), 2),
            "maximum_ms": round(max(timings), 2)
        }

print("\nEND-TO-END PERFORMANCE RESULTS")
print(json.dumps(results, indent=4))

output = Path(__file__).parent / "completion_results.json"

output.write_text(
    json.dumps(results, indent=4),
    encoding="utf-8"
)

print("\nResults saved successfully.")