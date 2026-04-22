from fastapi import APIRouter, Depends
from sqlalchemy.ext.asyncio import AsyncSession

from core.db import get_db
from core.security import get_current_merchant
from domains.session.schemas import QRScanResponse, TableSessionRead
from domains.session.service import SessionService

router = APIRouter(tags=["sessions"])


def get_service(db: AsyncSession = Depends(get_db)) -> SessionService:
    return SessionService(db)


@router.get("/public/venues/{venue_slug}/tables/{qr_token}", response_model=QRScanResponse)
async def scan_qr(
    venue_slug: str,
    qr_token: str,
    service: SessionService = Depends(get_service),
):
    result = await service.get_session_by_qr(venue_slug, qr_token)
    return QRScanResponse(**result)


@router.get("/admin/table-sessions/{session_id}", response_model=TableSessionRead)
async def get_table_session(
    session_id: str,
    service: SessionService = Depends(get_service),
    _=Depends(get_current_merchant),
):
    return await service.get_table_session(session_id)
