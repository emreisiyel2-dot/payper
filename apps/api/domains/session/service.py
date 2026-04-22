from sqlalchemy.ext.asyncio import AsyncSession

from core.exceptions import ConflictError, NotFoundError
from domains.session.models import CustomerSession, TableSession
from domains.session.repository import CustomerSessionRepository, TableSessionRepository
from domains.venue.repository import TableRepository, VenueRepository


class SessionService:
    def __init__(self, db: AsyncSession):
        self.db = db
        self.table_session_repo = TableSessionRepository(db)
        self.customer_session_repo = CustomerSessionRepository(db)
        self.table_repo = TableRepository(db)
        self.venue_repo = VenueRepository(db)

    async def get_or_create_table_session(self, table_id: str, venue_id: str) -> TableSession:
        existing = await self.table_session_repo.get_active_for_table(table_id)
        if existing:
            return existing
        return await self.table_session_repo.create(table_id=table_id, venue_id=venue_id)

    async def create_customer_session(
        self, table_session_id: str, display_name: str | None = None
    ) -> CustomerSession:
        return await self.customer_session_repo.create(
            table_session_id=table_session_id,
            display_name=display_name,
        )

    async def get_session_by_qr(self, venue_slug: str, qr_token: str) -> dict:
        venue = await self.venue_repo.get_by_slug(venue_slug)
        if not venue:
            raise NotFoundError("Venue")

        table = await self.table_repo.get_by_qr_token(qr_token)
        if not table or table.venue_id != venue.id or not table.active:
            raise NotFoundError("Table")

        table_session = await self.get_or_create_table_session(table.id, venue.id)
        customer_session = await self.create_customer_session(table_session.id)

        return {
            "table_session": table_session,
            "customer_session": customer_session,
            "venue_name": venue.name,
            "table_name": table.name,
        }

    async def get_table_session(self, session_id: str) -> TableSession:
        session = await self.table_session_repo.get_by_id(session_id)
        if not session:
            raise NotFoundError("TableSession")
        return session
