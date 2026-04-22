import asyncio
from decimal import Decimal

import pytest

from core.exceptions import NoPaymentAccountError
from domains.payment.adapters.mock import MockPaymentAdapter
from domains.payment.adapters.iyzico import IyzicoAdapter


def test_no_payment_account_error_is_raised():
    with pytest.raises(NoPaymentAccountError) as exc_info:
        raise NoPaymentAccountError()
    assert exc_info.value.status_code == 402
    assert exc_info.value.message == "Ödeme altyapısı bağlı değil"


def test_mock_adapter_create_payment_intent():
    adapter = MockPaymentAdapter(credentials={})
    result = asyncio.get_event_loop().run_until_complete(
        adapter.create_payment_intent(
            amount=Decimal("100.00"),
            currency="TRY",
            return_url="http://localhost/return",
            metadata={"session_id": "sess-1"},
        )
    )
    assert "provider_payment_id" in result
    assert result["provider_payment_id"].startswith("mock_")
    assert result["payment_url"] is not None
    assert result["status"] == "created"


def test_mock_adapter_get_payment_status_not_found():
    adapter = MockPaymentAdapter(credentials={})
    result = asyncio.get_event_loop().run_until_complete(
        adapter.get_payment_status("nonexistent_ref")
    )
    assert result["status"] == "not_found"


def test_mock_adapter_parse_callback_pay():
    adapter = MockPaymentAdapter(credentials={})
    loop = asyncio.get_event_loop()
    create_result = loop.run_until_complete(
        adapter.create_payment_intent(
            amount=Decimal("75.00"),
            currency="TRY",
            return_url="http://localhost/return",
            metadata={},
        )
    )
    ref = create_result["provider_payment_id"]
    callback_result = loop.run_until_complete(
        adapter.parse_callback({"ref": ref, "action": "pay"})
    )
    assert callback_result["provider_payment_id"] == ref
    assert callback_result["status"] == "paid"
    assert callback_result["amount"] == Decimal("75.00")


def test_mock_adapter_parse_callback_fail():
    adapter = MockPaymentAdapter(credentials={})
    loop = asyncio.get_event_loop()
    create_result = loop.run_until_complete(
        adapter.create_payment_intent(
            amount=Decimal("50.00"),
            currency="TRY",
            return_url="http://localhost/return",
            metadata={},
        )
    )
    ref = create_result["provider_payment_id"]
    callback_result = loop.run_until_complete(
        adapter.parse_callback({"ref": ref, "action": "fail"})
    )
    assert callback_result["status"] == "failed"


def test_mock_adapter_verify_signature_always_true():
    adapter = MockPaymentAdapter(credentials={})
    assert adapter.verify_webhook_signature(b"payload", "sig") is True


def test_mock_adapter_build_return_redirect():
    adapter = MockPaymentAdapter(credentials={})
    url = adapter.build_return_redirect("mock_abc123", "success")
    assert "mock_abc123" in url
    assert "success" in url


def test_iyzico_adapter_create_raises_not_implemented():
    adapter = IyzicoAdapter(credentials={
        "api_key": "test_key",
        "secret_key": "test_secret",
        "base_url": "https://sandbox-api.iyzipay.com",
    })
    with pytest.raises(NotImplementedError):
        asyncio.get_event_loop().run_until_complete(
            adapter.create_payment_intent(
                amount=Decimal("100.00"),
                currency="TRY",
                return_url="http://localhost/return",
                metadata={},
            )
        )


def test_iyzico_adapter_get_status_raises_not_implemented():
    adapter = IyzicoAdapter(credentials={
        "api_key": "test_key",
        "secret_key": "test_secret",
        "base_url": "https://sandbox-api.iyzipay.com",
    })
    with pytest.raises(NotImplementedError):
        asyncio.get_event_loop().run_until_complete(
            adapter.get_payment_status("some_ref")
        )


def test_iyzico_adapter_verify_signature_raises_not_implemented():
    adapter = IyzicoAdapter(credentials={
        "api_key": "test_key",
        "secret_key": "test_secret",
        "base_url": "https://sandbox-api.iyzipay.com",
    })
    with pytest.raises(NotImplementedError):
        adapter.verify_webhook_signature(b"payload", "sig")


def test_iyzico_adapter_parse_callback_raises_not_implemented():
    adapter = IyzicoAdapter(credentials={
        "api_key": "test_key",
        "secret_key": "test_secret",
        "base_url": "https://sandbox-api.iyzipay.com",
    })
    with pytest.raises(NotImplementedError):
        asyncio.get_event_loop().run_until_complete(
            adapter.parse_callback({"paymentId": "123"})
        )


def test_iyzico_adapter_stores_credentials():
    adapter = IyzicoAdapter(credentials={
        "api_key": "my_key",
        "secret_key": "my_secret",
        "base_url": "https://sandbox-api.iyzipay.com",
    })
    assert adapter.api_key == "my_key"
    assert adapter.secret_key == "my_secret"
