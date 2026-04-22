from fastapi import APIRouter, Depends
from sqlalchemy.ext.asyncio import AsyncSession

from core.db import get_db
from core.security import require_venue_access
from domains.merchant.schemas import MerchantLogin, TokenResponse
from domains.merchant.service import MerchantService

router = APIRouter(tags=["merchant"])


def get_service(db: AsyncSession = Depends(get_db)) -> MerchantService:
    return MerchantService(db)


@router.post("/admin/auth/login", response_model=TokenResponse)
async def login(data: MerchantLogin, service: MerchantService = Depends(get_service)):
    return await service.authenticate(data)


@router.get("/admin/venues/{venue_id}/dashboard")
async def get_dashboard(
    venue_id: str,
    service: MerchantService = Depends(get_service),
    _=Depends(require_venue_access()),
):
    return await service.get_dashboard_summary(venue_id)
