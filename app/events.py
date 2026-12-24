from uuid import uuid4
from sqlalchemy import select
from sqlalchemy.orm import Session
from app.models import Event, utc_now


ORDER_REQUESTED = "ORDER_REQUESTED"
ORDER_CREATED = "ORDER_CREATED"
ORDER_PAID = "ORDER_PAID"
ORDER_FULFILLED = "ORDER_FULFILLED"

VALID_EVENTS = {
    ORDER_REQUESTED,
    ORDER_CREATED,
    ORDER_PAID,
    ORDER_FULFILLED
}


def publish_event(
    db: Session,
    order_id: int,
    event_type: str,
    payload: dict
):
    if event_type not in VALID_EVENTS:
        raise ValueError("Invalid event type")

    existing_event = db.execute(
        select(Event).where(
            Event.order_id == order_id,
            Event.event_type == event_type
        )
    ).scalar_one_or_none()

    if existing_event:
        return existing_event

    event = Event(
        event_id=str(uuid4()),
        order_id=order_id,
        event_type=event_type,
        payload=payload,
        status="PENDING",
        attempts=0,
        max_attempts=3,
        created_at=utc_now(),
        available_at=utc_now()
    )

    db.add(event)
    db.flush()

    return event