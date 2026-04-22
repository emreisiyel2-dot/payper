from decimal import Decimal
from datetime import datetime, timedelta, timezone

from sqlalchemy.ext.asyncio import AsyncSession

from core.config import settings
from core.exceptions import AllocationExceededError, ClaimConflictError, NotFoundError
from domains.session.repository import CustomerSessionRepository, TableSessionRepository
from domains.split import engine
from domains.split.models import SplitClaim
from domains.split.repository import CheckLineItemRepository, CheckRepository, SplitClaimRepository
from domains.split.schemas import (
    CustomAmountRequest,
    EqualSplitRequest,
    PayRemainingRequest,
    ReserveItemsRequest,
)


def _expiry() -> datetime:
    return datetime.utcnow() + timedelta(seconds=settings.CLAIM_RESERVATION_TTL_SECONDS)


def _d(v) -> Decimal:
    return Decimal(str(v))


class SplitService:
    def __init__(self, db: AsyncSession):
        self.db = db
        self.check_repo = CheckRepository(db)
        self.line_repo = CheckLineItemRepository(db)
        self.claim_repo = SplitClaimRepository(db)
        self.session_repo = TableSessionRepository(db)
        self.customer_repo = CustomerSessionRepository(db)

    async def _resolve_customer(self, token: str, session_id: str) -> str:
        cs = await self.customer_repo.get_by_token(token)
        if not cs or cs.table_session_id != session_id:
            raise NotFoundError("CustomerSession")
        return cs.id

    async def get_check_with_status(self, session_id: str) -> dict:
        check = await self.check_repo.get_by_session_id(session_id)
        if not check:
            raise NotFoundError("Check")
        return check

    async def reserve_items(self, session_id: str, data: ReserveItemsRequest) -> list[SplitClaim]:
        customer_session_id = await self._resolve_customer(data.customer_session_token, session_id)
        check = await self.check_repo.get_by_session_id(session_id)
        if not check:
            raise NotFoundError("Check")

        item_ids = [i.check_line_item_id for i in data.items]
        line_items = await self.line_repo.get_many_with_lock(item_ids)
        line_map = {li.id: li for li in line_items}

        claims: list[SplitClaim] = []
        for req in data.items:
            li = line_map.get(req.check_line_item_id)
            if not li:
                raise NotFoundError(f"CheckLineItem {req.check_line_item_id}")

            if li.is_shared:
                claim_amount = engine.calculate_shared_item_claim(float(li.unit_price), req.split_denominator)
                if not engine.validate_shared_allocation(
                    float(li.unit_price),
                    li.quantity_total,
                    _d(li.amount_reserved),
                    _d(li.amount_paid),
                    claim_amount,
                ):
                    raise AllocationExceededError()

                li.amount_reserved = _d(li.amount_reserved) + claim_amount
                remaining = engine.remaining_allocatable(
                    float(li.unit_price), li.quantity_total,
                    _d(li.amount_reserved), _d(li.amount_paid),
                )
                li.status = "reserved" if remaining == Decimal("0") else "partially_paid"

                claim = await self.claim_repo.create(
                    check_line_item_id=li.id,
                    customer_session_id=customer_session_id,
                    claim_type="item",
                    quantity=None,
                    amount=float(claim_amount),
                    status="reserved",
                    reservation_expires_at=_expiry(),
                )
            else:
                denom = max(1, req.split_denominator)
                if not engine.validate_claim_availability(li.quantity_unclaimed, req.quantity):
                    raise ClaimConflictError()

                amount = engine.calculate_item_claim(float(li.unit_price), req.quantity) / _d(denom)
                amount = amount.quantize(Decimal("0.01"))
                li.quantity_unclaimed -= req.quantity
                li.status = "reserved" if li.quantity_unclaimed == 0 else "partially_paid"

                claim = await self.claim_repo.create(
                    check_line_item_id=li.id,
                    customer_session_id=customer_session_id,
                    claim_type="item",
                    quantity=req.quantity,
                    amount=float(amount),
                    status="reserved",
                    reservation_expires_at=_expiry(),
                )

            claims.append(claim)

        return claims

    async def reserve_equal_split(self, session_id: str, data: EqualSplitRequest) -> list[SplitClaim]:
        customer_session_id = await self._resolve_customer(data.customer_session_token, session_id)
        check = await self.check_repo.get_by_session_id(session_id)
        if not check:
            raise NotFoundError("Check")

        share = engine.calculate_equal_split(float(check.remaining_amount), data.participant_count)
        claim = await self.claim_repo.create(
            check_line_item_id=None,
            customer_session_id=customer_session_id,
            claim_type="equal_split",
            amount=float(share),
            status="reserved",
            reservation_expires_at=_expiry(),
        )
        return [claim]

    async def reserve_custom_amount(self, session_id: str, data: CustomAmountRequest) -> list[SplitClaim]:
        customer_session_id = await self._resolve_customer(data.customer_session_token, session_id)
        check = await self.check_repo.get_by_session_id(session_id)
        if not check:
            raise NotFoundError("Check")

        amount = engine.calculate_custom_amount(data.amount, float(check.remaining_amount))
        claim = await self.claim_repo.create(
            check_line_item_id=None,
            customer_session_id=customer_session_id,
            claim_type="custom_amount",
            amount=float(amount),
            status="reserved",
            reservation_expires_at=_expiry(),
        )
        return [claim]

    async def reserve_remaining_balance(self, session_id: str, data: PayRemainingRequest) -> list[SplitClaim]:
        customer_session_id = await self._resolve_customer(data.customer_session_token, session_id)
        check = await self.check_repo.get_by_session_id(session_id)
        if not check:
            raise NotFoundError("Check")

        remaining = engine.calculate_remaining_balance(
            float(check.total_amount), float(check.total_amount) - float(check.remaining_amount)
        )
        claim = await self.claim_repo.create(
            check_line_item_id=None,
            customer_session_id=customer_session_id,
            claim_type="remaining_balance",
            amount=float(remaining),
            status="reserved",
            reservation_expires_at=_expiry(),
        )
        return [claim]

    async def release_claim(self, claim_id: str):
        claim = await self.claim_repo.get_by_id(claim_id)
        if not claim or claim.status not in ("reserved",):
            return
        await self.claim_repo.update_status(claim_id, "released")
        if not claim.check_line_item_id:
            return
        li = await self.line_repo.get_by_id_with_lock(claim.check_line_item_id)
        if not li:
            return
        if li.is_shared:
            released = _d(claim.amount)
            li.amount_reserved = max(Decimal("0"), _d(li.amount_reserved) - released)
            total_allocated = _d(li.amount_reserved) + _d(li.amount_paid)
            if total_allocated == Decimal("0"):
                li.status = "open"
            else:
                li.status = "partially_paid"
        elif claim.quantity:
            li.quantity_unclaimed += claim.quantity
            li.status = "open" if li.quantity_unclaimed == li.quantity_total else "partially_paid"

    async def confirm_claims_paid(self, claim_ids: list[str], check_id: str):
        claims = await self.claim_repo.get_by_ids(claim_ids)
        total_paid = sum(float(c.amount) for c in claims)
        for c in claims:
            await self.claim_repo.update_status(c.id, "paid")
            if not c.check_line_item_id:
                continue
            li = await self.line_repo.get_by_id_with_lock(c.check_line_item_id)
            if not li:
                continue
            if li.is_shared:
                claim_amt = _d(c.amount)
                li.amount_reserved = max(Decimal("0"), _d(li.amount_reserved) - claim_amt)
                li.amount_paid = _d(li.amount_paid) + claim_amt
                capacity = _d(li.unit_price) * li.quantity_total
                if _d(li.amount_paid) >= capacity:
                    li.status = "paid"
            elif c.quantity:
                li.quantity_paid += c.quantity
                if li.quantity_paid >= li.quantity_total:
                    li.status = "paid"

        check = await self.check_repo.get_by_session_id(
            (await self.db.execute(
                __import__("sqlalchemy").select(
                    __import__("domains.split.models", fromlist=["Check"]).Check.table_session_id
                ).where(__import__("domains.split.models", fromlist=["Check"]).Check.id == check_id)
            )).scalar_one()
        )
        if check:
            new_remaining = max(0.0, float(check.remaining_amount) - total_paid)
            await self.check_repo.update_remaining(check.id, new_remaining)
