from pydantic import BaseModel


class MenuItemRead(BaseModel):
    model_config = {"from_attributes": True}
    id: str
    name: str
    description: str | None = None
    price: float
    currency: str
    image_url: str | None = None
    active: bool


class MenuCategoryRead(BaseModel):
    model_config = {"from_attributes": True}
    id: str
    name: str
    sort_order: int
    items: list[MenuItemRead] = []


class MenuResponse(BaseModel):
    venue_id: str
    categories: list[MenuCategoryRead]
