from fastapi import FastAPI, Depends, HTTPException, Query
from sqlalchemy import select, text
from sqlalchemy.orm import Session

from app.database import get_db
from app.models import Event, DeadLetter
from app.schemas import (
    OrderCreate,
    OrderResponse,
    EventResponse,
    DeadLetterResponse
)
from app.services import (
    create_async_order,
    create_sync_order,
    get_order,
    list_orders,
    soft_delete_order,
    restore_order
)

app = FastAPI(
    title="Event-Driven Lending Order System",
    version="1.0.0",
    description=(
        "Event-driven order processing with independent workers, "
        "automatic retries, crash recovery and data retention."
    )
)


@app.get("/", tags=["Health"])
def home():
    return {
        "project": "Event-Driven Lending Order System",
        "stage": 3,
        "status": "Running"
    }


@app.get("/health", tags=["Health"])
def health(db: Session = Depends(get_db)):
    db.execute(text("SELECT 1"))
    return {
        "status": "healthy",
        "database": "connected"
    }


@app.post(
    "/orders/async",
    response_model=OrderResponse,
    status_code=202,
    tags=["Orders"]
)
def create_async(
    data: OrderCreate,
    db: Session = Depends(get_db)
):
    return create_async_order(db, data)


@app.post(
    "/orders/sync",
    response_model=OrderResponse,
    status_code=201,
    tags=["Orders"]
)
def create_sync(
    data: OrderCreate,
    db: Session = Depends(get_db)
):
    return create_sync_order(db, data)


@app.get(
    "/orders",
    response_model=list[OrderResponse],
    tags=["Orders"]
)
def get_orders(
    page: int = Query(1, ge=1),
    page_size: int = Query(20, ge=1, le=100),
    include_deleted: bool = False,
    db: Session = Depends(get_db)
):
    return list_orders(
        db, page, page_size, include_deleted
    )


@app.get(
    "/orders/{order_id}",
    response_model=OrderResponse,
    tags=["Orders"]
)
def order_details(
    order_id: int,
    include_deleted: bool = False,
    db: Session = Depends(get_db)
):
    order = get_order(db, order_id, include_deleted)

    if not order:
        raise HTTPException(404, "Order not found")

    return order


@app.delete(
    "/orders/{order_id}",
    tags=["Data Retention"]
)
def delete_order(
    order_id: int,
    db: Session = Depends(get_db)
):
    try:
        order = soft_delete_order(db, order_id)

    except ValueError as error:
        raise HTTPException(409, str(error))

    if not order:
        raise HTTPException(404, "Order not found")

    return {
        "message": "Order soft deleted successfully",
        "order_id": order_id,
        "retention": "Minimum 7 years"
    }


@app.patch(
    "/orders/{order_id}/restore",
    response_model=OrderResponse,
    tags=["Data Retention"]
)
def restore(
    order_id: int,
    db: Session = Depends(get_db)
):
    order = restore_order(db, order_id)

    if not order:
        raise HTTPException(
            404, "Deleted order not found"
        )

    return order


@app.get(
    "/events",
    response_model=list[EventResponse],
    tags=["Events"]
)
def get_events(
    page: int = Query(1, ge=1),
    page_size: int = Query(20, ge=1, le=100),
    status: str | None = None,
    db: Session = Depends(get_db)
):
    query = select(Event)

    if status:
        query = query.where(Event.status == status)

    query = (
        query.order_by(Event.id.desc())
        .offset((page - 1) * page_size)
        .limit(page_size)
    )

    return db.execute(query).scalars().all()


@app.get(
    "/orders/{order_id}/events",
    response_model=list[EventResponse],
    tags=["Events"]
)
def order_events(
    order_id: int,
    db: Session = Depends(get_db)
):
    if not get_order(db, order_id, True):
        raise HTTPException(404, "Order not found")

    return db.execute(
        select(Event)
        .where(Event.order_id == order_id)
        .order_by(Event.id)
    ).scalars().all()


@app.get(
    "/dead-letter-queue",
    response_model=list[DeadLetterResponse],
    tags=["Events"]
)
def dead_letter_queue(
    page: int = Query(1, ge=1),
    page_size: int = Query(20, ge=1, le=100),
    db: Session = Depends(get_db)
):
    return db.execute(
        select(DeadLetter)
        .order_by(DeadLetter.id.desc())
        .offset((page - 1) * page_size)
        .limit(page_size)
    ).scalars().all()