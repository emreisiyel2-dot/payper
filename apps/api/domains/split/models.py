import uuid
from datetime import datetime, timezone

from decimal import Decimal

from sqlalchemy import Boolean, ForeignKey, Integer, Numeric, String, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from core.db import Base


class Check(Base):
    __tablename__ = "checks"

    id: Mapped[str] = mapped_column(String, primary_key=True, default=lambda: str(uuid.uuid4()))
    table_session_id: Mapped[str] = mapped_column(String, ForeignKey("table_sessions.id"), unique=True)
    pos_check_ref: Mapped[str | None] = mapped_column(String(100), nullable=True)
    subtotal_amount: Mapped[float] = mapped_column(Numeric(10, 2), default=0)
    service_amount: Mapped[float] = mapped_column(Numeric(10, 2), default=0)
    tip_amount: Mapped[float] = mapped_column(Numeric(10, 2), default=0)
    total_amount: Mapped[float] = mapped_column(Numeric(10, 2), default=0)
    remaining_amount: Mapped[float] = mapped_column(Numeric(10, 2), default=0)
    status: Mapped[str] = mapped_column(String(20), default="open")
    synced_at: Mapped[datetime | None] = mapped_column(nullable=True)
    created_at: Mapped[datetime] = mapped_column(default=lambda: datetime.utcnow())
    updated_at: Mapped[datetime] = mapped_column(
        default=lambda: datetime.utcnow(),
        onupdate=lambda: datetime.utcnow(),
    )

    line_items: Mapped[list["CheckLineItem"]] = relationship("CheckLineItem", back_populates="check")


class CheckLineItem(Base):
    __tablename__ = "check_line_items"

    id: Mapped[str] = mapped_column(String, primary_key=True, default=lambda: str(uuid.uuid4()))
    check_id: Mapped[str] = mapped_column(String, ForeignKey("checks.id"), nullable=False)
    pos_line_ref: Mapped[str | None] = mapped_column(String(100), nullable=True)
    source_order_item_id: Mapped[str | None] = mapped_column(String, nullable=True)
    name: Mapped[str] = mapped_column(String(200))
    unit_price: Mapped[float] = mapped_column(Numeric(10, 2))
    quantity_total: Mapped[int] = mapped_column(Integer, default=1)
    quantity_unclaimed: Mapped[int] = mapped_column(Integer, default=1)
    quantity_paid: Mapped[int] = mapped_column(Integer, default=0)
    status: Mapped[str] = mapped_column(String(30), default="open")  # open|reserved|partially_paid|paid|cancelled
    is_shared: Mapped[bool] = mapped_column(Boolean, default=False, server_default="false")
    amount_reserved: Mapped[Decimal] = mapped_column(Numeric(12, 2), default=Decimal("0"), server_default="0")
    amount_paid: Mapped[Decimal] = mapped_column(Numeric(12, 2), default=Decimal("0"), server_default="0")
    metadata_json: Mapped[str | None] = mapped_column(Text, nullable=True)

    check: Mapped[Check] = relationship("Check", back_populates="line_items")
    claims: Mapped[list["SplitClaim"]] = relationship("SplitClaim", back_populates="line_item")


class SplitClaim(Base):
    __tablename__ = "split_claims"

    id: Mapped[str] = mapped_column(String, primary_key=True, default=lambda: str(uuid.uuid4()))
    check_line_item_id: Mapped[str | None] = mapped_column(String, ForeignKey("check_line_items.id"), nullable=True)
    customer_session_id: Mapped[str] = mapped_column(String, ForeignKey("customer_sessions.id"), nullable=False)
    claim_type: Mapped[str] = mapped_column(String(30))  # item|equal_split|custom_amount|remaining_balance
    quantity: Mapped[int | None] = mapped_column(Integer, nullable=True)
    amount: Mapped[float] = mapped_column(Numeric(10, 2))
    status: Mapped[str] = mapped_column(String(30), default="reserved")  # reserved|payment_pending|paid|expired|released|failed
    reservation_expires_at: Mapped[datetime] = mapped_column()
    created_at: Mapped[datetime] = mapped_column(default=lambda: datetime.utcnow())
    updated_at: Mapped[datetime] = mapped_column(
        default=lambda: datetime.utcnow(),
        onupdate=lambda: datetime.utcnow(),
    )

    line_item: Mapped[CheckLineItem | None] = relationship("CheckLineItem", back_populates="claims")
