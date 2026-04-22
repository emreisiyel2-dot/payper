from decimal import Decimal

from domains.payment.adapters.base import PaymentAdapter


class IyzicoAdapter(PaymentAdapter):
    """
    iyzico payment adapter — scaffolded for future integration.
    Docs: https://dev.iyzipay.com/

    Credentials expected in VenuePaymentAccount.credentials_json:
        {"api_key": "...", "secret_key": "...", "base_url": "https://sandbox-api.iyzipay.com"}
    """

    def __init__(self, credentials: dict):
        super().__init__(credentials)
        self.api_key = credentials.get("api_key", "")
        self.secret_key = credentials.get("secret_key", "")
        self.base_url = credentials.get("base_url", "https://sandbox-api.iyzipay.com")

    async def create_payment_intent(
        self,
        amount: Decimal,
        currency: str,
        return_url: str,
        metadata: dict,
    ) -> dict:
        # TODO: POST {base_url}/payment/iyzipos/checkoutform/initialize/auth/ecom
        # Required fields: locale, conversationId, price, paidPrice, currency,
        #   basketId, paymentGroup="PRODUCT", callbackUrl, enabledInstallments=[1],
        #   buyer, shippingAddress, billingAddress, basketItems
        # Returns: {"status": "success", "token": "...", "checkoutFormContent": "..."}
        # Map token → provider_payment_id, build hosted form URL → payment_url
        raise NotImplementedError("iyzico create_payment_intent not yet implemented")

    async def get_payment_status(self, provider_payment_id: str) -> dict:
        # TODO: POST {base_url}/payment/iyzipos/checkoutform/auth/ecom/detail
        # Required fields: locale, conversationId, token (= provider_payment_id)
        raise NotImplementedError("iyzico get_payment_status not yet implemented")

    def verify_webhook_signature(self, payload: bytes, signature: str) -> bool:
        # TODO: Verify HMAC-SHA256 from X-IYZ-SIGNATURE header
        # Compute: base64(hmac_sha256(secret_key, merchantId + conversationId + token))
        raise NotImplementedError("iyzico verify_webhook_signature not yet implemented")

    async def parse_callback(self, payload: dict) -> dict:
        # TODO: Parse iyzico form-post callback (token, paymentId, conversationId, status)
        # Map status: "SUCCESS" → "paid", "FAILURE" → "failed"
        raise NotImplementedError("iyzico parse_callback not yet implemented")

    def build_return_redirect(self, provider_payment_id: str, outcome: str) -> str:
        # TODO: Build app-side redirect URL after iyzico hosted form completion
        raise NotImplementedError("iyzico build_return_redirect not yet implemented")
