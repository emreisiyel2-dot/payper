from sqlalchemy import select
from sqlalchemy.orm import selectinload
from sqlalchemy.ext.asyncio import AsyncSession

from core.exceptions import ConflictError, NotFoundError
from domains.menu.models import MenuItem
from domains.order.models import Order
from domains.order.repository import OrderRepository
from domains.order.schemas import OrderCreate
from domains.session.repository import CustomerSessionRepository, TableSessionRepository
from domains.split.models import Check, CheckLineItem
from domains.split.repository import CheckRepository


class OrderService:
    def __init__(self, db: AsyncSession):
        self.db = db
        self.order_repo = OrderRepository(db)
        self.session_repo = TableSessionRepository(db)
        self.customer_repo = CustomerSessionRepository(db)
        self.check_repo = CheckRepository(db)

    async def create_order(self, session_id: str, data: OrderCreate) -> Order:
        table_session = await self.session_repo.get_by_id(session_id)
        if not table_session:
            raise NotFoundError("TableSession")
        if table_session.status != "open":
            raise ConflictError("Session is not open")

        customer_session = await self.customer_repo.get_by_token(data.customer_session_token)
        if not customer_session or customer_session.table_session_id != session_id:
            raise NotFoundError("CustomerSession")

        order = await self.order_repo.create(
            table_session_id=session_id,
            customer_session_id=customer_session.id,
            source="customer_qr",
            status="submitted",
        )

        subtotal = 0.0
        ordered: list[tuple[str, float, int, bool]] = []  # (name, unit_price, quantity, is_shared)

        for item_data in data.items:
            result = await self.db.execute(
                select(MenuItem).where(MenuItem.id == item_data.menu_item_id)
            )
            menu_item = result.scalar_one_or_none()
            if not menu_item:
                raise NotFoundError(f"MenuItem {item_data.menu_item_id}")

            line_total = float(menu_item.price) * item_data.quantity
            subtotal += line_total

            await self.order_repo.add_item(
                order_id=order.id,
                menu_item_id=menu_item.id,
                pos_item_ref=menu_item.pos_item_ref,
                name_snapshot=menu_item.name,
                unit_price_snapshot=float(menu_item.price),
                quantity=item_data.quantity,
                notes=item_data.notes,
            )
            ordered.append((menu_item.name, float(menu_item.price), item_data.quantity, menu_item.is_shared))

        order.subtotal_amount = subtotal

        # Sync to check — create or update
        await self._sync_to_check(session_id, ordered, subtotal)

        # Reload with items eagerly to avoid async lazy-load error during serialization
        result = await self.db.execute(
            select(Order).where(Order.id == order.id).options(selectinload(Order.items))
        )
        return result.scalar_one()

    async def _sync_to_check(
        self,
        session_id: str,
        items: list[tuple[str, float, int, bool]],
        subtotal: float,
    ) -> None:
        check = await self.check_repo.get_by_session_id(session_id)
        if not check:
            check = Check(
                table_session_id=session_id,
                subtotal_amount=subtotal,
                total_amount=subtotal,
                remaining_amount=subtotal,
                status="open",
            )
            self.db.add(check)
            await self.db.flush()
        else:
            check.subtotal_amount = float(check.subtotal_amount) + subtotal
            check.total_amount = float(check.total_amount) + subtotal
            check.remaining_amount = float(check.remaining_amount) + subtotal

        for name, unit_price, quantity, is_shared in items:
            self.db.add(CheckLineItem(
                check_id=check.id,
                name=name,
                unit_price=unit_price,
                quantity_total=quantity,
                quantity_unclaimed=quantity,
                quantity_paid=0,
                is_shared=is_shared,
            ))
        await self.db.flush()

    async def get_orders_for_session(self, session_id: str) -> list[Order]:
        return await self.order_repo.list_for_session(session_id)
