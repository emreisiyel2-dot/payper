# PAYPER MVP Payment Architecture Design

**Date:** 2026-04-20  
**Status:** Approved  
**Scope:** `domains/payment/` — extends existing modular monolith

---

## Business Constraints

- PAYPER does NOT hold money centrally. Payments go directly to the merchant/venue's own payment provider account.
- PAYPER is orchestration, split logic, payment initiation, and status tracking only.
- No marketplace wallet. No central settlement. No routing through a PAYPER platform account.

---

## Architecture Approach

Option A — extend the existing `domains/payment/` domain in-place.

- All payment concerns live in one domain: configuration, initiation, confirmation, webhooks, merchant management.
- `domains/pos/` remains narrowly focused on POS system integration (menu sync, check sync). It is NOT touched by this work.
- No new domain created.

---

## Data Model

### VenuePaymentAccount (new)

Venue-scoped payment provider configuration. One active account per venue at a time.

| Field | Type | Notes |
|---|---|---|
| id | String UUID PK | |
| venue_id | FK → venues.id | scoping unit — matches PosIntegration pattern |
| provider_name | String(50) | `mock` \| `iyzico` |
| display_name | String(200) | human label for merchant UI |
| is_active | Boolean | only one active per venue — enforced in service |
| environment | String(20) | `sandbox` \| `production` |
| credentials_json | Text | structured JSON per provider; never exposed in API responses |
| created_at | DateTime | |
| updated_at | DateTime | |

Credentials shape by provider:
- `mock`: `{}`
- `iyzico`: `{"api_key": "...", "secret_key": "...", "base_url": "..."}`

Service enforces: only one `is_active=True` record per `venue_id`. Upsert deactivates any existing active account before activating the new one.

---

### PaymentIntent (extended)

Changes from current model:

| Change | Detail |
|---|---|
| Add `venue_id` | FK → venues.id — enables merchant panel queries without session join |
| Add `check_id` | FK → checks.id — non-null; payment always belongs to a check |
| Add `method` | `online_card` \| `pos_terminal` |
| Add `expires_at` | DateTime nullable — for future expiry enforcement |
| Rename `provider` → `provider_name` | consistency with VenuePaymentAccount |
| Rename `provider_intent_ref` → `provider_payment_id` | cleaner naming |
| Remove `claim_ids_json` | replaced by PaymentIntentClaim join table |
| Update `status` set | see below |

Full field list:

| Field | Type | Notes |
|---|---|---|
| id | String UUID PK | |
| venue_id | FK → venues.id | |
| session_id | FK → table_sessions.id | renamed from table_session_id |
| check_id | FK → checks.id | non-null |
| customer_session_id | FK → customer_sessions.id | |
| amount | Numeric(12,2) | |
| currency | String(10) | default TRY |
| method | String(20) | `online_card` \| `pos_terminal` |
| provider_name | String(50) | nullable for pos_terminal |
| provider_payment_id | String(200) nullable | provider-side reference |
| payment_url | String(500) nullable | redirect URL for online_card |
| return_url | String(500) nullable | |
| status | String(30) | see status table below |
| expires_at | DateTime nullable | |
| created_at | DateTime | |
| updated_at | DateTime | |

**Status values:**

| Status | Meaning |
|---|---|
| `pending` | online_card intent created, awaiting customer payment |
| `awaiting_pos` | pos_terminal request created, awaiting staff confirmation |
| `processing` | provider processing (intermediate, optional) |
| `paid` | confirmed paid |
| `failed` | provider declined or error |
| `expired` | intent timed out before payment |
| `cancelled` | manually cancelled (POS only for MVP) |

---

### PaymentIntentClaim (new — replaces claim_ids_json)

Join table mapping a PaymentIntent to its SplitClaims. Amount is snapshotted at intent creation time and never recalculated.

| Field | Type | Notes |
|---|---|---|
| id | String UUID PK | |
| payment_intent_id | FK → payment_intents.id (CASCADE DELETE) | |
| split_claim_id | FK → split_claims.id (RESTRICT DELETE) | |
| amount | Numeric(12,2) | snapshot of claim.amount at creation time |

Unique constraint on `(payment_intent_id, split_claim_id)` — prevents duplicate claim rows within one intent.

FK behavior:
- Deleting a PaymentIntent cascades to PaymentIntentClaim rows.
- Deleting a SplitClaim that is linked to an intent is restricted (must cancel intent first).

---

## Adapter Layer

### Base interface (`domains/payment/adapters/base.py`)

```python
class PaymentAdapter(ABC):
    def __init__(self, credentials: dict): ...

    async def create_payment_intent(
        self, amount: Decimal, currency: str, return_url: str, metadata: dict
    ) -> dict:
        # {"provider_payment_id": str, "payment_url": str | None, "status": str}

    async def get_payment_status(self, provider_payment_id: str) -> dict:
        # {"status": str, "amount": Decimal, "paid_at": datetime | None}

    def verify_webhook_signature(self, payload: bytes, signature: str) -> bool: ...

    async def parse_callback(self, payload: dict) -> dict:
        # {"provider_payment_id": str, "status": str, "amount": Decimal}

    def build_return_redirect(self, provider_payment_id: str, outcome: str) -> str: ...
```

Rules:
- Adapters are stateless.
- Adapters never access the DB.
- Adapters never import internal models.
- Adapters only translate between PAYPER service calls and provider APIs.

### Mock adapter (`domains/payment/adapters/mock.py`)

- Accepts `credentials: dict` (ignored).
- In-memory store for payment state.
- Fully functional for local dev and all test scenarios.
- POS terminal flow bypasses adapters entirely — no mock POS adapter needed.

### Iyzico adapter (`domains/payment/adapters/iyzico.py`)

- Accepts credentials: `api_key`, `secret_key`, `base_url` from VenuePaymentAccount.credentials_json.
- No global env vars for credentials.
- Scaffolded with correct iyzico API shape:
  - `create_payment_intent` → iyzico CheckoutFormInitialize endpoint
  - `get_payment_status` → iyzico CheckoutFormRetrieve endpoint
  - `verify_webhook_signature` → HMAC-SHA256 using `X-IYZ-SIGNATURE` header
  - `parse_callback` → parse iyzico form-post callback payload
  - `build_return_redirect` → construct return URL with outcome params
- Each method raises `NotImplementedError` with endpoint documented inline.
- Ready to fill in when iyzico credentials available.

### Adapter factory

```python
def get_payment_adapter(account: VenuePaymentAccount) -> PaymentAdapter:
    credentials = json.loads(account.credentials_json or "{}")
    if account.provider_name == "iyzico":
        return IyzicoAdapter(credentials)
    return MockPaymentAdapter(credentials)
```

The old global `get_payment_adapter()` (reads from settings) is removed.

---

## Service Layer

### VenuePaymentAccountService (new)

| Method | Behavior |
|---|---|
| `get_active_account(venue_id)` | Returns active VenuePaymentAccount or raises `NoPaymentAccountError` |
| `upsert_account(venue_id, data)` | Deactivates existing active account, creates/activates new one |
| `list_accounts(venue_id)` | All accounts for venue (for merchant admin) |

`NoPaymentAccountError` — new exception in `core/exceptions.py`:
- HTTP 402
- message: `"Ödeme altyapısı bağlı değil"`

### PaymentService (extended)

**`create_payment_intent(session_id, data)` — refactored:**

1. Resolve `CustomerSession` by token; verify it belongs to `session_id`
2. Derive `venue_id` from `TableSession.venue_id`
3. Fetch `Check` for the session — required (non-null `check_id`)
4. Load `SplitClaim`s by IDs:
   - must not be empty
   - must all belong to the same check context
   - must all be in a reservable/payable state
5. Get active `VenuePaymentAccount` — raise `NoPaymentAccountError` if missing
6. Branch on `data.method`:
   - **`online_card`**: instantiate adapter via factory, call `create_payment_intent`, status = `pending`
   - **`pos_terminal`**: skip adapter, status = `awaiting_pos`, `payment_url = None`, `provider_payment_id = None`
7. Persist `PaymentIntent`
8. Persist `PaymentIntentClaim` rows (snapshot claim amounts)
9. Set all claims → `payment_pending`

**`confirm_pos_payment(intent_id, requesting_venue_id)` — new:**

1. Load intent; verify `venue_id == requesting_venue_id`
2. Verify `method == pos_terminal` and `status == awaiting_pos`
3. Update status → `paid`
4. Load claim IDs from `PaymentIntentClaim`
5. Call `SplitService.confirm_claims_paid(claim_ids, check_id)`
6. Broadcast `payment.succeeded` via WebSocket

**`cancel_pos_request(intent_id, requesting_venue_id)` — new:**

1. Load intent; verify venue ownership
2. Verify `method == pos_terminal` and `status == awaiting_pos`
3. Update status → `cancelled`
4. Load claim IDs from `PaymentIntentClaim`
5. Release claims back to `reserved` (via claim repo)

**`handle_webhook(provider_name, payload, signature)` — updated:**

1. Verify signature via adapter (derived from `provider_name`)
2. Call `adapter.parse_callback(payload)`
3. Log `WebhookEvent` (idempotency check on `provider_payment_id`)
4. Look up intent by `provider_payment_id`
5. Validate callback `amount` against `intent.amount`
6. On `paid`:
   - Update intent → `paid`
   - Create `Payment` record
   - Load claims via `PaymentIntentClaimRepository`
   - Call `SplitService.confirm_claims_paid()`
   - Broadcast `payment.succeeded`
7. On `failed/cancelled`:
   - Update intent → `failed`
   - Release claims → `failed`
   - Broadcast `payment.failed`
8. Mark `WebhookEvent.processed = True`

**Note on webhook adapter lookup:** When handling a webhook, the adapter is needed for signature verification. At that point, we only have `provider_name`. Resolution: load `VenuePaymentAccount` via intent → venue, then instantiate adapter. If intent not found yet, skip signature verification for mock provider only.

---

## Repository Layer

### New: VenuePaymentAccountRepository

- `get_active_for_venue(venue_id)` → `VenuePaymentAccount | None`
- `create(**kwargs)` → `VenuePaymentAccount`
- `deactivate_all_for_venue(venue_id)`
- `list_for_venue(venue_id)` → `list[VenuePaymentAccount]`

### New: PaymentIntentClaimRepository

- `create_bulk(intent_id, claims: list[SplitClaim])` — inserts all rows in one flush
- `get_claim_ids_for_intent(intent_id)` → `list[str]`
- `get_claims_for_intent(intent_id)` → `list[PaymentIntentClaim]`

### Updated: PaymentIntentRepository

- Add `list_pending_pos_for_venue(venue_id)` → intents where `method=pos_terminal` and `status=awaiting_pos`
- Add `get_by_venue_and_id(venue_id, intent_id)` → for ownership-verified lookups

---

## API Layer

### Customer endpoints (no auth, token-identified)

```
POST /public/sessions/{session_id}/payments/intents
```

Request:
```json
{
  "customer_session_token": "...",
  "claim_ids": ["...", "..."],
  "method": "online_card | pos_terminal",
  "return_url": "https://..."
}
```

Validation:
- `method` must be `online_card` or `pos_terminal`
- `claim_ids` must not be empty
- all claim IDs must belong to the same check/session context
- all claims must be in a reservable/payable state

Response (online_card):
```json
{ "id": "...", "payment_url": "...", "status": "pending", "amount": 42.50 }
```

Response (pos_terminal):
```json
{ "id": "...", "status": "awaiting_pos", "amount": 42.50, "message": "POS talebiniz iletildi" }
```

---

### Merchant endpoints (JWT auth required, venue ownership enforced)

```
GET  /merchant/venues/{venue_id}/payment-account
POST /merchant/venues/{venue_id}/payment-account
```

POST body:
```json
{
  "provider_name": "mock | iyzico",
  "display_name": "...",
  "environment": "sandbox | production",
  "credentials_json": "{...}"
}
```

POST behavior: upsert — deactivates existing active account for venue, creates new active account.

Response (both GET and POST):
```json
{
  "id": "...",
  "provider_name": "...",
  "display_name": "...",
  "is_active": true,
  "environment": "sandbox",
  "created_at": "...",
  "updated_at": "..."
}
```

`credentials_json` is NEVER returned in any response.

```
GET  /merchant/venues/{venue_id}/pos-requests
```

Returns list of PaymentIntents where `method=pos_terminal` and `status=awaiting_pos` for that venue.

```
POST /merchant/payment-intents/{intent_id}/confirm-pos
POST /merchant/payment-intents/{intent_id}/cancel-pos
```

Both enforce:
- JWT auth
- intent must belong to a venue the merchant has access to
- `method == pos_terminal`
- `status == awaiting_pos`

---

### Webhook endpoint

```
POST /webhooks/payments/{provider_name}
```

- Verify provider signature (skip for mock)
- Idempotent — repeated callbacks for the same `provider_payment_id` are no-ops after first processing
- Validate callback amount against intent amount
- Confirm claims only once

---

## New Exception

Add to `core/exceptions.py`:

```python
class NoPaymentAccountError(PayperException):
    def __init__(self):
        super().__init__("Ödeme altyapısı bağlı değil", status_code=402)
```

---

## Migrations

| Migration | Content |
|---|---|
| 005 | Create `venue_payment_accounts` table |
| 006 | Extend `payment_intents`: add columns `venue_id` (FK venues), `check_id` (FK checks, non-null), `method`, `expires_at`; add `provider_payment_id` column; rename `provider` → `provider_name`; rename `table_session_id` → `session_id`; drop `claim_ids_json`; no DB-level enum constraint on status (string column) |
| 007 | Create `payment_intent_claims` table: FK to `payment_intents` (CASCADE DELETE), FK to `split_claims` (RESTRICT), unique constraint on `(payment_intent_id, split_claim_id)` |

---

## Tests Required

| Test | Coverage |
|---|---|
| Merchant without payment config | `NoPaymentAccountError` raised, HTTP 402 |
| Mock online payment flow | create intent → mock payment URL returned → webhook → claims paid |
| POS request flow | create intent with pos_terminal → status `awaiting_pos` → appears in merchant panel |
| Manual POS confirmation | confirm-pos → intent paid → claims paid → WebSocket broadcast |
| POS cancel | cancel-pos → intent cancelled → claims released |
| Claim state after success | claims transition from `payment_pending` → `paid` |
| Webhook idempotency | duplicate webhook does not double-confirm claims |
| Cross-venue access rejected | merchant cannot confirm POS for another venue's intent |
| Empty claim_ids rejected | validation error on empty list |
| Invalid method rejected | validation error on unknown method value |

---

## Card Payment UX Rule (for frontend integration)

Backend exposes one method: `online_card`. The frontend shows one option: "Kart ile öde."

Internally, saved card vs new card is a future tokenization concern. For MVP, the backend treats all `online_card` intents identically. No `saved_card` / `new_card` split in the API for MVP.

---

## Boundary Summary

| Domain | Responsibility |
|---|---|
| `domains/payment/` | VenuePaymentAccount config, PaymentIntent lifecycle, adapters, webhooks, POS terminal payment flow, merchant payment management APIs |
| `domains/pos/` | POS system integration: menu sync, check sync, external POS adapter (unchanged) |
| `domains/split/` | Claim lifecycle, split engine (SplitService.confirm_claims_paid called by payment service) |
| `domains/merchant/` | Auth / login only (unchanged) |
