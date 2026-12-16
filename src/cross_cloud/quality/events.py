"""Customer activity event data contract."""

from datetime import datetime, timedelta
from typing import Literal
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field, model_validator


class CustomerEvent(BaseModel):
    model_config = ConfigDict(extra="forbid")

    event_id: UUID
    customer_id: int = Field(gt=0, strict=True)
    product_id: int | None = Field(gt=0, strict=True)
    session_id: UUID

    event_type: Literal[
        "page_view",
        "product_view",
        "add_to_cart",
        "checkout",
    ]

    event_timestamp: datetime

    device_type: Literal["mobile", "desktop", "tablet"]

    traffic_source: Literal["organic", "paid", "direct", "referral"]

    schema_version: Literal[1]

    @model_validator(mode="after")
    def validate_event(self):
        if self.event_timestamp.utcoffset() != timedelta(0):
            raise ValueError("Event timestamp must be UTC.")

        if self.event_type == "page_view":
            if self.product_id is not None:
                raise ValueError("Page view must not contain a product ID.")
        elif self.product_id is None:
            raise ValueError("Product ID is required for this event.")

        return self
