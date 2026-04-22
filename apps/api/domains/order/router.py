from fastapi import APIRouter, Depends
from sqlalchemy.ext.asyncio import AsyncSession

from core.db import get_db
from domains.order.schemas import OrderCreate, OrderRead
from domains.order.service import OrderService

router = APIRouter(tags=["orders"])


def get_service(db: AsyncSession = Depends(get_db)) -> OrderService:
    return OrderService(db)


@router.post("/public/sessions/{session_id}/orders", response_model=OrderRead, status_code=201)
async def create_order(
    session_id: str,
    data: OrderCreate,
    service: OrderService = Depends(get_service),
):
    return await service.create_order(session_id, data)


@router.get("/public/sessions/{session_id}/orders", response_model=list[OrderRead])
async def list_orders(session_id: str, service: OrderService = Depends(get_service)):
    return await service.get_orders_for_session(session_id)
