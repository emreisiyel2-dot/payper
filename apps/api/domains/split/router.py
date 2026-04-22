from fastapi import APIRouter, Depends
from sqlalchemy.ext.asyncio import AsyncSession

from core.db import get_db
from domains.split.schemas import (
    CheckRead,
    ClaimsResponse,
    CustomAmountRequest,
    EqualSplitRequest,
    PayRemainingRequest,
    ReserveItemsRequest,
    SplitClaimRead,
)
from domains.split.service import SplitService

router = APIRouter(tags=["split"])


def get_service(db: AsyncSession = Depends(get_db)) -> SplitService:
    return SplitService(db)


@router.get("/public/sessions/{session_id}/check", response_model=CheckRead)
async def get_check(session_id: str, service: SplitService = Depends(get_service)):
    return await service.get_check_with_status(session_id)


@router.post("/public/sessions/{session_id}/claims/reserve", response_model=ClaimsResponse)
async def reserve_items(
    session_id: str,
    data: ReserveItemsRequest,
    service: SplitService = Depends(get_service),
):
    claims = await service.reserve_items(session_id, data)
    total = sum(c.amount for c in claims)
    return ClaimsResponse(claims=claims, total_amount=float(total))


@router.post("/public/sessions/{session_id}/claims/equal-split", response_model=ClaimsResponse)
async def equal_split(
    session_id: str,
    data: EqualSplitRequest,
    service: SplitService = Depends(get_service),
):
    claims = await service.reserve_equal_split(session_id, data)
    total = sum(c.amount for c in claims)
    return ClaimsResponse(claims=claims, total_amount=float(total))


@router.post("/public/sessions/{session_id}/claims/custom-amount", response_model=ClaimsResponse)
async def custom_amount(
    session_id: str,
    data: CustomAmountRequest,
    service: SplitService = Depends(get_service),
):
    claims = await service.reserve_custom_amount(session_id, data)
    total = sum(c.amount for c in claims)
    return ClaimsResponse(claims=claims, total_amount=float(total))


@router.post("/public/sessions/{session_id}/claims/pay-remaining", response_model=ClaimsResponse)
async def pay_remaining(
    session_id: str,
    data: PayRemainingRequest,
    service: SplitService = Depends(get_service),
):
    claims = await service.reserve_remaining_balance(session_id, data)
    total = sum(c.amount for c in claims)
    return ClaimsResponse(claims=claims, total_amount=float(total))


@router.delete("/public/claims/{claim_id}", status_code=204)
async def release_claim(claim_id: str, service: SplitService = Depends(get_service)):
    await service.release_claim(claim_id)
