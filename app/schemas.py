from datetime import datetime
from decimal import Decimal
from pydantic import BaseModel, Field, ConfigDict


class OrderCreate(BaseModel):
    customer_name: str = Field(min_length=2, max_length=150)
    shop_name: str = Field(min_length=2, max_length=150)
    amount: Decimal = Field(
        gt=0, max_digits=12, decimal_places=2
    )


class OrderResponse(BaseModel):
    id: int
    customer_name: str
    shop_name: str
    amount: Decimal
    status: str
    processing_mode: str
    created_at: datetime
    updated_at: datetime | None = None
    fulfilled_at: datetime | None = None
    deleted_at: datetime | None = None

    model_config = ConfigDict(from_attributes=True)


class EventResponse(BaseModel):
    event_id: str
    order_id: int
    event_type: str
    payload: dict
    status: str
    attempts: int
    max_attempts: int
    created_at: datetime
    available_at: datetime
    locked_until: datetime | None = None
    processed_at: datetime | None = None
    last_error: str | None = None

    model_config = ConfigDict(from_attributes=True)


class DeadLetterResponse(BaseModel):
    event_id: str
    order_id: int
    event_type: str
    payload: dict
    attempts: int
    error_message: str
    failed_at: datetime

    model_config = ConfigDict(from_attributes=True)