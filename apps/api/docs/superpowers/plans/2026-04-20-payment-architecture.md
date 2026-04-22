# Payment Architecture MVP Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Extend `domains/payment/` with venue-scoped payment configuration, online card and POS terminal payment methods, merchant management APIs, and a proper `PaymentIntentClaim` join table replacing the legacy `claim_ids_json` text column.

**Architecture:** Single payment domain handles all money-movement concerns. `VenuePaymentAccount` stores per-venue provider credentials. `PaymentIntent.method` drives the flow: `online_card` uses the adapter, `pos_terminal` skips the adapter and awaits manual staff confirmation. The existing `domains/pos/` domain (POS system sync) is untouched.

**Tech Stack:** FastAPI, SQLAlchemy 2.0 (async), Alembic, asyncpg (PostgreSQL), pytest + pytest-asyncio, python-jose for JWT auth.

---

## File Map

| Action | File | Responsibility |
|---|---|---|
| Modify | `core/exceptions.py` | Add `NoPaymentAccountError` |
| Modify | `domains/payment/adapters/base.py` | New interface: constructor with credentials, renamed methods |
| Modify | `domains/payment/adapters/mock.py` | Implement new interface, credentials-aware |
| Modify | `domains/payment/adapters/iyzico.py` | Per-venue credentials scaffold |
| Modify | `domains/payment/models.py` | Add `VenuePaymentAccount`, `PaymentIntentClaim`; update `PaymentIntent` |
| Create | `alembic/versions/005_add_venue_payment_accounts.py` | Create `venue_payment_accounts` table |
| Create | `alembic/versions/006_extend_payment_intents.py` | Add/rename columns, drop `claim_ids_json` |
| Create | `alembic/versions/007_add_payment_intent_claims.py` | Create `payment_intent_claims` table |
| Modify | `domains/payment/repository.py` | Add `VenuePaymentAccountRepository`, `PaymentIntentClaimRepository`; update `PaymentIntentRepository` |
| Modify | `domains/payment/schemas.py` | New request/response schemas for all flows |
| Modify | `domains/payment/service.py` | Full refactor: venue-scoped adapter factory, both payment methods, POS confirm/cancel, webhook update |
| Modify | `domains/payment/router.py` | Customer endpoint update, merchant payment account endpoints, merchant POS endpoints |
| Create | `tests/test_payment.py` | All required test cases |

---

## Task 1: Add `NoPaymentAccountError` to core/exceptions.py

**Files:**
- Modify: `core/exceptions.py`
- Test: `tests/test_payment.py` (create file)

- [ ] **Step 1: Create test file with the first failing test**

Create `tests/test_payment.py`:

```python
import pytest
from core.exceptions import NoPaymentAccountError


def test_no_payment_account_error_is_raised():
    with pytest.raises(NoPaymentAccountError) as exc_info:
        raise NoPaymentAccountError()
    assert exc_info.value.status_code == 402
    assert exc_info.value.message == "Ödeme altyapısı bağlı değil"
```

- [ ] **Step 2: Run test to verify it fails**

```bash
cd "/Users/mqcbook/Desktop/APP PROJECT MD /payper/apps/api"
python -m pytest tests/test_payment.py::test_no_payment_account_error_is_raised -v
```

Expected: `ImportError: cannot import name 'NoPaymentAccountError'`

- [ ] **Step 3: Add `NoPaymentAccountError` to `core/exceptions.py`**

Add after `ClaimConflictError`:

```python
class NoPaymentAccountError(PayperException):
    def __init__(self):
        super().__init__("Ödeme altyapısı bağlı değil", status_code=402)
```

- [ ] **Step 4: Run test to verify it passes**

```bash
python -m pytest tests/test_payment.py::test_no_payment_account_error_is_raised -v
```

Expected: `PASSED`

- [ ] **Step 5: Commit**

```bash
git add core/exceptions.py tests/test_payment.py
git commit -m "feat: add NoPaymentAccountError for missing venue payment config"
```

---

## Task 2: Update payment adapter base interface

**Files:**
- Modify: `domains/payment/adapters/base.py`

The base changes: constructor with `credentials: dict`, rename `process_webhook` → `parse_callback`, rename `create_payment_session` → `create_payment_intent`, add `build_return_redirect`.

- [ ] **Step 1: Replace `domains/payment/adapters/base.py` entirely**

```python
from abc import ABC, abstractmethod
from datetime import datetime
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
        Parse and normalize a provider callback/webhook payload.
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
        """Build the URL to redirect the customer to after payment completion."""
        ...
```

- [ ] **Step 2: Commit**

```bash
git add domains/payment/adapters/base.py
git commit -m "refactor: update PaymentAdapter base interface with credentials constructor and renamed methods"
```

---

## Task 3: Update MockPaymentAdapter

**Files:**
- Modify: `domains/payment/adapters/mock.py`
- Test: `tests/test_payment.py`

- [ ] **Step 1: Add failing adapter tests to `tests/test_payment.py`**

Append to `tests/test_payment.py`:

```python
import asyncio
from decimal import Decimal
from domains.payment.adapters.mock import MockPaymentAdapter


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
```

- [ ] **Step 2: Run tests to verify they fail**

```bash
python -m pytest tests/test_payment.py -k "mock_adapter" -v
```

Expected: `AttributeError` or import failures on the new method names.

- [ ] **Step 3: Replace `domains/payment/adapters/mock.py` entirely**

```python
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
        entry = self._store.get(provider_payment_id, {})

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
```

- [ ] **Step 4: Run tests to verify they pass**

```bash
python -m pytest tests/test_payment.py -k "mock_adapter" -v
```

Expected: all `PASSED`

- [ ] **Step 5: Commit**

```bash
git add domains/payment/adapters/mock.py tests/test_payment.py
git commit -m "refactor: update MockPaymentAdapter to new interface with credentials constructor"
```

---

## Task 4: Scaffold IyzicoAdapter with per-venue credentials

**Files:**
- Modify: `domains/payment/adapters/iyzico.py`
- Test: `tests/test_payment.py`

- [ ] **Step 1: Add failing iyzico tests to `tests/test_payment.py`**

Append to `tests/test_payment.py`:

```python
import pytest
from domains.payment.adapters.iyzico import IyzicoAdapter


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
```

- [ ] **Step 2: Run tests to verify they fail**

```bash
python -m pytest tests/test_payment.py -k "iyzico" -v
```

Expected: import errors or assertion failures on the old method names.

- [ ] **Step 3: Replace `domains/payment/adapters/iyzico.py` entirely**

```python
from decimal import Decimal

from domains.payment.adapters.base import PaymentAdapter


class IyzicoAdapter(PaymentAdapter):
    """
    iyzico payment adapter — scaffolded for future integration.
    Docs: https://dev.iyzipay.com/

    Credentials expected in VenuePaymentAccount.credentials_json:
        {"api_key": "...", "secret_key": "...", "base_url": "https://sandbox-api.iyzipay.com"}

    Set VenuePaymentAccount.provider_name = "iyzico" and populate credentials to activate.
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
        #   buyer (id, name, surname, email, identityNumber, registrationAddress,
        #          city, country, ip),
        #   shippingAddress (contactName, city, country, address),
        #   billingAddress (contactName, city, country, address),
        #   basketItems (list of {id, name, category1, itemType, price})
        # Returns: {"status": "success", "checkoutFormContent": "...", "token": "..."}
        # Map token → provider_payment_id, build hosted form URL → payment_url
        raise NotImplementedError("iyzico create_payment_intent not yet implemented")

    async def get_payment_status(self, provider_payment_id: str) -> dict:
        # TODO: POST {base_url}/payment/iyzipos/checkoutform/auth/ecom/detail
        # Required fields: locale, conversationId, token (= provider_payment_id)
        # Returns payment status from response.paymentStatus
        raise NotImplementedError("iyzico get_payment_status not yet implemented")

    def verify_webhook_signature(self, payload: bytes, signature: str) -> bool:
        # TODO: Verify HMAC-SHA256 signature from X-IYZ-SIGNATURE header
        # Compute: base64(hmac_sha256(secret_key, merchantId + conversationId + token))
        # Compare with provided signature (constant-time comparison)
        raise NotImplementedError("iyzico verify_webhook_signature not yet implemented")

    async def parse_callback(self, payload: dict) -> dict:
        # TODO: Parse iyzico form-post callback payload
        # iyzico POSTs to callbackUrl with: token, paymentId, conversationId, status
        # Map status: "SUCCESS" → "paid", "FAILURE" → "failed"
        # Retrieve full payment details via get_payment_status(token)
        raise NotImplementedError("iyzico parse_callback not yet implemented")

    def build_return_redirect(self, provider_payment_id: str, outcome: str) -> str:
        # TODO: Build return URL for customer after iyzico hosted form completion
        # iyzico redirects customer to callbackUrl after payment; this builds
        # the final app-side redirect URL the webhook handler sends the customer to
        raise NotImplementedError("iyzico build_return_redirect not yet implemented")
```

- [ ] **Step 4: Run tests to verify they pass**

```bash
python -m pytest tests/test_payment.py -k "iyzico" -v
```

Expected: all `PASSED`

- [ ] **Step 5: Commit**

```bash
git add domains/payment/adapters/iyzico.py tests/test_payment.py
git commit -m "refactor: scaffold IyzicoAdapter with per-venue credentials and documented endpoint placeholders"
```

---

## Task 5: Add new models — VenuePaymentAccount, PaymentIntentClaim, update PaymentIntent

**Files:**
- Modify: `domains/payment/models.py`

- [ ] **Step 1: Replace `domains/payment/models.py` entirely**

```python
import uuid
from datetime import datetime
from decimal import Decimal

from sqlalchemy import Boolean, ForeignKey, Numeric, String, Text, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column

from core.db import Base


class VenuePaymentAccount(Base):
    __tablename__ = "venue_payment_accounts"

    id: Mapped[str] = mapped_column(String, primary_key=True, default=lambda: str(uuid.uuid4()))
    venue_id: Mapped[str] = mapped_column(String, ForeignKey("venues.id"), nullable=False)
    provider_name: Mapped[str] = mapped_column(String(50), nullable=False)
    display_name: Mapped[str] = mapped_column(String(200), nullable=False)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    environment: Mapped[str] = mapped_column(String(20), default="sandbox", nullable=False)
    credentials_json: Mapped[str | None] = mapped_column(Text, nullable=True)
    created_at: Mapped[datetime] = mapped_column(default=lambda: datetime.utcnow())
    updated_at: Mapped[datetime] = mapped_column(
        default=lambda: datetime.utcnow(),
        onupdate=lambda: datetime.utcnow(),
    )


class PaymentIntent(Base):
    __tablename__ = "payment_intents"

    id: Mapped[str] = mapped_column(String, primary_key=True, default=lambda: str(uuid.uuid4()))
    venue_id: Mapped[str] = mapped_column(String, ForeignKey("venues.id"), nullable=False)
    session_id: Mapped[str] = mapped_column(String, ForeignKey("table_sessions.id"), nullable=False)
    check_id: Mapped[str] = mapped_column(String, ForeignKey("checks.id"), nullable=False)
    customer_session_id: Mapped[str] = mapped_column(String, ForeignKey("customer_sessions.id"), nullable=False)
    amount: Mapped[Decimal] = mapped_column(Numeric(12, 2), nullable=False)
    currency: Mapped[str] = mapped_column(String(10), default="TRY", nullable=False)
    method: Mapped[str] = mapped_column(String(20), nullable=False)  # online_card | pos_terminal
    provider_name: Mapped[str | None] = mapped_column(String(50), nullable=True)
    provider_payment_id: Mapped[str | None] = mapped_column(String(200), nullable=True)
    payment_url: Mapped[str | None] = mapped_column(String(500), nullable=True)
    return_url: Mapped[str | None] = mapped_column(String(500), nullable=True)
    status: Mapped[str] = mapped_column(
        String(30), default="pending", nullable=False
    )  # pending|awaiting_pos|processing|paid|failed|expired|cancelled
    expires_at: Mapped[datetime | None] = mapped_column(nullable=True)
    created_at: Mapped[datetime] = mapped_column(default=lambda: datetime.utcnow())
    updated_at: Mapped[datetime] = mapped_column(
        default=lambda: datetime.utcnow(),
        onupdate=lambda: datetime.utcnow(),
    )


class PaymentIntentClaim(Base):
    __tablename__ = "payment_intent_claims"
    __table_args__ = (
        UniqueConstraint("payment_intent_id", "split_claim_id", name="uq_pic_intent_claim"),
    )

    id: Mapped[str] = mapped_column(String, primary_key=True, default=lambda: str(uuid.uuid4()))
    payment_intent_id: Mapped[str] = mapped_column(
        String, ForeignKey("payment_intents.id", ondelete="CASCADE"), nullable=False
    )
    split_claim_id: Mapped[str] = mapped_column(
        String, ForeignKey("split_claims.id", ondelete="RESTRICT"), nullable=False
    )
    amount: Mapped[Decimal] = mapped_column(Numeric(12, 2), nullable=False)


class Payment(Base):
    __tablename__ = "payments"

    id: Mapped[str] = mapped_column(String, primary_key=True, default=lambda: str(uuid.uuid4()))
    payment_intent_id: Mapped[str] = mapped_column(String, ForeignKey("payment_intents.id"), nullable=False)
    provider_payment_ref: Mapped[str | None] = mapped_column(String(200), nullable=True)
    amount: Mapped[Decimal] = mapped_column(Numeric(12, 2), nullable=False)
    currency: Mapped[str] = mapped_column(String(10), default="TRY", nullable=False)
    status: Mapped[str] = mapped_column(String(30), nullable=False)
    raw_payload_json: Mapped[str | None] = mapped_column(Text, nullable=True)
    paid_at: Mapped[datetime | None] = mapped_column(nullable=True)


class WebhookEvent(Base):
    __tablename__ = "webhook_events"

    id: Mapped[str] = mapped_column(String, primary_key=True, default=lambda: str(uuid.uuid4()))
    provider_name: Mapped[str] = mapped_column(String(50), nullable=False)
    event_type: Mapped[str] = mapped_column(String(100), nullable=False)
    event_ref: Mapped[str | None] = mapped_column(String(200), nullable=True)
    payload_json: Mapped[str] = mapped_column(Text, nullable=False)
    processed: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    processed_at: Mapped[datetime | None] = mapped_column(nullable=True)
    created_at: Mapped[datetime] = mapped_column(default=lambda: datetime.utcnow())
```

- [ ] **Step 2: Verify Python parses the models without error**

```bash
python -c "from domains.payment.models import VenuePaymentAccount, PaymentIntent, PaymentIntentClaim, Payment, WebhookEvent; print('models OK')"
```

Expected: `models OK`

- [ ] **Step 3: Commit**

```bash
git add domains/payment/models.py
git commit -m "feat: add VenuePaymentAccount and PaymentIntentClaim models, update PaymentIntent fields"
```

---

## Task 6: Migration 005 — Create venue_payment_accounts

**Files:**
- Create: `alembic/versions/005_add_venue_payment_accounts.py`

- [ ] **Step 1: Create the migration file**

```python
"""Add venue_payment_accounts table

Revision ID: 005
Revises: 004
Create Date: 2026-04-20 00:00:00.000000

"""
from alembic import op
import sqlalchemy as sa

revision = '005'
down_revision = '004'
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        'venue_payment_accounts',
        sa.Column('id', sa.String(), nullable=False),
        sa.Column('venue_id', sa.String(), nullable=False),
        sa.Column('provider_name', sa.String(50), nullable=False),
        sa.Column('display_name', sa.String(200), nullable=False),
        sa.Column('is_active', sa.Boolean(), nullable=False, server_default='true'),
        sa.Column('environment', sa.String(20), nullable=False, server_default='sandbox'),
        sa.Column('credentials_json', sa.Text(), nullable=True),
        sa.Column('created_at', sa.DateTime(timezone=True), nullable=False),
        sa.Column('updated_at', sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(['venue_id'], ['venues.id']),
        sa.PrimaryKeyConstraint('id'),
    )
    op.create_index('ix_venue_payment_accounts_venue_id', 'venue_payment_accounts', ['venue_id'])


def downgrade() -> None:
    op.drop_index('ix_venue_payment_accounts_venue_id', table_name='venue_payment_accounts')
    op.drop_table('venue_payment_accounts')
```

- [ ] **Step 2: Run the migration**

```bash
alembic upgrade 005
```

Expected: `Running upgrade 004 -> 005`

- [ ] **Step 3: Commit**

```bash
git add alembic/versions/005_add_venue_payment_accounts.py
git commit -m "feat: migration 005 - add venue_payment_accounts table"
```

---

## Task 7: Migration 006 — Extend payment_intents

**Files:**
- Create: `alembic/versions/006_extend_payment_intents.py`

> **Dev note:** This migration adds `venue_id`, `check_id`, and `method` as NOT NULL columns. If you have existing rows in `payment_intents`, run `TRUNCATE payment_intents CASCADE;` in psql before running this migration.

- [ ] **Step 1: Create the migration file**

```python
"""Extend payment_intents: add columns, rename columns, drop claim_ids_json

Revision ID: 006
Revises: 005
Create Date: 2026-04-20 00:00:00.000000

"""
from alembic import op
import sqlalchemy as sa

revision = '006'
down_revision = '005'
branch_labels = None
depends_on = None


def upgrade() -> None:
    # Rename columns for naming consistency
    op.alter_column('payment_intents', 'table_session_id', new_column_name='session_id')
    op.alter_column('payment_intents', 'provider', new_column_name='provider_name')
    op.alter_column('payment_intents', 'provider_intent_ref', new_column_name='provider_payment_id')

    # Add new required columns (add nullable first, then tighten if data exists)
    op.add_column('payment_intents', sa.Column('venue_id', sa.String(), nullable=True))
    op.add_column('payment_intents', sa.Column('check_id', sa.String(), nullable=True))
    op.add_column('payment_intents', sa.Column(
        'method', sa.String(20), nullable=False, server_default='online_card'
    ))
    op.add_column('payment_intents', sa.Column('expires_at', sa.DateTime(timezone=True), nullable=True))

    # Add FK constraints for new columns
    op.create_foreign_key(
        'fk_payment_intents_venue_id', 'payment_intents', 'venues', ['venue_id'], ['id']
    )
    op.create_foreign_key(
        'fk_payment_intents_check_id', 'payment_intents', 'checks', ['check_id'], ['id']
    )

    # Update Numeric precision for amount
    op.alter_column('payment_intents', 'amount', type_=sa.Numeric(12, 2), existing_nullable=False)

    # Drop the legacy JSON blob
    op.drop_column('payment_intents', 'claim_ids_json')

    # Rename payment_url column stays as-is, provider_name already nullable (make explicit)
    op.alter_column('payment_intents', 'provider_name', nullable=True)


def downgrade() -> None:
    op.add_column('payment_intents', sa.Column('claim_ids_json', sa.Text(), nullable=True, server_default='[]'))
    op.drop_constraint('fk_payment_intents_check_id', 'payment_intents', type_='foreignkey')
    op.drop_constraint('fk_payment_intents_venue_id', 'payment_intents', type_='foreignkey')
    op.drop_column('payment_intents', 'expires_at')
    op.drop_column('payment_intents', 'method')
    op.drop_column('payment_intents', 'check_id')
    op.drop_column('payment_intents', 'venue_id')
    op.alter_column('payment_intents', 'provider_payment_id', new_column_name='provider_intent_ref')
    op.alter_column('payment_intents', 'provider_name', new_column_name='provider')
    op.alter_column('payment_intents', 'session_id', new_column_name='table_session_id')
```

- [ ] **Step 2: Run the migration**

```bash
alembic upgrade 006
```

Expected: `Running upgrade 005 -> 006`

- [ ] **Step 3: Commit**

```bash
git add alembic/versions/006_extend_payment_intents.py
git commit -m "feat: migration 006 - extend payment_intents with venue_id, check_id, method; rename columns; drop claim_ids_json"
```

---

## Task 8: Migration 007 — Create payment_intent_claims

**Files:**
- Create: `alembic/versions/007_add_payment_intent_claims.py`

- [ ] **Step 1: Create the migration file**

```python
"""Add payment_intent_claims join table

Revision ID: 007
Revises: 006
Create Date: 2026-04-20 00:00:00.000000

"""
from alembic import op
import sqlalchemy as sa

revision = '007'
down_revision = '006'
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        'payment_intent_claims',
        sa.Column('id', sa.String(), nullable=False),
        sa.Column('payment_intent_id', sa.String(), nullable=False),
        sa.Column('split_claim_id', sa.String(), nullable=False),
        sa.Column('amount', sa.Numeric(12, 2), nullable=False),
        sa.ForeignKeyConstraint(
            ['payment_intent_id'], ['payment_intents.id'], ondelete='CASCADE'
        ),
        sa.ForeignKeyConstraint(
            ['split_claim_id'], ['split_claims.id'], ondelete='RESTRICT'
        ),
        sa.PrimaryKeyConstraint('id'),
        sa.UniqueConstraint('payment_intent_id', 'split_claim_id', name='uq_pic_intent_claim'),
    )
    op.create_index('ix_pic_payment_intent_id', 'payment_intent_claims', ['payment_intent_id'])


def downgrade() -> None:
    op.drop_index('ix_pic_payment_intent_id', table_name='payment_intent_claims')
    op.drop_table('payment_intent_claims')
```

- [ ] **Step 2: Run the migration**

```bash
alembic upgrade 007
```

Expected: `Running upgrade 006 -> 007`

- [ ] **Step 3: Verify full migration chain**

```bash
alembic current
```

Expected: `007 (head)`

- [ ] **Step 4: Commit**

```bash
git add alembic/versions/007_add_payment_intent_claims.py
git commit -m "feat: migration 007 - add payment_intent_claims join table with cascade delete and unique constraint"
```

---

## Task 9: Update repository layer

**Files:**
- Modify: `domains/payment/repository.py`

- [ ] **Step 1: Replace `domains/payment/repository.py` entirely**

```python
import json
from datetime import datetime
from decimal import Decimal

from sqlalchemy import select, update
from sqlalchemy.ext.asyncio import AsyncSession

from domains.payment.models import (
    Payment,
    PaymentIntent,
    PaymentIntentClaim,
    VenuePaymentAccount,
    WebhookEvent,
)
from domains.split.models import SplitClaim


class VenuePaymentAccountRepository:
    def __init__(self, db: AsyncSession):
        self.db = db

    async def get_active_for_venue(self, venue_id: str) -> VenuePaymentAccount | None:
        result = await self.db.execute(
            select(VenuePaymentAccount).where(
                VenuePaymentAccount.venue_id == venue_id,
                VenuePaymentAccount.is_active == True,
            )
        )
        return result.scalar_one_or_none()

    async def create(self, **kwargs) -> VenuePaymentAccount:
        account = VenuePaymentAccount(**kwargs)
        self.db.add(account)
        await self.db.flush()
        return account

    async def deactivate_all_for_venue(self, venue_id: str):
        await self.db.execute(
            update(VenuePaymentAccount)
            .where(VenuePaymentAccount.venue_id == venue_id)
            .values(is_active=False, updated_at=datetime.utcnow())
        )

    async def list_for_venue(self, venue_id: str) -> list[VenuePaymentAccount]:
        result = await self.db.execute(
            select(VenuePaymentAccount)
            .where(VenuePaymentAccount.venue_id == venue_id)
            .order_by(VenuePaymentAccount.created_at.desc())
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

    async def get_by_provider_payment_id(self, provider_payment_id: str) -> PaymentIntent | None:
        result = await self.db.execute(
            select(PaymentIntent).where(
                PaymentIntent.provider_payment_id == provider_payment_id
            )
        )
        return result.scalar_one_or_none()

    async def get_by_venue_and_id(self, venue_id: str, intent_id: str) -> PaymentIntent | None:
        result = await self.db.execute(
            select(PaymentIntent).where(
                PaymentIntent.id == intent_id,
                PaymentIntent.venue_id == venue_id,
            )
        )
        return result.scalar_one_or_none()

    async def list_pending_pos_for_venue(self, venue_id: str) -> list[PaymentIntent]:
        result = await self.db.execute(
            select(PaymentIntent).where(
                PaymentIntent.venue_id == venue_id,
                PaymentIntent.method == "pos_terminal",
                PaymentIntent.status == "awaiting_pos",
            ).order_by(PaymentIntent.created_at.desc())
        )
        return list(result.scalars().all())

    async def update_status(self, intent_id: str, status: str):
        await self.db.execute(
            update(PaymentIntent)
            .where(PaymentIntent.id == intent_id)
            .values(status=status, updated_at=datetime.utcnow())
        )

    async def list_for_session(self, session_id: str) -> list[PaymentIntent]:
        result = await self.db.execute(
            select(PaymentIntent).where(PaymentIntent.session_id == session_id)
        )
        return list(result.scalars().all())


class PaymentIntentClaimRepository:
    def __init__(self, db: AsyncSession):
        self.db = db

    async def create_bulk(self, intent_id: str, claims: list[SplitClaim]):
        for claim in claims:
            pic = PaymentIntentClaim(
                payment_intent_id=intent_id,
                split_claim_id=claim.id,
                amount=Decimal(str(claim.amount)),
            )
            self.db.add(pic)
        await self.db.flush()

    async def get_claim_ids_for_intent(self, intent_id: str) -> list[str]:
        result = await self.db.execute(
            select(PaymentIntentClaim.split_claim_id).where(
                PaymentIntentClaim.payment_intent_id == intent_id
            )
        )
        return list(result.scalars().all())

    async def get_claims_for_intent(self, intent_id: str) -> list[PaymentIntentClaim]:
        result = await self.db.execute(
            select(PaymentIntentClaim).where(
                PaymentIntentClaim.payment_intent_id == intent_id
            )
        )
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

    async def create(
        self, provider_name: str, event_type: str, event_ref: str | None, payload: dict
    ) -> WebhookEvent:
        event = WebhookEvent(
            provider_name=provider_name,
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
            .values(processed=True, processed_at=datetime.utcnow())
        )
```

- [ ] **Step 2: Verify Python parses the repository without error**

```bash
python -c "from domains.payment.repository import VenuePaymentAccountRepository, PaymentIntentClaimRepository, PaymentIntentRepository; print('repo OK')"
```

Expected: `repo OK`

- [ ] **Step 3: Commit**

```bash
git add domains/payment/repository.py
git commit -m "feat: add VenuePaymentAccountRepository and PaymentIntentClaimRepository; update PaymentIntentRepository"
```

---

## Task 10: Update payment schemas

**Files:**
- Modify: `domains/payment/schemas.py`

- [ ] **Step 1: Replace `domains/payment/schemas.py` entirely**

```python
from datetime import datetime
from typing import Literal

from pydantic import BaseModel, field_validator


class CreatePaymentIntentRequest(BaseModel):
    customer_session_token: str
    claim_ids: list[str]
    method: Literal["online_card", "pos_terminal"]
    return_url: str = "http://localhost:5173/payment/result"

    @field_validator("claim_ids")
    @classmethod
    def claim_ids_not_empty(cls, v: list[str]) -> list[str]:
        if not v:
            raise ValueError("claim_ids must not be empty")
        return v


class PaymentIntentRead(BaseModel):
    model_config = {"from_attributes": True}
    id: str
    amount: float
    currency: str
    method: str
    status: str
    payment_url: str | None = None
    message: str | None = None


class UpsertVenuePaymentAccountRequest(BaseModel):
    provider_name: Literal["mock", "iyzico"]
    display_name: str
    environment: Literal["sandbox", "production"] = "sandbox"
    credentials_json: str | None = None


class VenuePaymentAccountRead(BaseModel):
    model_config = {"from_attributes": True}
    id: str
    provider_name: str
    display_name: str
    is_active: bool
    environment: str
    created_at: datetime
    updated_at: datetime


class PaymentRead(BaseModel):
    model_config = {"from_attributes": True}
    id: str
    amount: float
    currency: str
    status: str
    paid_at: datetime | None = None
```

- [ ] **Step 2: Verify Python parses the schemas without error**

```bash
python -c "from domains.payment.schemas import CreatePaymentIntentRequest, VenuePaymentAccountRead, PaymentIntentRead; print('schemas OK')"
```

Expected: `schemas OK`

- [ ] **Step 3: Commit**

```bash
git add domains/payment/schemas.py
git commit -m "feat: update payment schemas with method field, VenuePaymentAccountRead, claim_ids validation"
```

---

## Task 11: Rewrite PaymentService (with VenuePaymentAccountService and adapter factory)

**Files:**
- Modify: `domains/payment/service.py`
- Test: `tests/test_payment.py`

- [ ] **Step 1: Add failing service tests to `tests/test_payment.py`**

Append to `tests/test_payment.py`:

```python
import pytest
from unittest.mock import AsyncMock, MagicMock
from decimal import Decimal

from core.exceptions import NoPaymentAccountError
from domains.payment.service import VenuePaymentAccountService, get_payment_adapter
from domains.payment.models import VenuePaymentAccount
from domains.payment.adapters.mock import MockPaymentAdapter
from domains.payment.adapters.iyzico import IyzicoAdapter


@pytest.mark.asyncio
async def test_venue_payment_account_service_raises_when_no_account():
    svc = VenuePaymentAccountService(db=AsyncMock())
    svc.account_repo = AsyncMock()
    svc.account_repo.get_active_for_venue.return_value = None

    with pytest.raises(NoPaymentAccountError):
        await svc.get_active_account("venue-123")


@pytest.mark.asyncio
async def test_venue_payment_account_service_returns_account():
    account = VenuePaymentAccount()
    account.id = "acc-1"
    account.provider_name = "mock"
    account.is_active = True

    svc = VenuePaymentAccountService(db=AsyncMock())
    svc.account_repo = AsyncMock()
    svc.account_repo.get_active_for_venue.return_value = account

    result = await svc.get_active_account("venue-123")
    assert result.id == "acc-1"


def test_get_payment_adapter_returns_mock():
    account = VenuePaymentAccount()
    account.provider_name = "mock"
    account.credentials_json = "{}"

    adapter = get_payment_adapter(account)
    assert isinstance(adapter, MockPaymentAdapter)


def test_get_payment_adapter_returns_iyzico():
    account = VenuePaymentAccount()
    account.provider_name = "iyzico"
    account.credentials_json = '{"api_key": "k", "secret_key": "s", "base_url": "https://sandbox-api.iyzipay.com"}'

    adapter = get_payment_adapter(account)
    assert isinstance(adapter, IyzicoAdapter)
    assert adapter.api_key == "k"
    assert adapter.secret_key == "s"


@pytest.mark.asyncio
async def test_venue_payment_account_upsert_deactivates_existing():
    svc = VenuePaymentAccountService(db=AsyncMock())
    svc.account_repo = AsyncMock()

    new_account = VenuePaymentAccount()
    new_account.id = "acc-new"
    svc.account_repo.create.return_value = new_account

    from domains.payment.schemas import UpsertVenuePaymentAccountRequest
    data = UpsertVenuePaymentAccountRequest(
        provider_name="mock",
        display_name="Test",
        environment="sandbox",
    )
    result = await svc.upsert_account("venue-123", data)
    svc.account_repo.deactivate_all_for_venue.assert_called_once_with("venue-123")
    svc.account_repo.create.assert_called_once()
    assert result.id == "acc-new"
```

- [ ] **Step 2: Run tests to verify they fail**

```bash
python -m pytest tests/test_payment.py -k "venue_payment_account or get_payment_adapter" -v
```

Expected: `ImportError: cannot import name 'VenuePaymentAccountService'`

- [ ] **Step 3: Replace `domains/payment/service.py` entirely**

```python
import json
import logging
from datetime import datetime
from decimal import Decimal

from sqlalchemy.ext.asyncio import AsyncSession

from core.exceptions import NotFoundError, NoPaymentAccountError, PaymentError, UnauthorizedError
from core.websocket import manager
from domains.payment.adapters.base import PaymentAdapter
from domains.payment.models import VenuePaymentAccount
from domains.payment.repository import (
    PaymentIntentClaimRepository,
    PaymentIntentRepository,
    PaymentRepository,
    VenuePaymentAccountRepository,
    WebhookEventRepository,
)
from domains.payment.schemas import CreatePaymentIntentRequest, UpsertVenuePaymentAccountRequest
from domains.session.repository import CustomerSessionRepository, TableSessionRepository
from domains.split.repository import CheckRepository, SplitClaimRepository
from domains.split.service import SplitService

logger = logging.getLogger(__name__)


def get_payment_adapter(account: VenuePaymentAccount) -> PaymentAdapter:
    credentials = json.loads(account.credentials_json or "{}")
    if account.provider_name == "iyzico":
        from domains.payment.adapters.iyzico import IyzicoAdapter
        return IyzicoAdapter(credentials)
    from domains.payment.adapters.mock import MockPaymentAdapter
    return MockPaymentAdapter(credentials)


class VenuePaymentAccountService:
    def __init__(self, db: AsyncSession):
        self.db = db
        self.account_repo = VenuePaymentAccountRepository(db)

    async def get_active_account(self, venue_id: str) -> VenuePaymentAccount:
        account = await self.account_repo.get_active_for_venue(venue_id)
        if not account:
            raise NoPaymentAccountError()
        return account

    async def upsert_account(
        self, venue_id: str, data: UpsertVenuePaymentAccountRequest
    ) -> VenuePaymentAccount:
        await self.account_repo.deactivate_all_for_venue(venue_id)
        account = await self.account_repo.create(
            venue_id=venue_id,
            provider_name=data.provider_name,
            display_name=data.display_name,
            environment=data.environment,
            credentials_json=data.credentials_json,
            is_active=True,
        )
        return account

    async def list_accounts(self, venue_id: str) -> list[VenuePaymentAccount]:
        return await self.account_repo.list_for_venue(venue_id)


class PaymentService:
    def __init__(self, db: AsyncSession):
        self.db = db
        self.intent_repo = PaymentIntentRepository(db)
        self.intent_claim_repo = PaymentIntentClaimRepository(db)
        self.payment_repo = PaymentRepository(db)
        self.webhook_repo = WebhookEventRepository(db)
        self.claim_repo = SplitClaimRepository(db)
        self.check_repo = CheckRepository(db)
        self.customer_repo = CustomerSessionRepository(db)
        self.session_repo = TableSessionRepository(db)
        self.account_repo = VenuePaymentAccountRepository(db)
        self.account_service = VenuePaymentAccountService(db)

    async def create_payment_intent(
        self, session_id: str, data: CreatePaymentIntentRequest
    ):
        cs = await self.customer_repo.get_by_token(data.customer_session_token)
        if not cs or cs.table_session_id != session_id:
            raise NotFoundError("CustomerSession")

        table_session = await self.session_repo.get_by_id(session_id)
        if not table_session:
            raise NotFoundError("TableSession")
        venue_id = table_session.venue_id

        check = await self.check_repo.get_by_session_id(session_id)
        if not check:
            raise NotFoundError("Check")

        claims = await self.claim_repo.get_by_ids(data.claim_ids)
        if not claims:
            raise PaymentError("No valid claims found")
        if len(claims) != len(data.claim_ids):
            raise PaymentError("One or more claim IDs are invalid")

        for claim in claims:
            if claim.status not in ("reserved", "payment_pending"):
                raise PaymentError(f"Claim {claim.id} is not in a payable state (status: {claim.status})")

        account = await self.account_service.get_active_account(venue_id)
        total = sum(Decimal(str(c.amount)) for c in claims)

        provider_payment_id = None
        payment_url = None
        status = "pending"

        if data.method == "online_card":
            adapter = get_payment_adapter(account)
            result = await adapter.create_payment_intent(
                amount=total,
                currency="TRY",
                return_url=data.return_url,
                metadata={"session_id": session_id, "claim_ids": data.claim_ids},
            )
            provider_payment_id = result["provider_payment_id"]
            payment_url = result.get("payment_url")
            status = "pending"
        else:
            status = "awaiting_pos"

        intent = await self.intent_repo.create(
            venue_id=venue_id,
            session_id=session_id,
            check_id=check.id,
            customer_session_id=cs.id,
            amount=float(total),
            currency="TRY",
            method=data.method,
            provider_name=account.provider_name if data.method == "online_card" else None,
            provider_payment_id=provider_payment_id,
            payment_url=payment_url,
            return_url=data.return_url if data.method == "online_card" else None,
            status=status,
        )

        await self.intent_claim_repo.create_bulk(intent.id, claims)

        for claim in claims:
            await self.claim_repo.update_status(claim.id, "payment_pending")

        return intent

    async def confirm_pos_payment(self, intent_id: str, requesting_venue_id: str):
        intent = await self.intent_repo.get_by_venue_and_id(requesting_venue_id, intent_id)
        if not intent:
            raise NotFoundError("PaymentIntent")
        if intent.method != "pos_terminal":
            raise PaymentError("Intent is not a POS terminal payment")
        if intent.status != "awaiting_pos":
            raise PaymentError(f"Cannot confirm intent with status '{intent.status}'")

        await self.intent_repo.update_status(intent.id, "paid")

        claim_ids = await self.intent_claim_repo.get_claim_ids_for_intent(intent.id)
        split_service = SplitService(self.db)
        await split_service.confirm_claims_paid(claim_ids, intent.check_id)

        await manager.broadcast_to_session(
            intent.session_id,
            "payment.succeeded",
            {"amount": float(intent.amount), "intent_id": intent.id},
        )
        return intent

    async def cancel_pos_request(self, intent_id: str, requesting_venue_id: str):
        intent = await self.intent_repo.get_by_venue_and_id(requesting_venue_id, intent_id)
        if not intent:
            raise NotFoundError("PaymentIntent")
        if intent.method != "pos_terminal":
            raise PaymentError("Intent is not a POS terminal payment")
        if intent.status != "awaiting_pos":
            raise PaymentError(f"Cannot cancel intent with status '{intent.status}'")

        await self.intent_repo.update_status(intent.id, "cancelled")

        claim_ids = await self.intent_claim_repo.get_claim_ids_for_intent(intent.id)
        for cid in claim_ids:
            await self.claim_repo.update_status(cid, "reserved")

        return intent

    async def handle_webhook(
        self, provider_name: str, payload: dict, signature: str
    ) -> dict:
        provider_payment_id = payload.get("ref") or payload.get("token") or payload.get("paymentId", "")

        intent = await self.intent_repo.get_by_provider_payment_id(provider_payment_id)
        if intent:
            account = await self.account_repo.get_active_for_venue(intent.venue_id)
            if account:
                adapter = get_payment_adapter(account)
                if not adapter.verify_webhook_signature(
                    json.dumps(payload).encode(), signature
                ):
                    raise PaymentError("Invalid webhook signature")

        webhook_event = await self.webhook_repo.create(
            provider_name=provider_name,
            event_type="callback",
            event_ref=provider_payment_id,
            payload=payload,
        )

        if await self.webhook_repo.is_already_processed(provider_payment_id):
            return {"status": "already_processed"}

        if not intent:
            return {"status": "intent_not_found"}

        account = await self.account_repo.get_active_for_venue(intent.venue_id)
        if not account:
            return {"status": "no_payment_account"}

        adapter = get_payment_adapter(account)
        normalized = await adapter.parse_callback(payload)

        if abs(float(normalized["amount"]) - float(intent.amount)) > 0.01:
            logger.warning(
                "Callback amount mismatch: expected %s, got %s for intent %s",
                intent.amount, normalized["amount"], intent.id,
            )

        if normalized["status"] == "paid":
            await self.intent_repo.update_status(intent.id, "paid")
            await self.payment_repo.create(
                payment_intent_id=intent.id,
                provider_payment_ref=provider_payment_id,
                amount=float(normalized["amount"]),
                currency="TRY",
                status="paid",
                paid_at=datetime.utcnow(),
            )
            claim_ids = await self.intent_claim_repo.get_claim_ids_for_intent(intent.id)
            split_service = SplitService(self.db)
            await split_service.confirm_claims_paid(claim_ids, intent.check_id)
            await manager.broadcast_to_session(
                intent.session_id,
                "payment.succeeded",
                {"amount": float(normalized["amount"]), "intent_id": intent.id},
            )
        else:
            await self.intent_repo.update_status(intent.id, "failed")
            claim_ids = await self.intent_claim_repo.get_claim_ids_for_intent(intent.id)
            for cid in claim_ids:
                await self.claim_repo.update_status(cid, "failed")
            await manager.broadcast_to_session(
                intent.session_id, "payment.failed", {"intent_id": intent.id}
            )

        await self.webhook_repo.mark_processed(webhook_event.id)
        return {"status": "processed"}

    async def get_intent(self, intent_id: str):
        intent = await self.intent_repo.get_by_id(intent_id)
        if not intent:
            raise NotFoundError("PaymentIntent")
        return intent

    async def list_pending_pos_requests(self, venue_id: str) -> list:
        return await self.intent_repo.list_pending_pos_for_venue(venue_id)
```

- [ ] **Step 4: Run service tests**

```bash
python -m pytest tests/test_payment.py -k "venue_payment_account or get_payment_adapter" -v
```

Expected: all `PASSED`

- [ ] **Step 5: Commit**

```bash
git add domains/payment/service.py
git commit -m "feat: rewrite PaymentService with venue-scoped adapter factory, online_card and pos_terminal flows, POS confirm/cancel"
```

---

## Task 12: Add payment flow service tests

**Files:**
- Test: `tests/test_payment.py`

- [ ] **Step 1: Add failing online card, POS flow, and webhook tests to `tests/test_payment.py`**

Append to `tests/test_payment.py`:

```python
from unittest.mock import patch, AsyncMock, MagicMock
from domains.payment.service import PaymentService
from domains.payment.models import PaymentIntent, VenuePaymentAccount
from domains.payment.schemas import CreatePaymentIntentRequest
from domains.split.models import SplitClaim, Check


def _make_customer_session(session_id="sess-1"):
    cs = MagicMock()
    cs.id = "cs-1"
    cs.table_session_id = session_id
    return cs


def _make_table_session(venue_id="venue-1"):
    ts = MagicMock()
    ts.id = "sess-1"
    ts.venue_id = venue_id
    return ts


def _make_check(check_id="check-1"):
    check = MagicMock()
    check.id = check_id
    return check


def _make_claim(claim_id: str, amount: float, status: str = "reserved"):
    claim = MagicMock(spec=SplitClaim)
    claim.id = claim_id
    claim.amount = amount
    claim.status = status
    return claim


def _make_venue_account(provider_name: str = "mock"):
    account = VenuePaymentAccount()
    account.id = "acc-1"
    account.venue_id = "venue-1"
    account.provider_name = provider_name
    account.credentials_json = "{}"
    account.is_active = True
    account.environment = "sandbox"
    return account


def _make_payment_service():
    svc = PaymentService(db=AsyncMock())
    svc.intent_repo = AsyncMock()
    svc.intent_claim_repo = AsyncMock()
    svc.payment_repo = AsyncMock()
    svc.webhook_repo = AsyncMock()
    svc.claim_repo = AsyncMock()
    svc.check_repo = AsyncMock()
    svc.customer_repo = AsyncMock()
    svc.session_repo = AsyncMock()
    svc.account_repo = AsyncMock()
    svc.account_service = AsyncMock()
    return svc


@pytest.mark.asyncio
async def test_create_payment_intent_online_card_returns_payment_url():
    svc = _make_payment_service()
    svc.customer_repo.get_by_token.return_value = _make_customer_session()
    svc.session_repo.get_by_id.return_value = _make_table_session()
    svc.check_repo.get_by_session_id.return_value = _make_check()
    claims = [_make_claim("claim-1", 100.0), _make_claim("claim-2", 50.0)]
    svc.claim_repo.get_by_ids.return_value = claims
    svc.account_service.get_active_account.return_value = _make_venue_account("mock")

    intent = MagicMock()
    intent.id = "intent-1"
    intent.payment_url = "/api/v1/mock-payment?ref=mock_abc123"
    intent.status = "pending"
    intent.amount = 150.0
    intent.method = "online_card"
    svc.intent_repo.create.return_value = intent

    data = CreatePaymentIntentRequest(
        customer_session_token="tok-123",
        claim_ids=["claim-1", "claim-2"],
        method="online_card",
        return_url="http://localhost/return",
    )
    result = await svc.create_payment_intent("sess-1", data)

    assert result.status == "pending"
    assert result.payment_url is not None
    svc.intent_claim_repo.create_bulk.assert_called_once()
    assert svc.claim_repo.update_status.call_count == 2


@pytest.mark.asyncio
async def test_create_payment_intent_pos_terminal_returns_awaiting_pos():
    svc = _make_payment_service()
    svc.customer_repo.get_by_token.return_value = _make_customer_session()
    svc.session_repo.get_by_id.return_value = _make_table_session()
    svc.check_repo.get_by_session_id.return_value = _make_check()
    svc.claim_repo.get_by_ids.return_value = [_make_claim("claim-1", 200.0)]
    svc.account_service.get_active_account.return_value = _make_venue_account("mock")

    intent = MagicMock()
    intent.id = "intent-2"
    intent.status = "awaiting_pos"
    intent.payment_url = None
    intent.amount = 200.0
    intent.method = "pos_terminal"
    svc.intent_repo.create.return_value = intent

    data = CreatePaymentIntentRequest(
        customer_session_token="tok-123",
        claim_ids=["claim-1"],
        method="pos_terminal",
        return_url="http://localhost/return",
    )
    result = await svc.create_payment_intent("sess-1", data)

    assert result.status == "awaiting_pos"
    assert result.payment_url is None
    create_call_kwargs = svc.intent_repo.create.call_args.kwargs
    assert create_call_kwargs["provider_name"] is None


@pytest.mark.asyncio
async def test_create_payment_intent_fails_without_payment_account():
    svc = _make_payment_service()
    svc.customer_repo.get_by_token.return_value = _make_customer_session()
    svc.session_repo.get_by_id.return_value = _make_table_session()
    svc.check_repo.get_by_session_id.return_value = _make_check()
    svc.claim_repo.get_by_ids.return_value = [_make_claim("claim-1", 100.0)]
    svc.account_service.get_active_account.side_effect = NoPaymentAccountError()

    data = CreatePaymentIntentRequest(
        customer_session_token="tok-123",
        claim_ids=["claim-1"],
        method="online_card",
        return_url="http://localhost/return",
    )
    with pytest.raises(NoPaymentAccountError):
        await svc.create_payment_intent("sess-1", data)


@pytest.mark.asyncio
async def test_create_payment_intent_fails_with_empty_claim_ids():
    with pytest.raises(Exception):
        CreatePaymentIntentRequest(
            customer_session_token="tok",
            claim_ids=[],
            method="online_card",
            return_url="http://localhost/return",
        )


@pytest.mark.asyncio
async def test_confirm_pos_payment_marks_intent_paid_and_confirms_claims():
    svc = _make_payment_service()

    intent = MagicMock()
    intent.id = "intent-3"
    intent.method = "pos_terminal"
    intent.status = "awaiting_pos"
    intent.venue_id = "venue-1"
    intent.session_id = "sess-1"
    intent.check_id = "check-1"
    intent.amount = Decimal("200.00")
    svc.intent_repo.get_by_venue_and_id.return_value = intent
    svc.intent_claim_repo.get_claim_ids_for_intent.return_value = ["claim-1"]

    with patch("domains.payment.service.SplitService") as MockSplitService:
        mock_split = AsyncMock()
        MockSplitService.return_value = mock_split
        result = await svc.confirm_pos_payment("intent-3", "venue-1")

    svc.intent_repo.update_status.assert_called_once_with("intent-3", "paid")
    mock_split.confirm_claims_paid.assert_called_once_with(["claim-1"], "check-1")


@pytest.mark.asyncio
async def test_confirm_pos_payment_rejects_wrong_venue():
    svc = _make_payment_service()
    svc.intent_repo.get_by_venue_and_id.return_value = None

    with pytest.raises(NotFoundError):
        await svc.confirm_pos_payment("intent-3", "wrong-venue")


@pytest.mark.asyncio
async def test_confirm_pos_rejects_non_pos_intent():
    svc = _make_payment_service()
    intent = MagicMock()
    intent.method = "online_card"
    intent.status = "pending"
    svc.intent_repo.get_by_venue_and_id.return_value = intent

    with pytest.raises(PaymentError):
        await svc.confirm_pos_payment("intent-1", "venue-1")


@pytest.mark.asyncio
async def test_cancel_pos_request_releases_claims():
    svc = _make_payment_service()

    intent = MagicMock()
    intent.id = "intent-4"
    intent.method = "pos_terminal"
    intent.status = "awaiting_pos"
    intent.venue_id = "venue-1"
    svc.intent_repo.get_by_venue_and_id.return_value = intent
    svc.intent_claim_repo.get_claim_ids_for_intent.return_value = ["claim-1", "claim-2"]

    await svc.cancel_pos_request("intent-4", "venue-1")

    svc.intent_repo.update_status.assert_called_once_with("intent-4", "cancelled")
    assert svc.claim_repo.update_status.call_count == 2
    calls = [c.args for c in svc.claim_repo.update_status.call_args_list]
    assert all(status == "reserved" for _, status in calls)


@pytest.mark.asyncio
async def test_handle_webhook_confirms_claims_on_paid():
    svc = _make_payment_service()

    intent = MagicMock()
    intent.id = "intent-5"
    intent.venue_id = "venue-1"
    intent.session_id = "sess-1"
    intent.check_id = "check-1"
    intent.amount = Decimal("100.00")
    svc.intent_repo.get_by_provider_payment_id.return_value = intent
    svc.account_repo.get_active_for_venue.return_value = _make_venue_account("mock")
    svc.webhook_repo.create.return_value = MagicMock(id="wh-1")
    svc.webhook_repo.is_already_processed.return_value = False
    svc.intent_claim_repo.get_claim_ids_for_intent.return_value = ["claim-1"]

    payload = {"ref": "mock_abc123", "action": "pay"}

    with patch("domains.payment.service.SplitService") as MockSplitService:
        mock_split = AsyncMock()
        MockSplitService.return_value = mock_split

        # Pre-populate mock adapter store
        from domains.payment.adapters.mock import MockPaymentAdapter
        adapter = MockPaymentAdapter({})
        adapter._store["mock_abc123"] = {
            "status": "pending", "amount": "100.00", "currency": "TRY",
            "return_url": "", "metadata": {}, "created_at": ""
        }

        with patch("domains.payment.service.get_payment_adapter", return_value=adapter):
            result = await svc.handle_webhook("mock", payload, "")

    assert result["status"] == "processed"
    svc.intent_repo.update_status.assert_called_once_with("intent-5", "paid")
    mock_split.confirm_claims_paid.assert_called_once_with(["claim-1"], "check-1")


@pytest.mark.asyncio
async def test_handle_webhook_is_idempotent():
    svc = _make_payment_service()

    intent = MagicMock()
    intent.id = "intent-6"
    intent.venue_id = "venue-1"
    svc.intent_repo.get_by_provider_payment_id.return_value = intent
    svc.account_repo.get_active_for_venue.return_value = _make_venue_account("mock")
    svc.webhook_repo.create.return_value = MagicMock(id="wh-2")
    svc.webhook_repo.is_already_processed.return_value = True

    result = await svc.handle_webhook("mock", {"ref": "mock_dup123"}, "")
    assert result["status"] == "already_processed"
    svc.intent_repo.update_status.assert_not_called()


from core.exceptions import NotFoundError, PaymentError
```

- [ ] **Step 2: Run all payment tests**

```bash
python -m pytest tests/test_payment.py -v
```

Expected: all `PASSED`

- [ ] **Step 3: Commit**

```bash
git add tests/test_payment.py
git commit -m "test: add comprehensive payment service tests covering online_card, pos_terminal, confirm/cancel, webhook idempotency"
```

---

## Task 13: Update payment router

**Files:**
- Modify: `domains/payment/router.py`

- [ ] **Step 1: Replace `domains/payment/router.py` entirely**

```python
from fastapi import APIRouter, Depends, Request
from fastapi.responses import HTMLResponse, RedirectResponse
from sqlalchemy.ext.asyncio import AsyncSession

from core.db import get_db
from core.security import get_current_merchant
from domains.payment.schemas import (
    CreatePaymentIntentRequest,
    PaymentIntentRead,
    UpsertVenuePaymentAccountRequest,
    VenuePaymentAccountRead,
)
from domains.payment.service import PaymentService, VenuePaymentAccountService

router = APIRouter(tags=["payment"])


def get_payment_service(db: AsyncSession = Depends(get_db)) -> PaymentService:
    return PaymentService(db)


def get_account_service(db: AsyncSession = Depends(get_db)) -> VenuePaymentAccountService:
    return VenuePaymentAccountService(db)


# ---------------------------------------------------------------------------
# Customer endpoints (no auth — identified by customer_session_token in body)
# ---------------------------------------------------------------------------

@router.post(
    "/public/sessions/{session_id}/payments/intents",
    response_model=PaymentIntentRead,
    status_code=201,
)
async def create_payment_intent(
    session_id: str,
    data: CreatePaymentIntentRequest,
    service: PaymentService = Depends(get_payment_service),
):
    intent = await service.create_payment_intent(session_id, data)
    message = None
    if intent.method == "pos_terminal":
        message = "POS talebiniz iletildi"
    return PaymentIntentRead(
        id=intent.id,
        amount=float(intent.amount),
        currency=intent.currency,
        method=intent.method,
        status=intent.status,
        payment_url=intent.payment_url,
        message=message,
    )


@router.get("/public/payments/intents/{intent_id}", response_model=PaymentIntentRead)
async def get_payment_intent(
    intent_id: str,
    service: PaymentService = Depends(get_payment_service),
):
    intent = await service.get_intent(intent_id)
    return PaymentIntentRead(
        id=intent.id,
        amount=float(intent.amount),
        currency=intent.currency,
        method=intent.method,
        status=intent.status,
        payment_url=intent.payment_url,
    )


# ---------------------------------------------------------------------------
# Webhook / callback endpoints
# ---------------------------------------------------------------------------

@router.post("/webhooks/payments/{provider_name}")
async def payment_webhook(
    provider_name: str,
    request: Request,
    service: PaymentService = Depends(get_payment_service),
):
    payload = await request.json()
    signature = request.headers.get("X-Signature", "")
    return await service.handle_webhook(provider_name, payload, signature)


# ---------------------------------------------------------------------------
# Mock payment UI (dev only)
# ---------------------------------------------------------------------------

@router.get("/mock-payment", response_class=HTMLResponse)
async def mock_payment_page(ref: str, amount: float, return_url: str = "/"):
    html = f"""
    <!DOCTYPE html>
    <html>
    <head>
        <title>PAYPER Mock Ödeme</title>
        <meta name="viewport" content="width=device-width, initial-scale=1">
        <style>
            body {{ font-family: sans-serif; max-width: 400px; margin: 60px auto; padding: 20px; text-align: center; }}
            .amount {{ font-size: 2rem; font-weight: bold; color: #16a34a; margin: 20px 0; }}
            button {{ padding: 14px 28px; border: none; border-radius: 8px; font-size: 1rem; cursor: pointer; margin: 8px; width: 100%; }}
            .pay {{ background: #16a34a; color: white; }}
            .fail {{ background: #ef4444; color: white; }}
        </style>
    </head>
    <body>
        <h2>Mock Ödeme Sayfası</h2>
        <p>Referans: <code>{ref}</code></p>
        <div class="amount">&#8378;{amount:.2f}</div>
        <form method="POST" action="/api/v1/mock-payment">
            <input type="hidden" name="ref" value="{ref}">
            <input type="hidden" name="return_url" value="{return_url}">
            <input type="hidden" name="action" value="pay">
            <button class="pay" type="submit">Ödemeyi Onayla</button>
        </form>
        <form method="POST" action="/api/v1/mock-payment">
            <input type="hidden" name="ref" value="{ref}">
            <input type="hidden" name="return_url" value="{return_url}">
            <input type="hidden" name="action" value="fail">
            <button class="fail" type="submit">Ödemeyi Reddet</button>
        </form>
        <p><small><a href="{return_url}">Geri dön</a></small></p>
    </body>
    </html>
    """
    return HTMLResponse(content=html)


@router.post("/mock-payment")
async def mock_payment_action(
    request: Request,
    service: PaymentService = Depends(get_payment_service),
):
    form = await request.form()
    ref = str(form.get("ref", ""))
    action = str(form.get("action", "pay"))
    return_url = str(form.get("return_url", "/"))

    payload = {"ref": ref, "action": action}
    await service.handle_webhook("mock", payload, "")

    sep = "&" if "?" in return_url else "?"
    outcome = "done" if action == "pay" else "failed"
    return RedirectResponse(url=f"{return_url}{sep}payment={outcome}", status_code=303)


# ---------------------------------------------------------------------------
# Merchant endpoints (JWT auth required)
# ---------------------------------------------------------------------------

@router.get(
    "/merchant/venues/{venue_id}/payment-account",
    response_model=VenuePaymentAccountRead,
)
async def get_venue_payment_account(
    venue_id: str,
    account_service: VenuePaymentAccountService = Depends(get_account_service),
    _merchant=Depends(get_current_merchant),
):
    return await account_service.get_active_account(venue_id)


@router.post(
    "/merchant/venues/{venue_id}/payment-account",
    response_model=VenuePaymentAccountRead,
    status_code=201,
)
async def upsert_venue_payment_account(
    venue_id: str,
    data: UpsertVenuePaymentAccountRequest,
    account_service: VenuePaymentAccountService = Depends(get_account_service),
    _merchant=Depends(get_current_merchant),
):
    return await account_service.upsert_account(venue_id, data)


@router.get(
    "/merchant/venues/{venue_id}/pos-requests",
    response_model=list[PaymentIntentRead],
)
async def list_pending_pos_requests(
    venue_id: str,
    service: PaymentService = Depends(get_payment_service),
    _merchant=Depends(get_current_merchant),
):
    intents = await service.list_pending_pos_requests(venue_id)
    return [
        PaymentIntentRead(
            id=i.id,
            amount=float(i.amount),
            currency=i.currency,
            method=i.method,
            status=i.status,
            payment_url=None,
        )
        for i in intents
    ]


@router.post("/merchant/payment-intents/{intent_id}/confirm-pos")
async def confirm_pos_payment(
    intent_id: str,
    service: PaymentService = Depends(get_payment_service),
    merchant=Depends(get_current_merchant),
):
    venue_id = merchant.get("venue_id") or merchant.get("sub", "")
    intent = await service.confirm_pos_payment(intent_id, venue_id)
    return {"status": "paid", "intent_id": intent.id}


@router.post("/merchant/payment-intents/{intent_id}/cancel-pos")
async def cancel_pos_request(
    intent_id: str,
    service: PaymentService = Depends(get_payment_service),
    merchant=Depends(get_current_merchant),
):
    venue_id = merchant.get("venue_id") or merchant.get("sub", "")
    intent = await service.cancel_pos_request(intent_id, venue_id)
    return {"status": "cancelled", "intent_id": intent.id}
```

> **Note on merchant JWT payload:** The `confirm-pos` and `cancel-pos` endpoints extract `venue_id` from the JWT claims. Ensure that when a merchant token is issued (in `domains/merchant/service.py`), the `venue_id` is included in the token payload. If the current JWT only has `sub` (merchant account ID), the venue ownership check in `get_by_venue_and_id` will need to be adjusted to look up the merchant's venue. For MVP, verify the JWT payload shape in `domains/merchant/service.py` and update accordingly.

- [ ] **Step 2: Verify Python parses the router without error**

```bash
python -c "from domains.payment.router import router; print('router OK')"
```

Expected: `router OK`

- [ ] **Step 3: Check merchant JWT payload shape in merchant service**

```bash
grep -n "create_access_token" "/Users/mqcbook/Desktop/APP PROJECT MD /payper/apps/api/domains/merchant/service.py"
```

Verify what keys the JWT payload contains. If `venue_id` is not included, update the token generation to include it, or adjust `confirm_pos_payment`/`cancel_pos_request` to look up venue from merchant ID.

- [ ] **Step 4: Run full test suite to verify nothing is broken**

```bash
python -m pytest tests/ -v
```

Expected: all tests `PASSED`

- [ ] **Step 5: Commit**

```bash
git add domains/payment/router.py
git commit -m "feat: update payment router with merchant payment account endpoints, POS confirm/cancel, customer method selection"
```

---

## Task 14: Verify application starts and run full test suite

- [ ] **Step 1: Verify app import compiles**

```bash
python -c "from main import app; print('app import OK')"
```

Expected: `app import OK`

- [ ] **Step 2: Run all migrations to head**

```bash
alembic upgrade head
```

Expected: `007 (head)` — no errors

- [ ] **Step 3: Run full test suite**

```bash
python -m pytest tests/ -v
```

Expected: all tests pass

- [ ] **Step 4: Verify key API docs load (if server available)**

```bash
# If running locally:
# uvicorn main:app --reload
# curl http://localhost:8000/docs → check payment endpoints appear
```

- [ ] **Step 5: Final commit**

```bash
git add -A
git status  # verify only expected files
git commit -m "feat: complete payment architecture MVP - venue-scoped config, online_card + pos_terminal methods, merchant APIs"
```

---

## Self-Review Checklist

### Spec Coverage

| Requirement | Task |
|---|---|
| VenuePaymentAccount model | Task 5, 6 |
| PaymentIntent extended model | Task 5, 7 |
| PaymentIntentClaim join table (replaces claim_ids_json) | Task 5, 8 |
| Mock adapter with credentials | Task 3 |
| Iyzico adapter scaffold with per-venue credentials | Task 4 |
| Adapter factory (merchant-scoped) | Task 11 |
| VenuePaymentAccountService (get_active, upsert, list) | Task 11 |
| NoPaymentAccountError (HTTP 402) | Task 1 |
| online_card flow — adapter → payment_url | Task 11, 12 |
| pos_terminal flow — awaiting_pos, no adapter | Task 11, 12 |
| confirm_pos_payment — merchant, claims paid | Task 11, 12 |
| cancel_pos_request — merchant, claims released | Task 11, 12 |
| handle_webhook — idempotent, amount validation | Task 11, 12 |
| claim_ids validation (non-empty, schema) | Task 10, 12 |
| credentials_json never in API responses | Task 10, 13 |
| Migrations 005, 006, 007 | Tasks 6, 7, 8 |
| Customer endpoint with method field | Task 13 |
| Merchant payment account GET/POST endpoints | Task 13 |
| Merchant POS list endpoint | Task 13 |
| POS confirm/cancel endpoints | Task 13 |
| Webhook endpoint (provider_name path param) | Task 13 |
| Test: no payment config → 402 | Task 12 |
| Test: mock online card flow | Task 12 |
| Test: POS request flow | Task 12 |
| Test: manual POS confirmation | Task 12 |
| Test: POS cancel | Task 12 |
| Test: claim state after success | Task 12 |
| Test: webhook idempotency | Task 12 |
| Test: cross-venue access rejected | Task 12 |
| Test: empty claim_ids rejected | Task 12 |

### Key naming consistency verified
- `provider_name` ✓ (models, repos, service, router, webhook path)
- `provider_payment_id` ✓ (models, repos, service)
- `session_id` ✓ (renamed from `table_session_id` in PaymentIntent)
- `VenuePaymentAccount` ✓ (no MerchantPaymentAccount anywhere)
- `payment_intent_claims` ✓ (table name, model class)
- `credentials_json` never in responses ✓ (schema excludes it)
