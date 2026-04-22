from sqlalchemy import select
from sqlalchemy.orm import selectinload
from sqlalchemy.ext.asyncio import AsyncSession

from domains.menu.models import MenuCategory, MenuItem


class MenuRepository:
    def __init__(self, db: AsyncSession):
        self.db = db

    async def get_categories_with_items(self, venue_id: str) -> list[MenuCategory]:
        result = await self.db.execute(
            select(MenuCategory)
            .where(MenuCategory.venue_id == venue_id, MenuCategory.active == True)
            .options(selectinload(MenuCategory.items))
            .order_by(MenuCategory.sort_order)
        )
        return list(result.scalars().all())

    async def get_category_by_pos_ref(self, venue_id: str, pos_ref: str) -> MenuCategory | None:
        result = await self.db.execute(
            select(MenuCategory).where(
                MenuCategory.venue_id == venue_id,
                MenuCategory.pos_category_ref == pos_ref,
            )
        )
        return result.scalar_one_or_none()

    async def get_item_by_pos_ref(self, venue_id: str, pos_ref: str) -> MenuItem | None:
        result = await self.db.execute(
            select(MenuItem).where(
                MenuItem.venue_id == venue_id,
                MenuItem.pos_item_ref == pos_ref,
            )
        )
        return result.scalar_one_or_none()

    async def upsert_category(self, venue_id: str, pos_ref: str, name: str, sort_order: int) -> MenuCategory:
        cat = await self.get_category_by_pos_ref(venue_id, pos_ref)
        if cat:
            cat.name = name
            cat.sort_order = sort_order
        else:
            cat = MenuCategory(venue_id=venue_id, pos_category_ref=pos_ref, name=name, sort_order=sort_order)
            self.db.add(cat)
        await self.db.flush()
        return cat

    async def upsert_item(self, venue_id: str, category_id: str, pos_ref: str, name: str, price: float) -> MenuItem:
        item = await self.get_item_by_pos_ref(venue_id, pos_ref)
        if item:
            item.name = name
            item.price = price
            item.category_id = category_id
        else:
            item = MenuItem(
                venue_id=venue_id,
                category_id=category_id,
                pos_item_ref=pos_ref,
                name=name,
                price=price,
            )
            self.db.add(item)
        await self.db.flush()
        return item
