from pydantic import BaseModel


class OrderItemCreate(BaseModel):
    menu_item_id: str
    quantity: int = 1
    notes: str | None = None


class OrderCreate(BaseModel):
    customer_session_token: str
    items: list[OrderItemCreate]


class OrderItemRead(BaseModel):
    model_config = {"from_attributes": True}
    id: str
    name_snapshot: str
    unit_price_snapshot: float
    quantity: int
    notes: str | None = None
    status: str


class OrderRead(BaseModel):
    model_config = {"from_attributes": True}
    id: str
    table_session_id: str
    customer_session_id: str
    source: str
    status: str
    subtotal_amount: float
    items: list[OrderItemRead] = []
