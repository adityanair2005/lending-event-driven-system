import argparse
import os
import time
import logging
from uuid import uuid4
from datetime import timedelta

from sqlalchemy import select, and_, or_

from app.database import SessionLocal
from app.models import Order, Event, DeadLetter, utc_now
from app.services import PROCESSING_DELAY
from app.events import (
    publish_event,
    ORDER_REQUESTED,
    ORDER_CREATED,
    ORDER_PAID,
    ORDER_FULFILLED
)


logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s | %(levelname)s | %(message)s"
)

logger = logging.getLogger(__name__)

LEASE_SECONDS = 10
POLL_INTERVAL = 0.2

WORKER_EVENTS = {
    "order": ORDER_REQUESTED,
    "payment": ORDER_CREATED,
    "fulfillment": ORDER_PAID
}

TRANSITIONS = {
    ORDER_REQUESTED: ("PENDING", "CREATED", ORDER_CREATED),
    ORDER_CREATED: ("CREATED", "PAID", ORDER_PAID),
    ORDER_PAID: ("PAID", "FULFILLED", ORDER_FULFILLED)
}


def move_to_dead_letter(db, event, error):
    event.status = "DEAD_LETTER"
    event.last_error = str(error)
    event.locked_by = None
    event.locked_until = None

    db.add(
        DeadLetter(
            event_id=event.event_id,
            order_id=event.order_id,
            event_type=event.event_type,
            payload=event.payload,
            attempts=event.attempts,
            error_message=str(error)
        )
    )


def claim_event(worker_type, worker_id):
    with SessionLocal.begin() as db:
        now = utc_now()

        event = db.execute(
            select(Event)
            .where(
                Event.event_type == WORKER_EVENTS[worker_type],
                or_(
                    and_(
                        Event.status == "PENDING",
                        Event.available_at <= now
                    ),
                    and_(
                        Event.status == "PROCESSING",
                        Event.locked_until <= now
                    )
                )
            )
            .order_by(Event.id)
            .limit(1)
            .with_for_update(skip_locked=True)
        ).scalar_one_or_none()

        if not event:
            return None

        if event.attempts >= event.max_attempts:
            move_to_dead_letter(
                db, event, "Maximum attempts exceeded"
            )
            return None

        if event.status == "PROCESSING":
            logger.info(
                "Recovering expired event %s",
                event.event_id
            )

        event.status = "PROCESSING"
        event.attempts += 1
        event.locked_by = worker_id
        event.locked_until = now + timedelta(
            seconds=LEASE_SECONDS
        )

        return event.event_id


def process_event(event_id, worker_id):
    with SessionLocal.begin() as db:
        event = db.execute(
            select(Event)
            .where(Event.event_id == event_id)
            .with_for_update()
        ).scalar_one_or_none()

        if (
            not event
            or event.status != "PROCESSING"
            or event.locked_by != worker_id
            or event.locked_until <= utc_now()
        ):
            return

        if (
            not isinstance(event.payload, dict)
            or event.payload.get("order_id") != event.order_id
        ):
            raise ValueError("Invalid event payload")

        if event.payload.get("force_failure"):
            raise ValueError("Simulated poison message")

        order = db.execute(
            select(Order)
            .where(Order.id == event.order_id)
            .with_for_update()
        ).scalar_one_or_none()

        if not order or order.deleted_at:
            raise ValueError("Order unavailable")

        expected, next_status, next_event = (
            TRANSITIONS[event.event_type]
        )

        if order.status != expected:
            raise ValueError(
                f"Invalid order transition: {order.status}"
            )

        time.sleep(PROCESSING_DELAY)

        order.status = next_status
        order.updated_at = utc_now()

        if next_status == "FULFILLED":
            order.fulfilled_at = utc_now()

        published = publish_event(
            db,
            order.id,
            next_event,
            {"order_id": order.id}
        )

        if next_event == ORDER_FULFILLED:
            published.status = "COMPLETED"
            published.processed_at = utc_now()

        event.status = "COMPLETED"
        event.processed_at = utc_now()
        event.locked_by = None
        event.locked_until = None

        logger.info(
            "Order %s -> %s",
            order.id,
            next_status
        )


def handle_failure(event_id, worker_id, error):
    with SessionLocal.begin() as db:
        event = db.execute(
            select(Event)
            .where(Event.event_id == event_id)
            .with_for_update()
        ).scalar_one_or_none()

        if (
            not event
            or event.status != "PROCESSING"
            or event.locked_by != worker_id
        ):
            return

        event.last_error = str(error)

        if event.attempts >= event.max_attempts:
            move_to_dead_letter(db, event, error)

            logger.error(
                "Event %s moved to dead-letter queue",
                event_id
            )
        else:
            delay = 2 ** event.attempts

            event.status = "PENDING"
            event.available_at = utc_now() + timedelta(
                seconds=delay
            )
            event.locked_by = None
            event.locked_until = None

            logger.warning(
                "Event %s will retry in %s seconds",
                event_id,
                delay
            )


def run_worker(worker_type, crash=False):
    worker_id = f"{worker_type}-{uuid4().hex[:8]}"

    logger.info("Started worker: %s", worker_id)

    while True:
        try:
            event_id = claim_event(
                worker_type, worker_id
            )

            if not event_id:
                time.sleep(POLL_INTERVAL)
                continue

            logger.info("Claimed event: %s", event_id)

            if crash:
                logger.warning("Simulating worker crash")
                os._exit(1)

            try:
                process_event(event_id, worker_id)

            except Exception as error:
                logger.error("Processing failed: %s", error)

                handle_failure(
                    event_id, worker_id, error
                )

        except KeyboardInterrupt:
            logger.info("Worker stopped")
            break

        except Exception as error:
            logger.error("Worker error: %s", error)
            time.sleep(1)


if __name__ == "__main__":
    parser = argparse.ArgumentParser()

    parser.add_argument(
        "worker",
        choices=["order", "payment", "fulfillment"]
    )

    parser.add_argument(
        "--crash",
        action="store_true"
    )

    args = parser.parse_args()

    run_worker(args.worker, args.crash)