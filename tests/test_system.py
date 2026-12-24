import pytest
from uuid import uuid4
from fastapi.testclient import TestClient

from app.main import app
from app.database import SessionLocal
from app.events import publish_event, ORDER_REQUESTED
from app.models import Order


client = TestClient(app)


@pytest.fixture
def order_data():
    return {
        "customer_name": f"Test Customer {uuid4().hex[:8]}",
        "shop_name": "Automated Test Store",
        "amount": 5000
    }


@pytest.fixture
def fulfilled_order(order_data):
    response = client.post("/orders/sync", json=order_data)
    assert response.status_code == 201
    return response.json()["id"]


def test_home():
    response = client.get("/")
    assert response.status_code == 200


def test_database_health():
    response = client.get("/health")
    assert response.status_code == 200
    assert response.json()["database"] == "connected"


def test_async_order_creation(order_data):
    response = client.post("/orders/async", json=order_data)
    assert response.status_code == 202
    assert response.json()["processing_mode"] == "ASYNC"


def test_sync_order_creation(order_data):
    response = client.post("/orders/sync", json=order_data)
    assert response.status_code == 201
    assert response.json()["status"] == "FULFILLED"


def test_invalid_amount(order_data):
    order_data["amount"] = -100
    response = client.post("/orders/async", json=order_data)
    assert response.status_code == 422


def test_zero_amount(order_data):
    order_data["amount"] = 0
    response = client.post("/orders/async", json=order_data)
    assert response.status_code == 422


def test_missing_customer_name(order_data):
    del order_data["customer_name"]
    response = client.post("/orders/async", json=order_data)
    assert response.status_code == 422


def test_order_listing():
    response = client.get("/orders")
    assert response.status_code == 200
    assert isinstance(response.json(), list)


def test_order_details(fulfilled_order):
    response = client.get(f"/orders/{fulfilled_order}")
    assert response.status_code == 200
    assert response.json()["id"] == fulfilled_order


def test_order_not_found():
    response = client.get("/orders/2147483647")
    assert response.status_code == 404


def test_pagination():
    response = client.get("/orders?page=1&page_size=2")
    assert response.status_code == 200
    assert len(response.json()) <= 2


def test_invalid_pagination():
    response = client.get("/orders?page=0")
    assert response.status_code == 422


def test_event_listing():
    response = client.get("/events")
    assert response.status_code == 200


def test_order_event_history(fulfilled_order):
    response = client.get(
        f"/orders/{fulfilled_order}/events"
    )
    assert response.status_code == 200

    events = response.json()

    assert len(events) == 3
    assert all(
        event["status"] == "COMPLETED"
        for event in events
    )


def test_duplicate_event_prevention():
    with SessionLocal.begin() as db:
        order = Order(
            customer_name="Duplicate Event Test",
            shop_name="Test Store",
            amount=1000,
            status="PENDING",
            processing_mode="ASYNC"
        )

        db.add(order)
        db.flush()

        first = publish_event(
            db, order.id, ORDER_REQUESTED,
            {"order_id": order.id}
        )

        second = publish_event(
            db, order.id, ORDER_REQUESTED,
            {"order_id": order.id}
        )

        assert first.event_id == second.event_id


def test_dead_letter_queue():
    response = client.get("/dead-letter-queue")
    assert response.status_code == 200
    assert isinstance(response.json(), list)


def test_soft_delete(fulfilled_order):
    response = client.delete(
        f"/orders/{fulfilled_order}"
    )
    assert response.status_code == 200

    response = client.get(
        f"/orders/{fulfilled_order}"
    )
    assert response.status_code == 404


def test_deleted_data_retention(fulfilled_order):
    client.delete(f"/orders/{fulfilled_order}")

    response = client.get(
        f"/orders/{fulfilled_order}?include_deleted=true"
    )

    assert response.status_code == 200
    assert response.json()["deleted_at"] is not None


def test_restore_order(fulfilled_order):
    client.delete(f"/orders/{fulfilled_order}")

    response = client.patch(
        f"/orders/{fulfilled_order}/restore"
    )

    assert response.status_code == 200
    assert response.json()["deleted_at"] is None
    assert response.json()["status"] == "FULFILLED"


def test_restore_nonexistent_order():
    response = client.patch(
        "/orders/2147483647/restore"
    )
    assert response.status_code == 404

from datetime import timedelta
from sqlalchemy import select
from app.models import Event, DeadLetter, utc_now
from workers.worker import process_event, handle_failure


def make_worker_test_event(force_failure=False):
    with SessionLocal.begin() as db:
        order = Order(
            customer_name="Worker Test",
            shop_name="Worker Test Store",
            amount=2000,
            status="PENDING",
            processing_mode="ASYNC"
        )

        db.add(order)
        db.flush()

        event = publish_event(
            db,
            order.id,
            ORDER_REQUESTED,
            {
                "order_id": order.id,
                "force_failure": force_failure
            }
        )

        event.status = "PROCESSING"
        event.attempts = 1
        event.locked_by = "automated-test-worker"
        event.locked_until = utc_now() + timedelta(seconds=60)

        return event.event_id


def test_worker_successful_processing():
    event_id = make_worker_test_event()

    process_event(event_id, "automated-test-worker")

    with SessionLocal() as db:
        event = db.execute(
            select(Event).where(Event.event_id == event_id)
        ).scalar_one()

        assert event.status == "COMPLETED"
        assert event.processed_at is not None


def test_worker_retry():
    event_id = make_worker_test_event(True)

    handle_failure(
        event_id,
        "automated-test-worker",
        ValueError("Test failure")
    )

    with SessionLocal() as db:
        event = db.execute(
            select(Event).where(Event.event_id == event_id)
        ).scalar_one()

        assert event.status == "PENDING"
        assert event.last_error == "Test failure"
        assert event.locked_by is None


def test_worker_poison_message():
    event_id = make_worker_test_event(True)

    with pytest.raises(ValueError, match="Simulated poison message"):
        process_event(event_id, "automated-test-worker")


def test_worker_dead_letter():
    event_id = make_worker_test_event(True)

    with SessionLocal.begin() as db:
        event = db.execute(
            select(Event).where(Event.event_id == event_id)
        ).scalar_one()

        event.attempts = 3

    handle_failure(
        event_id,
        "automated-test-worker",
        ValueError("Permanent failure")
    )

    with SessionLocal() as db:
        event = db.execute(
            select(Event).where(Event.event_id == event_id)
        ).scalar_one()

        dead_letter = db.execute(
            select(DeadLetter).where(
                DeadLetter.event_id == event_id
            )
        ).scalar_one()

        assert event.status == "DEAD_LETTER"
        assert dead_letter.attempts == 3


def test_worker_invalid_ownership():
    event_id = make_worker_test_event()

    process_event(event_id, "unauthorized-worker")

    with SessionLocal() as db:
        event = db.execute(
            select(Event).where(Event.event_id == event_id)
        ).scalar_one()

        assert event.status == "PROCESSING"
        assert event.locked_by == "automated-test-worker"