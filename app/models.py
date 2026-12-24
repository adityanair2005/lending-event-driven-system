from datetime import datetime, timezone
from sqlalchemy import (
    Column, Integer, String, Numeric, DateTime,
    ForeignKey, JSON, Text, Index, UniqueConstraint
)
from app.database import Base


def utc_now():
    return datetime.now(timezone.utc).replace(tzinfo=None)


class Order(Base):
    __tablename__ = "orders"

    id = Column(Integer, primary_key=True, autoincrement=True)
    customer_name = Column(String(150), nullable=False)
    shop_name = Column(String(150), nullable=False)
    amount = Column(Numeric(12, 2), nullable=False)

    status = Column(
        String(30), nullable=False, default="PENDING"
    )

    created_at = Column(DateTime, default=utc_now, nullable=False)
    updated_at = Column(
        DateTime, default=utc_now, onupdate=utc_now
    )
    fulfilled_at = Column(DateTime, nullable=True)

    deleted_at = Column(DateTime, nullable=True, index=True)

    processing_mode = Column(
        String(20), nullable=False, default="ASYNC"
    )


class Event(Base):
    __tablename__ = "events"

    id = Column(Integer, primary_key=True, autoincrement=True)
    event_id = Column(String(36), unique=True, nullable=False)

    order_id = Column(
        Integer, ForeignKey("orders.id"),
        nullable=False, index=True
    )

    event_type = Column(String(50), nullable=False)
    payload = Column(JSON, nullable=False)

    status = Column(
        String(30), default="PENDING", nullable=False
    )

    attempts = Column(Integer, default=0, nullable=False)
    max_attempts = Column(Integer, default=3, nullable=False)

    created_at = Column(DateTime, default=utc_now, nullable=False)
    available_at = Column(DateTime, default=utc_now, nullable=False)

    locked_until = Column(DateTime, nullable=True)
    locked_by = Column(String(100), nullable=True)

    processed_at = Column(DateTime, nullable=True)
    last_error = Column(Text, nullable=True)

    __table_args__ = (
        Index(
            "idx_event_processing",
            "event_type", "status", "available_at"
        ),
        Index(
            "idx_event_recovery",
            "status", "locked_until"
        ),
        UniqueConstraint(
            "order_id", "event_type",
            name="uq_order_event_type"
        ),
    )


class DeadLetter(Base):
    __tablename__ = "dead_letter_queue"

    id = Column(Integer, primary_key=True, autoincrement=True)

    event_id = Column(
        String(36), ForeignKey("events.event_id"),
        nullable=False, unique=True
    )

    order_id = Column(
        Integer, ForeignKey("orders.id"), nullable=False
    )

    event_type = Column(String(50), nullable=False)
    payload = Column(JSON, nullable=False)

    attempts = Column(Integer, nullable=False)
    error_message = Column(Text, nullable=False)

    failed_at = Column(DateTime, default=utc_now, nullable=False)