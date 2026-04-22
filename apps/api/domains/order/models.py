import uuid
from datetime import datetime, timezone

from sqlalchemy import ForeignKey, Integer, Numeric, String, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from core.db import Base


class Order(Base):
    __tablename__ = "orders"

    id: Mapped[str] = mapped_column(String, primary_key=True, default=lambda: str(uuid.uuid4()))
    table_session_id: Mapped[str] = mapped_column(String, ForeignKey("table_sessions.id"), nullable=False)
    customer_session_id: Mapped[str] = mapped_column(String, ForeignKey("customer_sessions.id"), nullable=False)
    source: Mapped[str] = mapped_column(String(30), default="customer_qr")  # customer_qr | staff_pos
    status: Mapped[str] = mapped_column(String(30), default="draft")  # draft|submitted|accepted|rejected|cancelled
    pos_order_ref: Mapped[str | None] = mapped_column(String(100), nullable=True)
    subtotal_amount: Mapped[float] = mapped_column(Numeric(10, 2), default=0)
    created_at: Mapped[datetime] = mapped_column(default=lambda: datetime.utcnow())
    updated_at: Mapped[datetime] = mapped_column(
        default=lambda: datetime.utcnow(),
        onupdate=lambda: datetime.utcnow(),
    )

    items: Mapped[list["OrderItem"]] = relationship("OrderItem", back_populates="order")


class OrderItem(Base):
    __tablename__ = "order_items"

    id: Mapped[str] = mapped_column(String, primary_key=True, default=lambda: str(uuid.uuid4()))
    order_id: Mapped[str] = mapped_column(String, ForeignKey("orders.id"), nullable=False)
    menu_item_id: Mapped[str | None] = mapped_column(String, ForeignKey("menu_items.id"), nullable=True)
    pos_item_ref: Mapped[str | None] = mapped_column(String(100), nullable=True)
    name_snapshot: Mapped[str] = mapped_column(String(200))
    unit_price_snapshot: Mapped[float] = mapped_column(Numeric(10, 2))
    quantity: Mapped[int] = mapped_column(Integer, default=1)
    notes: Mapped[str | None] = mapped_column(Text, nullable=True)
    status: Mapped[str] = mapped_column(String(30), default="pending")

    order: Mapped[Order] = relationship("Order", back_populates="items")
