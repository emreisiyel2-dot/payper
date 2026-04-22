from sqlalchemy.ext.asyncio import AsyncSession

from core.exceptions import ConflictError, NotFoundError
from domains.merchant.repository import MerchantVenueAccessRepository
from domains.venue.models import Table, Venue
from domains.venue.repository import TableRepository, VenueRepository
from domains.venue.schemas import TableCreate, VenueCreate


class VenueService:
    def __init__(self, db: AsyncSession):
        self.venue_repo = VenueRepository(db)
        self.table_repo = TableRepository(db)
        self.access_repo = MerchantVenueAccessRepository(db)

    async def create_venue(self, data: VenueCreate, merchant_id: str | None = None) -> Venue:
        existing = await self.venue_repo.get_by_slug(data.slug)
        if existing:
            raise ConflictError(f"Venue with slug '{data.slug}' already exists")
        venue = await self.venue_repo.create(**data.model_dump())
        if merchant_id:
            await self.access_repo.grant(merchant_id, venue.id)
        return venue

    async def get_venue_by_id(self, venue_id: str) -> Venue:
        venue = await self.venue_repo.get_by_id(venue_id)
        if not venue:
            raise NotFoundError("Venue")
        return venue

    async def get_venue_by_slug(self, slug: str) -> Venue:
        venue = await self.venue_repo.get_by_slug(slug)
        if not venue:
            raise NotFoundError("Venue")
        return venue

    async def create_table(self, venue_id: str, data: TableCreate) -> Table:
        venue = await self.venue_repo.get_by_id(venue_id)
        if not venue:
            raise NotFoundError("Venue")
        qr_token = TableRepository.generate_qr_token()
        return await self.table_repo.create(venue_id=venue_id, qr_token=qr_token, **data.model_dump())

    async def get_tables_for_venue(self, venue_id: str) -> list[Table]:
        return await self.table_repo.list_for_venue(venue_id)

    async def get_table_by_qr_token(self, qr_token: str) -> Table:
        table = await self.table_repo.get_by_qr_token(qr_token)
        if not table:
            raise NotFoundError("Table")
        return table
