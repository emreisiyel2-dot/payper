from datetime import datetime

from pydantic import BaseModel


class PosIntegrationRead(BaseModel):
    model_config = {"from_attributes": True}
    id: str
    venue_id: str
    provider_name: str
    status: str
    last_sync_at: datetime | None = None


class PosMenuSyncResult(BaseModel):
    categories_synced: int
    items_synced: int


class PosCheckData(BaseModel):
    check_ref: str
    total_amount: float
    remaining_amount: float
    item_count: int
