from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from domains.merchant.models import MerchantAccount, MerchantVenueAccess


class MerchantRepository:
    def __init__(self, db: AsyncSession):
        self.db = db

    async def create(self, **kwargs) -> MerchantAccount:
        merchant = MerchantAccount(**kwargs)
        self.db.add(merchant)
        await self.db.flush()
        return merchant

    async def get_by_email(self, email: str) -> MerchantAccount | None:
        result = await self.db.execute(
            select(MerchantAccount).where(MerchantAccount.email == email)
        )
        return result.scalar_one_or_none()

    async def get_by_id(self, merchant_id: str) -> MerchantAccount | None:
        result = await self.db.execute(
            select(MerchantAccount).where(MerchantAccount.id == merchant_id)
        )
        return result.scalar_one_or_none()


class MerchantVenueAccessRepository:
    def __init__(self, db: AsyncSession):
        self.db = db

    async def has_access(self, merchant_id: str, venue_id: str) -> bool:
        result = await self.db.execute(
            select(MerchantVenueAccess).where(
                MerchantVenueAccess.merchant_id == merchant_id,
                MerchantVenueAccess.venue_id == venue_id,
            )
        )
        return result.scalar_one_or_none() is not None

    async def grant(self, merchant_id: str, venue_id: str) -> MerchantVenueAccess:
        access = MerchantVenueAccess(merchant_id=merchant_id, venue_id=venue_id)
        self.db.add(access)
        await self.db.flush()
        return access

    async def list_venues_for_merchant(self, merchant_id: str) -> list[str]:
        result = await self.db.execute(
            select(MerchantVenueAccess.venue_id).where(
                MerchantVenueAccess.merchant_id == merchant_id,
            )
        )
        return [row[0] for row in result.all()]
