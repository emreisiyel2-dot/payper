from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from domains.session.models import CustomerSession, TableSession


class TableSessionRepository:
    def __init__(self, db: AsyncSession):
        self.db = db

    async def create(self, **kwargs) -> TableSession:
        session = TableSession(**kwargs)
        self.db.add(session)
        await self.db.flush()
        return session

    async def get_by_id(self, session_id: str) -> TableSession | None:
        result = await self.db.execute(
            select(TableSession).where(TableSession.id == session_id)
        )
        return result.scalar_one_or_none()

    async def get_active_for_table(self, table_id: str) -> TableSession | None:
        result = await self.db.execute(
            select(TableSession).where(
                TableSession.table_id == table_id,
                TableSession.status == "open",
            )
        )
        return result.scalar_one_or_none()

    async def list_active_for_venue(self, venue_id: str) -> list[TableSession]:
        result = await self.db.execute(
            select(TableSession).where(
                TableSession.venue_id == venue_id,
                TableSession.status == "open",
            )
        )
        return list(result.scalars().all())


class CustomerSessionRepository:
    def __init__(self, db: AsyncSession):
        self.db = db

    async def create(self, **kwargs) -> CustomerSession:
        cs = CustomerSession(**kwargs)
        self.db.add(cs)
        await self.db.flush()
        return cs

    async def get_by_id(self, customer_session_id: str) -> CustomerSession | None:
        result = await self.db.execute(
            select(CustomerSession).where(CustomerSession.id == customer_session_id)
        )
        return result.scalar_one_or_none()

    async def get_by_token(self, token: str) -> CustomerSession | None:
        result = await self.db.execute(
            select(CustomerSession).where(CustomerSession.anonymous_token == token)
        )
        return result.scalar_one_or_none()
