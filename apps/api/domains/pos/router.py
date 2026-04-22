from fastapi import APIRouter, Depends
from sqlalchemy.ext.asyncio import AsyncSession

from core.db import get_db
from domains.pos.schemas import PosMenuSyncResult
from domains.pos.service import PosService

router = APIRouter(tags=["pos"])


def get_service(db: AsyncSession = Depends(get_db)) -> PosService:
    return PosService(db)


@router.post("/internal/pos/{provider}/sync/menu/{venue_id}", response_model=PosMenuSyncResult)
async def sync_menu(venue_id: str, provider: str, service: PosService = Depends(get_service)):
    return await service.sync_menu_for_venue(venue_id)


@router.post("/internal/pos/{provider}/sync/check/{session_id}")
async def sync_check(session_id: str, provider: str, service: PosService = Depends(get_service)):
    check = await service.sync_check_for_session(session_id)
    return {"check_id": check.id, "remaining_amount": float(check.remaining_amount)}
