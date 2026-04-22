from pydantic import BaseModel


class VenueCreate(BaseModel):
    name: str
    slug: str
    currency: str = "TRY"
    timezone: str = "Europe/Istanbul"


class VenueRead(BaseModel):
    model_config = {"from_attributes": True}
    id: str
    name: str
    slug: str
    currency: str
    timezone: str
    status: str


class TableCreate(BaseModel):
    name: str
    pos_table_ref: str | None = None


class TableRead(BaseModel):
    model_config = {"from_attributes": True}
    id: str
    venue_id: str
    name: str
    qr_token: str
    active: bool
    pos_table_ref: str | None = None


class TableWithQR(TableRead):
    qr_url: str | None = None
