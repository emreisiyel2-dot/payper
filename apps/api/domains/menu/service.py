from sqlalchemy.ext.asyncio import AsyncSession

from domains.menu.repository import MenuRepository
from domains.session.repository import TableSessionRepository
from core.exceptions import NotFoundError


class MenuService:
    def __init__(self, db: AsyncSession):
        self.db = db
        self.menu_repo = MenuRepository(db)
        self.session_repo = TableSessionRepository(db)

    async def get_menu_for_session(self, session_id: str) -> dict:
        session = await self.session_repo.get_by_id(session_id)
        if not session:
            raise NotFoundError("TableSession")
        categories = await self.menu_repo.get_categories_with_items(session.venue_id)
        return {"venue_id": session.venue_id, "categories": categories}

    async def sync_menu_from_pos_data(self, venue_id: str, pos_menu: dict):
        for i, cat_data in enumerate(pos_menu.get("categories", [])):
            category = await self.menu_repo.upsert_category(
                venue_id=venue_id,
                pos_ref=cat_data["external_id"],
                name=cat_data["name"],
                sort_order=i,
            )
            for item_data in cat_data.get("items", []):
                await self.menu_repo.upsert_item(
                    venue_id=venue_id,
                    category_id=category.id,
                    pos_ref=item_data["external_id"],
                    name=item_data["name"],
                    price=float(item_data["price"]),
                )
