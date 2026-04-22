import secrets
import uuid
from datetime import datetime, timezone

from sqlalchemy import ForeignKey, String
from sqlalchemy.orm import Mapped, mapped_column, relationship

from core.db import Base


class TableSession(Base):
    __tablename__ = "table_sessions"

    id: Mapped[str] = mapped_column(String, primary_key=True, default=lambda: str(uuid.uuid4()))
    venue_id: Mapped[str] = mapped_column(String, ForeignKey("venues.id"), nullable=False)
    table_id: Mapped[str] = mapped_column(String, ForeignKey("tables.id"), nullable=False)
    pos_check_ref: Mapped[str | None] = mapped_column(String(100), nullable=True)
    status: Mapped[str] = mapped_column(String(20), default="open")  # open | closing | closed
    opened_at: Mapped[datetime] = mapped_column(default=lambda: datetime.utcnow())
    closed_at: Mapped[datetime | None] = mapped_column(nullable=True)
    created_at: Mapped[datetime] = mapped_column(default=lambda: datetime.utcnow())
    updated_at: Mapped[datetime] = mapped_column(
        default=lambda: datetime.utcnow(),
        onupdate=lambda: datetime.utcnow(),
    )

    customer_sessions: Mapped[list["CustomerSession"]] = relationship(
        "CustomerSession", back_populates="table_session"
    )


class CustomerSession(Base):
    __tablename__ = "customer_sessions"

    id: Mapped[str] = mapped_column(String, primary_key=True, default=lambda: str(uuid.uuid4()))
    table_session_id: Mapped[str] = mapped_column(
        String, ForeignKey("table_sessions.id"), nullable=False
    )
    anonymous_token: Mapped[str] = mapped_column(
        String(64), unique=True, index=True, default=lambda: secrets.token_urlsafe(32)
    )
    display_name: Mapped[str | None] = mapped_column(String(100), nullable=True)
    status: Mapped[str] = mapped_column(String(20), default="active")
    last_seen_at: Mapped[datetime] = mapped_column(default=lambda: datetime.utcnow())
    created_at: Mapped[datetime] = mapped_column(default=lambda: datetime.utcnow())

    table_session: Mapped[TableSession] = relationship(
        "TableSession", back_populates="customer_sessions"
    )
