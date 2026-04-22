from fastapi import APIRouter, Depends, Request
from fastapi.responses import HTMLResponse
from sqlalchemy.ext.asyncio import AsyncSession

from core.db import get_db
from core.security import require_venue_access
from domains.payment.schemas import (
    CreatePaymentIntentRequest,
    PaymentIntentRead,
    VenuePaymentAccountCreate,
    VenuePaymentAccountRead,
)
from domains.payment.service import PaymentService

router = APIRouter(tags=["payment"])


def get_service(db: AsyncSession = Depends(get_db)) -> PaymentService:
    return PaymentService(db)


# ═══════════════════════════════════════════════════════════════════
# Customer endpoints
# ═══════════════════════════════════════════════════════════════════


@router.post("/public/sessions/{session_id}/payments/intents", status_code=201)
async def create_payment_intent(
    session_id: str,
    data: CreatePaymentIntentRequest,
    service: PaymentService = Depends(get_service),
):
    intent = await service.create_payment_intent(session_id, data)
    if intent.method == "online_card":
        return {
            "id": intent.id,
            "amount": float(intent.amount),
            "status": intent.status,
            "payment_url": intent.payment_url,
        }
    return {
        "id": intent.id,
        "amount": float(intent.amount),
        "status": intent.status,
        "message": "Awaiting POS terminal confirmation",
    }


@router.get("/public/payments/intents/{intent_id}", response_model=PaymentIntentRead)
async def get_payment_intent(intent_id: str, service: PaymentService = Depends(get_service)):
    return await service.get_intent(intent_id)


# ═══════════════════════════════════════════════════════════════════
# Webhook
# ═══════════════════════════════════════════════════════════════════


@router.post("/webhooks/payments/{provider_name}")
async def payment_webhook(
    provider_name: str,
    request: Request,
    service: PaymentService = Depends(get_service),
):
    payload = await request.json()
    signature = request.headers.get("X-Signature", "")
    return await service.handle_webhook(provider_name, payload, signature)


# ═══════════════════════════════════════════════════════════════════
# Merchant — Payment Account
# ═══════════════════════════════════════════════════════════════════


@router.get(
    "/merchant/venues/{venue_id}/payment-account",
    response_model=VenuePaymentAccountRead,
)
async def get_payment_account(
    venue_id: str,
    service: PaymentService = Depends(get_service),
    _=Depends(require_venue_access()),
):
    return await service.get_payment_account(venue_id)


@router.post(
    "/merchant/venues/{venue_id}/payment-account",
    response_model=VenuePaymentAccountRead,
    status_code=201,
)
async def create_payment_account(
    venue_id: str,
    data: VenuePaymentAccountCreate,
    service: PaymentService = Depends(get_service),
    _=Depends(require_venue_access()),
):
    return await service.create_payment_account(venue_id, data)


# ═══════════════════════════════════════════════════════════════════
# Merchant — POS
# ═══════════════════════════════════════════════════════════════════


@router.get("/merchant/venues/{venue_id}/pos-requests")
async def list_pos_requests(
    venue_id: str,
    service: PaymentService = Depends(get_service),
    _=Depends(require_venue_access()),
):
    intents = await service.list_pos_requests(venue_id)
    return [
        {
            "id": i.id,
            "amount": float(i.amount),
            "status": i.status,
            "session_id": i.session_id,
            "created_at": i.created_at.isoformat(),
        }
        for i in intents
    ]


@router.post("/merchant/venues/{venue_id}/payment-intents/{intent_id}/confirm-pos")
async def confirm_pos_payment(
    intent_id: str,
    venue_id: str,
    service: PaymentService = Depends(get_service),
    _=Depends(require_venue_access()),
):
    intent = await service.confirm_pos_payment(intent_id, venue_id)
    return {
        "id": intent.id,
        "amount": float(intent.amount),
        "status": intent.status,
        "message": "POS payment confirmed",
    }


@router.post("/merchant/venues/{venue_id}/payment-intents/{intent_id}/cancel-pos")
async def cancel_pos_payment(
    intent_id: str,
    venue_id: str,
    service: PaymentService = Depends(get_service),
    _=Depends(require_venue_access()),
):
    intent = await service.cancel_pos_payment(intent_id, venue_id)
    return {
        "id": intent.id,
        "amount": float(intent.amount),
        "status": intent.status,
        "message": "POS payment cancelled",
    }


# ═══════════════════════════════════════════════════════════════════
# Mock payment page (dev only)
# ═══════════════════════════════════════════════════════════════════


@router.get("/mock-payment", response_class=HTMLResponse)
async def mock_payment_page(ref: str, amount: float, return_url: str = "/"):
    html = f"""
    <!DOCTYPE html>
    <html>
    <head>
        <title>PAYPER Mock Odeme</title>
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
        <h2>Mock Odeme Sayfasi</h2>
        <p>Referans: <code>{ref}</code></p>
        <div class="amount">&#8378;{amount:.2f}</div>
        <form method="POST" action="/api/v1/mock-payment">
            <input type="hidden" name="ref" value="{ref}">
            <input type="hidden" name="return_url" value="{return_url}">
            <input type="hidden" name="action" value="pay">
            <button class="pay" type="submit">Odemeyi Onayla</button>
        </form>
        <form method="POST" action="/api/v1/mock-payment">
            <input type="hidden" name="ref" value="{return_url}">
            <input type="hidden" name="action" value="fail">
            <button class="fail" type="submit">Odemeyi Reddet</button>
        </form>
        <p><small><a href="{return_url}">Geri don</a></small></p>
    </body>
    </html>
    """
    return HTMLResponse(content=html)


@router.post("/mock-payment")
async def mock_payment_action(
    request: Request,
    service: PaymentService = Depends(get_service),
):
    form = await request.form()
    ref = str(form.get("ref", ""))
    action = str(form.get("action", "pay"))
    return_url = str(form.get("return_url", "/"))

    payload = {"ref": ref, "action": action}
    await service.handle_webhook("mock", payload, "")

    from fastapi.responses import RedirectResponse
    sep = "&" if "?" in return_url else "?"
    outcome = "done" if action == "pay" else "failed"
    return RedirectResponse(url=f"{return_url}{sep}payment={outcome}", status_code=303)
