from sqlalchemy.ext.asyncio import AsyncSession

from core.exceptions import NotFoundError, UnauthorizedError
from core.security import create_access_token, hash_password, verify_password
from domains.merchant.models import MerchantAccount
from domains.merchant.repository import MerchantRepository, MerchantVenueAccessRepository
from domains.merchant.schemas import MerchantCreate, MerchantLogin
from domains.session.repository import TableSessionRepository


class MerchantService:
    def __init__(self, db: AsyncSession):
        self.db = db
        self.merchant_repo = MerchantRepository(db)
        self.access_repo = MerchantVenueAccessRepository(db)
        self.session_repo = TableSessionRepository(db)

    async def create_merchant(self, data: MerchantCreate) -> MerchantAccount:
        hashed = hash_password(data.password)
        return await self.merchant_repo.create(
            email=data.email,
            hashed_password=hashed,
            name=data.name,
        )

    async def authenticate(self, data: MerchantLogin) -> dict:
        merchant = await self.merchant_repo.get_by_email(data.email)
        if not merchant or not verify_password(data.password, merchant.hashed_password):
            raise UnauthorizedError("Invalid email or password")

        venue_ids = await self.access_repo.list_venues_for_merchant(merchant.id)
        token = create_access_token({"sub": merchant.id, "email": merchant.email})
        return {
            "access_token": token,
            "token_type": "bearer",
            "merchant": merchant,
            "venue_ids": venue_ids,
        }

    async def get_dashboard_summary(self, venue_id: str) -> dict:
        sessions = await self.session_repo.list_active_for_venue(venue_id)
        return {
            "venue_id": venue_id,
            "active_sessions": len(sessions),
            "sessions": [{"id": s.id, "table_id": s.table_id, "status": s.status} for s in sessions],
        }
