import json
from datetime import datetime, timezone

from sqlalchemy import select, update
from sqlalchemy.ext.asyncio import AsyncSession

from domains.payment.models import (
    Payment,
    PaymentIntent,
    PaymentIntentClaim,
    VenuePaymentAccount,
    WebhookEvent,
)


class VenuePaymentAccountRepository:
    def __init__(self, db: AsyncSession):
        self.db = db

    async def create(self, **kwargs) -> VenuePaymentAccount:
        account = VenuePaymentAccount(**kwargs)
        self.db.add(account)
        await self.db.flush()
        return account

    async def get_by_id(self, account_id: str) -> VenuePaymentAccount | None:
        result = await self.db.execute(
            select(VenuePaymentAccount).where(VenuePaymentAccount.id == account_id)
        )
        return result.scalar_one_or_none()

    async def get_active_for_venue(self, venue_id: str) -> VenuePaymentAccount | None:
        result = await self.db.execute(
            select(VenuePaymentAccount).where(
                VenuePaymentAccount.venue_id == venue_id,
                VenuePaymentAccount.is_active == True,
            )
        )
        return result.scalar_one_or_none()


class PaymentIntentClaimRepository:
    def __init__(self, db: AsyncSession):
        self.db = db

    async def create(self, payment_intent_id: str, split_claim_id: str, amount) -> PaymentIntentClaim:
        link = PaymentIntentClaim(
            payment_intent_id=payment_intent_id,
            split_claim_id=split_claim_id,
            amount=amount,
        )
        self.db.add(link)
        await self.db.flush()
        return link

    async def get_by_intent_id(self, payment_intent_id: str) -> list[PaymentIntentClaim]:
        result = await self.db.execute(
            select(PaymentIntentClaim).where(
                PaymentIntentClaim.payment_intent_id == payment_intent_id
            )
        )
        return list(result.scalars().all())


class PaymentIntentRepository:
    def __init__(self, db: AsyncSession):
        self.db = db

    async def create(self, **kwargs) -> PaymentIntent:
        intent = PaymentIntent(**kwargs)
        self.db.add(intent)
        await self.db.flush()
        return intent

    async def get_by_id(self, intent_id: str) -> PaymentIntent | None:
        result = await self.db.execute(
            select(PaymentIntent).where(PaymentIntent.id == intent_id)
        )
        return result.scalar_one_or_none()

    async def get_by_provider_ref(self, provider_payment_id: str) -> PaymentIntent | None:
        result = await self.db.execute(
            select(PaymentIntent).where(PaymentIntent.provider_payment_id == provider_payment_id)
        )
        return result.scalar_one_or_none()

    async def update_status(self, intent_id: str, status: str):
        await self.db.execute(
            update(PaymentIntent)
            .where(PaymentIntent.id == intent_id)
            .values(status=status, updated_at=datetime.now(timezone.utc))
        )

    async def list_for_session(self, session_id: str) -> list[PaymentIntent]:
        result = await self.db.execute(
            select(PaymentIntent).where(PaymentIntent.session_id == session_id)
        )
        return list(result.scalars().all())

    async def list_for_venue(
        self,
        venue_id: str,
        method: str | None = None,
        status: str | None = None,
    ) -> list[PaymentIntent]:
        stmt = select(PaymentIntent).where(PaymentIntent.venue_id == venue_id)
        if method:
            stmt = stmt.where(PaymentIntent.method == method)
        if status:
            stmt = stmt.where(PaymentIntent.status == status)
        stmt = stmt.order_by(PaymentIntent.created_at.desc())
        result = await self.db.execute(stmt)
        return list(result.scalars().all())


class PaymentRepository:
    def __init__(self, db: AsyncSession):
        self.db = db

    async def create(self, **kwargs) -> Payment:
        payment = Payment(**kwargs)
        self.db.add(payment)
        await self.db.flush()
        return payment


class WebhookEventRepository:
    def __init__(self, db: AsyncSession):
        self.db = db

    async def create(self, provider: str, event_type: str, event_ref: str | None, payload: dict) -> WebhookEvent:
        event = WebhookEvent(
            provider_name=provider,
            event_type=event_type,
            event_ref=event_ref,
            payload_json=json.dumps(payload),
        )
        self.db.add(event)
        await self.db.flush()
        return event

    async def is_already_processed(self, event_ref: str) -> bool:
        result = await self.db.execute(
            select(WebhookEvent).where(
                WebhookEvent.event_ref == event_ref,
                WebhookEvent.processed == True,
            )
        )
        return result.scalar_one_or_none() is not None

    async def mark_processed(self, event_id: str):
        await self.db.execute(
            update(WebhookEvent)
            .where(WebhookEvent.id == event_id)
            .values(processed=True, processed_at=datetime.now(timezone.utc))
        )
