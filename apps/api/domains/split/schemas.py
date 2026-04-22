from datetime import datetime

from pydantic import BaseModel, computed_field, field_validator


class CheckLineItemRead(BaseModel):
    model_config = {"from_attributes": True}
    id: str
    name: str
    unit_price: float
    quantity_total: int
    quantity_unclaimed: int
    quantity_paid: int
    status: str
    is_shared: bool = False
    amount_reserved: float = 0.0
    amount_paid: float = 0.0

    @computed_field
    @property
    def remaining_allocatable(self) -> float:
        capacity = round(self.unit_price * self.quantity_total, 2)
        allocated = round(self.amount_reserved + self.amount_paid, 2)
        return max(0.0, round(capacity - allocated, 2))


class CheckRead(BaseModel):
    model_config = {"from_attributes": True}
    id: str
    table_session_id: str
    subtotal_amount: float
    service_amount: float
    tip_amount: float
    total_amount: float
    remaining_amount: float
    status: str
    line_items: list[CheckLineItemRead] = []


class SplitClaimRead(BaseModel):
    model_config = {"from_attributes": True}
    id: str
    claim_type: str
    amount: float
    status: str
    reservation_expires_at: datetime


class ClaimsResponse(BaseModel):
    claims: list[SplitClaimRead]
    total_amount: float


class ReserveItemRequest(BaseModel):
    check_line_item_id: str
    quantity: int = 1
    split_denominator: int = 1

    @field_validator("quantity")
    @classmethod
    def validate_quantity(cls, v: int) -> int:
        if v < 1:
            raise ValueError("quantity must be >= 1")
        return v

    @field_validator("split_denominator")
    @classmethod
    def validate_split_denominator(cls, v: int) -> int:
        if v < 1 or v > 20:
            raise ValueError("split_denominator must be between 1 and 20")
        return v


class ReserveItemsRequest(BaseModel):
    customer_session_token: str
    items: list[ReserveItemRequest]


class EqualSplitRequest(BaseModel):
    customer_session_token: str
    participant_count: int


class CustomAmountRequest(BaseModel):
    customer_session_token: str
    amount: float


class PayRemainingRequest(BaseModel):
    customer_session_token: str
