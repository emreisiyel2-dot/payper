import secrets

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from domains.venue.models import Table, Venue


class VenueRepository:
    def __init__(self, db: AsyncSession):
        self.db = db

    async def create(self, **kwargs) -> Venue:
        venue = Venue(**kwargs)
        self.db.add(venue)
        await self.db.flush()
        return venue

    async def get_by_id(self, venue_id: str) -> Venue | None:
        result = await self.db.execute(select(Venue).where(Venue.id == venue_id))
        return result.scalar_one_or_none()

    async def get_by_slug(self, slug: str) -> Venue | None:
        result = await self.db.execute(select(Venue).where(Venue.slug == slug))
        return result.scalar_one_or_none()

    async def list_all(self) -> list[Venue]:
        result = await self.db.execute(select(Venue))
        return list(result.scalars().all())


class TableRepository:
    def __init__(self, db: AsyncSession):
        self.db = db

    async def create(self, **kwargs) -> Table:
        table = Table(**kwargs)
        self.db.add(table)
        await self.db.flush()
        return table

    async def get_by_id(self, table_id: str) -> Table | None:
        result = await self.db.execute(select(Table).where(Table.id == table_id))
        return result.scalar_one_or_none()

    async def get_by_qr_token(self, qr_token: str) -> Table | None:
        result = await self.db.execute(select(Table).where(Table.qr_token == qr_token))
        return result.scalar_one_or_none()

    async def list_for_venue(self, venue_id: str) -> list[Table]:
        result = await self.db.execute(select(Table).where(Table.venue_id == venue_id))
        return list(result.scalars().all())

    @staticmethod
    def generate_qr_token() -> str:
        return secrets.token_urlsafe(32)
