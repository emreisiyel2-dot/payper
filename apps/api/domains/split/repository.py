from datetime import datetime, timezone

from sqlalchemy import select, update
from sqlalchemy.orm import selectinload
from sqlalchemy.ext.asyncio import AsyncSession

from domains.split.models import Check, CheckLineItem, SplitClaim


class CheckRepository:
    def __init__(self, db: AsyncSession):
        self.db = db

    async def get_by_session_id(self, table_session_id: str) -> Check | None:
        result = await self.db.execute(
            select(Check)
            .where(Check.table_session_id == table_session_id)
            .options(selectinload(Check.line_items))
        )
        return result.scalar_one_or_none()

    async def create(self, **kwargs) -> Check:
        check = Check(**kwargs)
        self.db.add(check)
        await self.db.flush()
        return check

    async def update_remaining(self, check_id: str, remaining_amount: float):
        await self.db.execute(
            update(Check)
            .where(Check.id == check_id)
            .values(remaining_amount=remaining_amount, updated_at=datetime.utcnow())
        )


class CheckLineItemRepository:
    def __init__(self, db: AsyncSession):
        self.db = db

    async def get_by_id_with_lock(self, line_item_id: str) -> CheckLineItem | None:
        result = await self.db.execute(
            select(CheckLineItem)
            .where(CheckLineItem.id == line_item_id)
            .with_for_update()
        )
        return result.scalar_one_or_none()

    async def get_many_with_lock(self, line_item_ids: list[str]) -> list[CheckLineItem]:
        result = await self.db.execute(
            select(CheckLineItem)
            .where(CheckLineItem.id.in_(line_item_ids))
            .with_for_update()
        )
        return list(result.scalars().all())

    async def create(self, **kwargs) -> CheckLineItem:
        item = CheckLineItem(**kwargs)
        self.db.add(item)
        await self.db.flush()
        return item

    async def update_status(self, line_item_id: str, status: str, quantity_unclaimed: int):
        await self.db.execute(
            update(CheckLineItem)
            .where(CheckLineItem.id == line_item_id)
            .values(status=status, quantity_unclaimed=quantity_unclaimed)
        )


class SplitClaimRepository:
    def __init__(self, db: AsyncSession):
        self.db = db

    async def create(self, **kwargs) -> SplitClaim:
        claim = SplitClaim(**kwargs)
        self.db.add(claim)
        await self.db.flush()
        return claim

    async def get_by_id(self, claim_id: str) -> SplitClaim | None:
        result = await self.db.execute(select(SplitClaim).where(SplitClaim.id == claim_id))
        return result.scalar_one_or_none()

    async def get_active_for_customer(self, customer_session_id: str) -> list[SplitClaim]:
        result = await self.db.execute(
            select(SplitClaim).where(
                SplitClaim.customer_session_id == customer_session_id,
                SplitClaim.status == "reserved",
            )
        )
        return list(result.scalars().all())

    async def get_by_ids(self, claim_ids: list[str]) -> list[SplitClaim]:
        result = await self.db.execute(
            select(SplitClaim).where(SplitClaim.id.in_(claim_ids))
        )
        return list(result.scalars().all())

    async def mark_expired(self) -> int:
        now = datetime.utcnow()
        result = await self.db.execute(
            update(SplitClaim)
            .where(SplitClaim.status == "reserved", SplitClaim.reservation_expires_at < now)
            .values(status="expired", updated_at=now)
        )
        return result.rowcount

    async def update_status(self, claim_id: str, status: str):
        await self.db.execute(
            update(SplitClaim)
            .where(SplitClaim.id == claim_id)
            .values(status=status, updated_at=datetime.utcnow())
        )
