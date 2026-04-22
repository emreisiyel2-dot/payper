from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from domains.pos.models import PosIntegration


class PosIntegrationRepository:
    def __init__(self, db: AsyncSession):
        self.db = db

    async def get_for_venue(self, venue_id: str) -> PosIntegration | None:
        result = await self.db.execute(
            select(PosIntegration).where(PosIntegration.venue_id == venue_id)
        )
        return result.scalar_one_or_none()

    async def create(self, **kwargs) -> PosIntegration:
        integration = PosIntegration(**kwargs)
        self.db.add(integration)
        await self.db.flush()
        return integration
