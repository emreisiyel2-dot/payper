from datetime import datetime

from pydantic import BaseModel


class TableSessionRead(BaseModel):
    model_config = {"from_attributes": True}
    id: str
    venue_id: str
    table_id: str
    status: str
    opened_at: datetime
    pos_check_ref: str | None = None


class CustomerSessionCreate(BaseModel):
    display_name: str | None = None


class CustomerSessionRead(BaseModel):
    model_config = {"from_attributes": True}
    id: str
    table_session_id: str
    anonymous_token: str
    display_name: str | None = None
    status: str


class QRScanResponse(BaseModel):
    table_session: TableSessionRead
    customer_session: CustomerSessionRead
    venue_name: str
    table_name: str
