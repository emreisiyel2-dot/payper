from abc import ABC, abstractmethod
from decimal import Decimal


class PaymentAdapter(ABC):
    def __init__(self, credentials: dict):
        self.credentials = credentials

    @abstractmethod
    async def create_payment_intent(
        self,
        amount: Decimal,
        currency: str,
        return_url: str,
        metadata: dict,
    ) -> dict:
        """
        Returns:
            {
                "provider_payment_id": str,
                "payment_url": str | None,
                "status": str,
            }
        """
        ...

    @abstractmethod
    async def get_payment_status(self, provider_payment_id: str) -> dict:
        """
        Returns:
            {
                "status": str,
                "amount": Decimal,
                "paid_at": datetime | None,
            }
        """
        ...

    @abstractmethod
    def verify_webhook_signature(self, payload: bytes, signature: str) -> bool:
        """Return True if the webhook payload signature is valid."""
        ...

    @abstractmethod
    async def parse_callback(self, payload: dict) -> dict:
        """
        Parse and normalize a provider callback payload.
        Returns:
            {
                "provider_payment_id": str,
                "status": str,   # paid | failed | cancelled
                "amount": Decimal,
            }
        """
        ...

    @abstractmethod
    def build_return_redirect(self, provider_payment_id: str, outcome: str) -> str:
        """Build the URL to redirect the customer to after payment."""
        ...
