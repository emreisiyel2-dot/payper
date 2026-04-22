import json
import logging
from datetime import datetime, timezone
from decimal import Decimal

from sqlalchemy.ext.asyncio import AsyncSession

from core.exceptions import ConflictError, NoPaymentAccountError, NotFoundError, PaymentError
from core.websocket import manager
from domains.payment.adapters.base import PaymentAdapter
from domains.payment.models import PaymentIntent, VenuePaymentAccount
from domains.payment.repository import (
    PaymentIntentClaimRepository,
    PaymentIntentRepository,
    PaymentRepository,
    VenuePaymentAccountRepository,
    WebhookEventRepository,
)
from domains.payment.schemas import CreatePaymentIntentRequest, VenuePaymentAccountCreate
from domains.session.repository import CustomerSessionRepository, TableSessionRepository
from domains.split.repository import CheckRepository, SplitClaimRepository
from domains.split.service import SplitService

logger = logging.getLogger(__name__)


# ── Adapter factory — venue account üzerinden ─────────────────────


def _build_adapter(provider_name: str, credentials: dict) -> PaymentAdapter:
    if provider_name == "iyzico":
        from domains.payment.adapters.iyzico import IyzicoAdapter
        return IyzicoAdapter(credentials=credentials)
    from domains.payment.adapters.mock import MockPaymentAdapter
    return MockPaymentAdapter(credentials=credentials)


# ── Service ───────────────────────────────────────────────────────


class PaymentService:
    def __init__(self, db: AsyncSession):
        self.db = db
        self.intent_repo = PaymentIntentRepository(db)
        self.intent_claim_repo = PaymentIntentClaimRepository(db)
        self.payment_repo = PaymentRepository(db)
        self.webhook_repo = WebhookEventRepository(db)
        self.account_repo = VenuePaymentAccountRepository(db)
        self.claim_repo = SplitClaimRepository(db)
        self.check_repo = CheckRepository(db)
        self.customer_repo = CustomerSessionRepository(db)
        self.table_session_repo = TableSessionRepository(db)

    # ── Venue-scoped adapter çözümleme ─────────────────────────────

    async def _get_adapter_for_venue(self, venue_id: str) -> tuple[PaymentAdapter, str]:
        account = await self.account_repo.get_active_for_venue(venue_id)
        if not account:
            raise NoPaymentAccountError()
        credentials = json.loads(account.credentials_json) if account.credentials_json else {}
        adapter = _build_adapter(account.provider_name, credentials)
        return adapter, account.provider_name

    def _get_adapter_for_provider(self, provider_name: str) -> PaymentAdapter:
        return _build_adapter(provider_name, credentials={})

    # ── Customer: ödeme intent oluştur ─────────────────────────────

    async def create_payment_intent(self, session_id: str, data: CreatePaymentIntentRequest) -> PaymentIntent:
        cs = await self.customer_repo.get_by_token(data.customer_session_token)
        if not cs or cs.table_session_id != session_id:
            raise NotFoundError("CustomerSession")

        claims = await self.claim_repo.get_by_ids(data.claim_ids)
        if not claims or len(claims) != len(data.claim_ids):
            raise PaymentError("No valid claims found")

        for claim in claims:
            if claim.status != "reserved":
                raise PaymentError(
                    f"Claim {claim.id} is not available for payment (status: {claim.status})"
                )

        total = sum(Decimal(str(c.amount)) for c in claims)

        ts = await self.table_session_repo.get_by_id(session_id)
        if not ts:
            raise NotFoundError("TableSession")

        check = await self.check_repo.get_by_session_id(session_id)
        if not check:
            raise PaymentError("No check found for this session")

        if data.method == "online_card":
            intent = await self._create_online_intent(
                session_id, cs.id, ts.venue_id, check.id, total, data,
            )
        else:
            intent = await self._create_pos_intent(
                session_id, cs.id, ts.venue_id, check.id, total,
            )

        for claim in claims:
            await self.intent_claim_repo.create(
                payment_intent_id=intent.id,
                split_claim_id=claim.id,
                amount=claim.amount,
            )
            await self.claim_repo.update_status(claim.id, "payment_pending")

        return intent

    async def _create_online_intent(
        self, session_id, customer_session_id, venue_id, check_id, total, data,
    ) -> PaymentIntent:
        adapter, provider_name = await self._get_adapter_for_venue(venue_id)

        result = await adapter.create_payment_intent(
            amount=total,
            currency="TRY",
            return_url=data.return_url,
            metadata={"session_id": session_id, "claim_ids": data.claim_ids},
        )
        return await self.intent_repo.create(
            venue_id=venue_id,
            session_id=session_id,
            check_id=check_id,
            customer_session_id=customer_session_id,
            method="online_card",
            provider_name=provider_name,
            provider_payment_id=result["provider_payment_id"],
            amount=total,
            currency="TRY",
            status="pending",
            return_url=data.return_url,
            payment_url=result["payment_url"],
        )

    async def _create_pos_intent(
        self, session_id, customer_session_id, venue_id, check_id, total,
    ) -> PaymentIntent:
        return await self.intent_repo.create(
            venue_id=venue_id,
            session_id=session_id,
            check_id=check_id,
            customer_session_id=customer_session_id,
            method="pos_terminal",
            provider_name=None,
            provider_payment_id=None,
            amount=total,
            currency="TRY",
            status="awaiting_pos",
            return_url=None,
            payment_url=None,
        )

    # ── Webhook ────────────────────────────────────────────────────

    async def handle_webhook(self, provider_name: str, payload: dict, signature: str) -> dict:
        # Adım 1: İmza doğrulama — venue credentials ile adapter oluştur
        # Önce provider_payment_id'yi raw payload'dan çıkar
        raw_ref = payload.get("ref", "")
        intent = await self.intent_repo.get_by_provider_ref(raw_ref)

        if intent:
            adapter = await self._get_webhook_adapter(intent.venue_id, provider_name)
        else:
            adapter = self._get_adapter_for_provider(provider_name)

        if not adapter.verify_webhook_signature(json.dumps(payload).encode(), signature):
            raise PaymentError("Invalid webhook signature")

        normalized = await adapter.parse_callback(payload)
        provider_payment_id = normalized["provider_payment_id"]

        # Adım 2: Webhook kaydı — tüm callback'leri kaydet
        webhook_event = await self.webhook_repo.create(
            provider=provider_name,
            event_type=normalized["status"],
            event_ref=provider_payment_id,
            payload=payload,
        )

        # Adım 3: Idempotency — aynı event_ref zaten işlendiyse atla
        if await self.webhook_repo.is_already_processed(provider_payment_id):
            return {"status": "already_processed"}

        # Adım 4: Intent bul
        if not intent:
            intent = await self.intent_repo.get_by_provider_ref(provider_payment_id)
        if not intent:
            return {"status": "intent_not_found"}

        # Adım 5: State protection — zaten terminal durumdaysa dokunma
        if intent.status in ("paid", "cancelled", "expired"):
            logger.warning(
                f"Webhook received for intent {intent.id} in terminal state '{intent.status}'. Skipping."
            )
            await self.webhook_repo.mark_processed(webhook_event.id)
            return {"status": "already_processed", "intent_status": intent.status}

        # Adım 6: Amount validation — provider tutarı intent tutarıyla eşleşmeli (0.01 TRY tolerans)
        callback_amount = Decimal(str(normalized["amount"]))
        intent_amount = Decimal(str(intent.amount))
        amount_diff = abs(callback_amount - intent_amount)
        if normalized["status"] == "paid" and amount_diff > Decimal("0.01"):
            logger.error(
                f"Amount mismatch for intent {intent.id}: "
                f"callback={callback_amount}, intent={intent_amount}, diff={amount_diff}"
            )
            await self.intent_repo.update_status(intent.id, "failed")
            await self.webhook_repo.mark_processed(webhook_event.id)
            raise PaymentError(
                f"Amount mismatch: expected {intent_amount}, got {callback_amount}"
            )

        # Adım 7: İşle
        claim_links = await self.intent_claim_repo.get_by_intent_id(intent.id)
        claim_ids = [cl.split_claim_id for cl in claim_links]

        if normalized["status"] == "paid":
            await self._process_paid(intent, claim_ids, provider_payment_id, callback_amount)
        else:
            await self._process_failed(intent, claim_ids)

        await self.webhook_repo.mark_processed(webhook_event.id)
        return {"status": "processed"}

    async def _get_webhook_adapter(self, venue_id: str, provider_name: str) -> PaymentAdapter:
        """Webhook için venue'nun gerçek credentials'ı ile adapter oluştur."""
        try:
            adapter, _ = await self._get_adapter_for_venue(venue_id)
            return adapter
        except NoPaymentAccountError:
            return self._get_adapter_for_provider(provider_name)

    async def _process_paid(
        self, intent, claim_ids: list[str], provider_ref: str, amount: Decimal,
    ):
        logger.info(f"Payment intent paid: id={intent.id} amount={amount} venue={intent.venue_id}")
        await self.intent_repo.update_status(intent.id, "paid")
        await self.payment_repo.create(
            payment_intent_id=intent.id,
            provider_payment_ref=provider_ref,
            amount=amount,
            currency="TRY",
            status="paid",
            paid_at=datetime.now(timezone.utc),
        )
        split_service = SplitService(self.db)
        check = await self.check_repo.get_by_session_id(intent.session_id)
        if check:
            await split_service.confirm_claims_paid(claim_ids, check.id)

        await manager.broadcast_to_session(
            intent.session_id,
            "payment.succeeded",
            {"amount": float(amount), "intent_id": intent.id},
        )

    async def _process_failed(self, intent, claim_ids: list[str]):
        logger.info(f"Payment intent failed: id={intent.id} venue={intent.venue_id}")
        await self.intent_repo.update_status(intent.id, "failed")
        for cid in claim_ids:
            await self.claim_repo.update_status(cid, "failed")
        await manager.broadcast_to_session(
            intent.session_id, "payment.failed", {"intent_id": intent.id}
        )

    # ── Merchant: POS operasyonları ─────────────────────────────────

    async def confirm_pos_payment(self, intent_id: str, venue_id: str) -> PaymentIntent:
        intent = await self._get_pos_intent(intent_id, venue_id)
        logger.info(f"POS confirmed: intent={intent.id} amount={intent.amount} venue={venue_id}")
        await self.intent_repo.update_status(intent.id, "paid")
        await self.payment_repo.create(
            payment_intent_id=intent.id,
            provider_payment_ref=None,
            amount=intent.amount,
            currency="TRY",
            status="paid",
            paid_at=datetime.now(timezone.utc),
        )

        claim_links = await self.intent_claim_repo.get_by_intent_id(intent.id)
        claim_ids = [cl.split_claim_id for cl in claim_links]
        split_service = SplitService(self.db)
        check = await self.check_repo.get_by_session_id(intent.session_id)
        if check:
            await split_service.confirm_claims_paid(claim_ids, check.id)

        await manager.broadcast_to_session(
            intent.session_id,
            "payment.succeeded",
            {"amount": float(intent.amount), "intent_id": intent.id},
        )

        return await self.intent_repo.get_by_id(intent_id)

    async def cancel_pos_payment(self, intent_id: str, venue_id: str) -> PaymentIntent:
        intent = await self._get_pos_intent(intent_id, venue_id)
        logger.info(f"POS cancelled: intent={intent.id} amount={intent.amount} venue={venue_id}")
        await self.intent_repo.update_status(intent.id, "cancelled")

        claim_links = await self.intent_claim_repo.get_by_intent_id(intent.id)
        claim_ids = [cl.split_claim_id for cl in claim_links]
        for cid in claim_ids:
            await self.claim_repo.update_status(cid, "reserved")

        await manager.broadcast_to_session(
            intent.session_id,
            "payment.cancelled",
            {"intent_id": intent.id},
        )

        return await self.intent_repo.get_by_id(intent_id)

    async def list_pos_requests(self, venue_id: str) -> list[PaymentIntent]:
        return await self.intent_repo.list_for_venue(
            venue_id, method="pos_terminal", status="awaiting_pos",
        )

    async def _get_pos_intent(self, intent_id: str, venue_id: str) -> PaymentIntent:
        intent = await self.intent_repo.get_by_id(intent_id)
        if not intent:
            raise NotFoundError("PaymentIntent")
        if intent.venue_id != venue_id:
            raise PaymentError("Intent does not belong to this venue")
        if intent.method != "pos_terminal":
            raise PaymentError("Only POS terminal payments can be confirmed or cancelled")
        if intent.status != "awaiting_pos":
            raise PaymentError(f"Intent status is '{intent.status}', expected 'awaiting_pos'")
        return intent

    # ── Merchant: Payment Account ──────────────────────────────────

    async def get_payment_account(self, venue_id: str) -> VenuePaymentAccount:
        account = await self.account_repo.get_active_for_venue(venue_id)
        if not account:
            raise NoPaymentAccountError()
        return account

    async def create_payment_account(
        self, venue_id: str, data: VenuePaymentAccountCreate,
    ) -> VenuePaymentAccount:
        existing = await self.account_repo.get_active_for_venue(venue_id)
        if existing:
            raise ConflictError("Payment account already exists for this venue")

        return await self.account_repo.create(
            venue_id=venue_id,
            provider_name=data.provider_name,
            display_name=data.display_name,
            credentials_json=json.dumps(data.credentials),
            is_active=True,
            environment="sandbox",
        )

    # ── Okuma ──────────────────────────────────────────────────────

    async def get_intent(self, intent_id: str) -> PaymentIntent:
        intent = await self.intent_repo.get_by_id(intent_id)
        if not intent:
            raise NotFoundError("PaymentIntent")
        return intent
