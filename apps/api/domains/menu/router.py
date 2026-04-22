from fastapi import APIRouter, Depends
from sqlalchemy.ext.asyncio import AsyncSession

from core.db import get_db
from core.security import get_current_merchant
from domains.menu.schemas import MenuResponse
from domains.menu.service import MenuService

router = APIRouter(tags=["menu"])


def get_service(db: AsyncSession = Depends(get_db)) -> MenuService:
    return MenuService(db)


@router.get("/public/sessions/{session_id}/menu", response_model=MenuResponse)
async def get_menu(session_id: str, service: MenuService = Depends(get_service)):
    result = await service.get_menu_for_session(session_id)
    return MenuResponse(**result)
