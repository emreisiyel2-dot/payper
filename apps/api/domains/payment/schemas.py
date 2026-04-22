from datetime import datetime
from decimal import Decimal
from typing import Literal

from pydantic import BaseModel, field_validator


# ── Customer requests ──────────────────────────────────────────────


class CreatePaymentIntentRequest(BaseModel):
    customer_session_token: str
    claim_ids: list[str]
    return_url: str = "http://localhost:5173/payment/result"
    method: Literal["online_card", "pos_terminal"] = "online_card"

    @field_validator("claim_ids")
    @classmethod
    def claim_ids_not_empty(cls, v):
        if not v:
            raise ValueError("claim_ids cannot be empty")
        return v


# ── Merchant — VenuePaymentAccount ────────────────────────────────


class VenuePaymentAccountCreate(BaseModel):
    provider_name: str
    display_name: str
    credentials: dict


class VenuePaymentAccountRead(BaseModel):
    model_config = {"from_attributes": True}
    id: str
    venue_id: str
    provider_name: str
    display_name: str
    is_active: bool
    environment: str
    created_at: datetime


# ── Read schemas ───────────────────────────────────────────────────


class PaymentIntentRead(BaseModel):
    model_config = {"from_attributes": True}
    id: str
    amount: Decimal
    currency: str
    method: str
    status: str
    payment_url: str | None = None
    created_at: datetime


class PaymentRead(BaseModel):
    model_config = {"from_attributes": True}
    id: str
    amount: Decimal
    currency: str
    status: str
    paid_at: datetime | None = None
