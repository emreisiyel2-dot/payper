from datetime import datetime, timezone

from sqlalchemy.ext.asyncio import AsyncSession

from core.config import settings
from core.exceptions import NotFoundError
from core.websocket import manager
from domains.menu.service import MenuService
from domains.pos.adapters.base import PosAdapter
from domains.pos.repository import PosIntegrationRepository
from domains.session.repository import TableSessionRepository
from domains.split.models import Check, CheckLineItem
from domains.split.repository import CheckRepository


def get_pos_adapter() -> PosAdapter:
    if settings.POS_PROVIDER == "mock":
        from domains.pos.adapters.mock import MockPosAdapter
        return MockPosAdapter()
    raise ValueError(f"Unknown POS provider: {settings.POS_PROVIDER}")


class PosService:
    def __init__(self, db: AsyncSession):
        self.db = db
        self.session_repo = TableSessionRepository(db)
        self.check_repo = CheckRepository(db)
        self.integration_repo = PosIntegrationRepository(db)
        self.adapter = get_pos_adapter()

    async def sync_menu_for_venue(self, venue_id: str) -> dict:
        pos_menu = await self.adapter.fetch_menu(venue_id)
        menu_service = MenuService(self.db)
        await menu_service.sync_menu_from_pos_data(venue_id, pos_menu)
        categories = pos_menu.get("categories", [])
        items = sum(len(c.get("items", [])) for c in categories)
        return {"categories_synced": len(categories), "items_synced": items}

    async def sync_check_for_session(self, table_session_id: str) -> Check:
        session = await self.session_repo.get_by_id(table_session_id)
        if not session:
            raise NotFoundError("TableSession")

        table_ref = session.pos_check_ref or table_session_id
        pos_check = await self.adapter.fetch_active_check(table_ref)

        check = await self.check_repo.get_by_session_id(table_session_id)
        if not check:
            check = Check(
                table_session_id=table_session_id,
                pos_check_ref=pos_check["check_ref"],
                subtotal_amount=pos_check["subtotal_amount"],
                total_amount=pos_check["total_amount"],
                remaining_amount=pos_check["remaining_amount"],
                synced_at=datetime.now(timezone.utc),
            )
            self.db.add(check)
            await self.db.flush()

            for item_data in pos_check.get("items", []):
                line = CheckLineItem(
                    check_id=check.id,
                    pos_line_ref=item_data["line_ref"],
                    name=item_data["name"],
                    unit_price=item_data["unit_price"],
                    quantity_total=item_data["quantity_total"],
                    quantity_unclaimed=item_data["quantity_unclaimed"],
                    quantity_paid=item_data["quantity_paid"],
                    status=item_data["status"],
                )
                self.db.add(line)
        else:
            check.subtotal_amount = pos_check["subtotal_amount"]
            check.total_amount = pos_check["total_amount"]
            check.remaining_amount = pos_check["remaining_amount"]
            check.synced_at = datetime.now(timezone.utc)

        await self.db.flush()

        await manager.broadcast_to_session(
            table_session_id,
            "check.updated",
            {
                "remaining_amount": float(pos_check["remaining_amount"]),
                "total_amount": float(pos_check["total_amount"]),
            },
        )
        return check
