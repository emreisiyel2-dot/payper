import uuid
from datetime import datetime, timezone
from decimal import Decimal

from domains.payment.adapters.base import PaymentAdapter


class MockPaymentAdapter(PaymentAdapter):
    """
    Mock payment adapter for local development and testing.
    In-memory store — no Redis or DB dependency.
    """

    _store: dict[str, dict] = {}

    def __init__(self, credentials: dict):
        super().__init__(credentials)

    async def create_payment_intent(
        self,
        amount: Decimal,
        currency: str,
        return_url: str,
        metadata: dict,
    ) -> dict:
        provider_payment_id = f"mock_{uuid.uuid4().hex[:12]}"
        self._store[provider_payment_id] = {
            "status": "pending",
            "amount": str(amount),
            "currency": currency,
            "return_url": return_url,
            "metadata": metadata,
            "created_at": datetime.now(timezone.utc).isoformat(),
        }
        payment_url = (
            f"/api/v1/mock-payment"
            f"?ref={provider_payment_id}&amount={amount}&return_url={return_url}"
        )
        return {
            "provider_payment_id": provider_payment_id,
            "payment_url": payment_url,
            "status": "created",
        }

    async def get_payment_status(self, provider_payment_id: str) -> dict:
        entry = self._store.get(provider_payment_id)
        if not entry:
            return {"status": "not_found", "amount": Decimal("0"), "paid_at": None}
        return {
            "status": entry["status"],
            "amount": Decimal(entry["amount"]),
            "paid_at": entry.get("paid_at"),
        }

    def verify_webhook_signature(self, payload: bytes, signature: str) -> bool:
        return True

    async def parse_callback(self, payload: dict) -> dict:
        provider_payment_id = payload.get("ref", "")
        action = payload.get("action", "pay")

        if provider_payment_id in self._store:
            if action == "pay":
                self._store[provider_payment_id]["status"] = "paid"
                self._store[provider_payment_id]["paid_at"] = (
                    datetime.now(timezone.utc).isoformat()
                )
            else:
                self._store[provider_payment_id]["status"] = "failed"

        status = self._store.get(provider_payment_id, {}).get("status", "failed")
        amount_str = self._store.get(provider_payment_id, {}).get("amount", "0")
        return {
            "provider_payment_id": provider_payment_id,
            "status": status,
            "amount": Decimal(amount_str),
        }

    def build_return_redirect(self, provider_payment_id: str, outcome: str) -> str:
        return f"/payment/result?ref={provider_payment_id}&outcome={outcome}"

    def simulate_success(self, provider_payment_id: str):
        """Test helper — mark payment as paid without going through parse_callback."""
        if provider_payment_id in self._store:
            self._store[provider_payment_id]["status"] = "paid"
            self._store[provider_payment_id]["paid_at"] = (
                datetime.now(timezone.utc).isoformat()
            )
