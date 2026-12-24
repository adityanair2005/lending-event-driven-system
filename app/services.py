import time
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models import Order, utc_now
from app.schemas import OrderCreate
from app.events import (
    publish_event,
    ORDER_REQUESTED,
    ORDER_CREATED,
    ORDER_PAID,
    ORDER_FULFILLED
)


PROCESSING_DELAY = 0.1


def create_async_order(db: Session, data: OrderCreate):
    order = Order(
        customer_name=data.customer_name,
        shop_name=data.shop_name,
        amount=data.amount,
        status="PENDING",
        processing_mode="ASYNC"
    )

    db.add(order)
    db.flush()

    publish_event(
        db,
        order.id,
        ORDER_REQUESTED,
        {"order_id": order.id}
    )

    db.commit()
    db.refresh(order)

    return order


def create_sync_order(db: Session, data: OrderCreate):
    order = Order(
        customer_name=data.customer_name,
        shop_name=data.shop_name,
        amount=data.amount,
        status="PENDING",
        processing_mode="SYNC"
    )

    db.add(order)
    db.flush()

    for status, event_type in [
        ("CREATED", ORDER_CREATED),
        ("PAID", ORDER_PAID),
        ("FULFILLED", ORDER_FULFILLED)
    ]:
        time.sleep(PROCESSING_DELAY)

        order.status = status
        order.updated_at = utc_now()

        event = publish_event(
            db,
            order.id,
            event_type,
            {"order_id": order.id}
        )

        event.status = "COMPLETED"
        event.attempts = 1
        event.processed_at = utc_now()

    order.fulfilled_at = utc_now()

    db.commit()
    db.refresh(order)

    return order


def get_order(
    db: Session,
    order_id: int,
    include_deleted: bool = False
):
    query = select(Order).where(Order.id == order_id)

    if not include_deleted:
        query = query.where(Order.deleted_at.is_(None))

    return db.execute(query).scalar_one_or_none()


def list_orders(
    db: Session,
    page: int = 1,
    page_size: int = 20,
    include_deleted: bool = False
):
    query = select(Order)

    if not include_deleted:
        query = query.where(Order.deleted_at.is_(None))

    query = (
        query.order_by(Order.id.desc())
        .offset((page - 1) * page_size)
        .limit(page_size)
    )

    return db.execute(query).scalars().all()


def soft_delete_order(db: Session, order_id: int):
    order = db.execute(
        select(Order)
        .where(
            Order.id == order_id,
            Order.deleted_at.is_(None)
        )
        .with_for_update()
    ).scalar_one_or_none()

    if not order:
        return None

    if order.status != "FULFILLED":
        raise ValueError(
            "Only fulfilled orders can be soft deleted"
        )

    order.deleted_at = utc_now()
    order.updated_at = utc_now()

    db.commit()
    db.refresh(order)

    return order


def restore_order(db: Session, order_id: int):
    order = db.execute(
        select(Order)
        .where(
            Order.id == order_id,
            Order.deleted_at.is_not(None)
        )
        .with_for_update()
    ).scalar_one_or_none()

    if not order:
        return None

    order.deleted_at = None
    order.updated_at = utc_now()

    db.commit()
    db.refresh(order)

    return order