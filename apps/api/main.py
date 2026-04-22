from contextlib import asynccontextmanager

from fastapi import FastAPI, WebSocket, WebSocketDisconnect
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

from core.config import settings
from core.db import create_all_tables
from core.exceptions import PayperException, payper_exception_handler, generic_exception_handler
from core.logging import setup_logging
from core.redis_client import close_redis
from core.websocket import manager

setup_logging()


@asynccontextmanager
async def lifespan(app: FastAPI):
    await create_all_tables()
    yield
    await close_redis()


app = FastAPI(
    title="PAYPER API",
    description="QR-based restaurant bill splitting and payment system",
    version="0.1.0",
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.ALLOWED_ORIGINS,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.add_exception_handler(PayperException, payper_exception_handler)
app.add_exception_handler(Exception, generic_exception_handler)

# Routers
from domains.venue.router import router as venue_router
from domains.session.router import router as session_router
from domains.menu.router import router as menu_router
from domains.order.router import router as order_router
from domains.split.router import router as split_router
from domains.payment.router import router as payment_router
from domains.pos.router import router as pos_router
from domains.merchant.router import router as merchant_router

app.include_router(venue_router, prefix="/api/v1")
app.include_router(session_router, prefix="/api/v1")
app.include_router(menu_router, prefix="/api/v1")
app.include_router(order_router, prefix="/api/v1")
app.include_router(split_router, prefix="/api/v1")
app.include_router(payment_router, prefix="/api/v1")
app.include_router(pos_router, prefix="/api/v1")
app.include_router(merchant_router, prefix="/api/v1")


@app.get("/health")
async def health():
    return {"status": "ok", "version": "0.1.0"}


@app.post("/api/v1/dev/setup-demo")
async def setup_demo(reset: bool = False):
    """
    Dev endpoint — creates demo venue/menu and returns test URLs.
    Check starts empty; items appear after orders are placed from the menu.
    Use ?reset=true to wipe the existing check so testing starts fresh.
    """
    import secrets
    import json as _json
    from core.db import async_session_maker
    from core.security import hash_password
    from domains.venue.models import Table, Venue
    from domains.merchant.models import MerchantAccount, MerchantVenueAccess
    from domains.payment.models import VenuePaymentAccount
    from domains.session.models import TableSession, CustomerSession
    from domains.split.models import Check, CheckLineItem
    from domains.menu.models import MenuCategory, MenuItem
    from sqlalchemy import select, delete

    async with async_session_maker() as db:
        # Merchant
        r = await db.execute(select(MerchantAccount).where(MerchantAccount.email == "admin@payper.app"))
        merchant = r.scalar_one_or_none()
        if not merchant:
            merchant = MerchantAccount(email="admin@payper.app", hashed_password=hash_password("demo1234"), name="Demo Admin")
            db.add(merchant)
            await db.flush()

        # Merchant → Venue access
        r = await db.execute(select(MerchantVenueAccess).where(
            MerchantVenueAccess.merchant_id == merchant.id, MerchantVenueAccess.venue_id == venue.id,
        ))
        if not r.scalar_one_or_none():
            db.add(MerchantVenueAccess(merchant_id=merchant.id, venue_id=venue.id))
            await db.flush()

        # VenuePaymentAccount (mock)
        r = await db.execute(select(VenuePaymentAccount).where(VenuePaymentAccount.venue_id == venue.id))
        if not r.scalar_one_or_none():
            db.add(VenuePaymentAccount(
                venue_id=venue.id, provider_name="mock", display_name="Mock Odeme",
                is_active=True, environment="sandbox", credentials_json=_json.dumps({}),
            ))
            await db.flush()

        # Venue
        r = await db.execute(select(Venue).where(Venue.slug == "demo-restoran"))
        venue = r.scalar_one_or_none()
        if not venue:
            venue = Venue(name="Demo Restoran", slug="demo-restoran", currency="TRY")
            db.add(venue)
            await db.flush()

        # Table
        r = await db.execute(select(Table).where(Table.venue_id == venue.id))
        table = r.scalar_one_or_none()
        if not table:
            table = Table(venue_id=venue.id, name="Masa 1", qr_token=secrets.token_urlsafe(32))
            db.add(table)
            await db.flush()

        # Menu — rebuild on reset so category/item changes take effect
        r = await db.execute(select(MenuCategory).where(MenuCategory.venue_id == venue.id))
        existing_cats = r.scalars().all()
        if existing_cats and reset:
            from sqlalchemy import update as sa_update
            from domains.order.models import OrderItem
            cat_ids = [c.id for c in existing_cats]
            # Collect item ids before deleting
            r2 = await db.execute(select(MenuItem).where(MenuItem.category_id.in_(cat_ids)))
            item_ids = [m.id for m in r2.scalars().all()]
            if item_ids:
                # Detach order_items references (menu_item_id is nullable)
                await db.execute(
                    sa_update(OrderItem)
                    .where(OrderItem.menu_item_id.in_(item_ids))
                    .values(menu_item_id=None)
                )
                await db.execute(delete(MenuItem).where(MenuItem.id.in_(item_ids)))
            for cat in existing_cats:
                await db.delete(cat)
            await db.flush()
            existing_cats = []
        if not existing_cats:
            # (name, price, is_shared)
            menu_data = [
                ("Başlangıçlar", [
                    ("Patates Kızartması",  95.0, True),
                    ("Karışık Başlangıç",  145.0, True),
                    ("Nachos",             120.0, True),
                    ("Soğan Halkası",       85.0, True),
                    ("Humus Tabağı",       110.0, True),
                    ("Mozzarella Stick",   130.0, True),
                ]),
                ("Burger & Pizza", [
                    ("Classic Burger",     295.0, False),
                    ("Cheeseburger",       320.0, False),
                    ("Double Burger",      365.0, False),
                    ("Pizza Margarita",    265.0, False),
                    ("Pepperoni Pizza",    295.0, False),
                    ("Vejetaryen Pizza",   275.0, False),
                ]),
                ("Ana Yemekler", [
                    ("Tavuk Bowl",         220.0, False),
                    ("Izgara Tavuk",       245.0, False),
                    ("Köfte Tabak",        265.0, False),
                    ("Makarna Alfredo",    195.0, False),
                    ("Somon Bowl",         310.0, False),
                ]),
                ("İçecekler", [
                    ("Kola",               65.0, False),
                    ("Zero Kola",          65.0, False),
                    ("Soda",               45.0, False),
                    ("Su",                 35.0, False),
                    ("Limonata",           75.0, False),
                    ("Ice Tea",            75.0, False),
                ]),
                ("Kokteyller", [
                    ("Mojito",            195.0, False),
                    ("Margarita",         210.0, False),
                    ("Espresso Martini",  225.0, False),
                    ("Gin Tonic",         195.0, False),
                ]),
                ("Tatlılar", [
                    ("Tiramisu",          185.0, False),
                    ("San Sebastian",     195.0, True),
                    ("Brownie",           145.0, False),
                    ("Dondurma Kasesi",   125.0, True),
                    ("Cheesecake",        165.0, False),
                ]),
            ]
            for i, (cat_name, items) in enumerate(menu_data):
                cat = MenuCategory(venue_id=venue.id, name=cat_name, sort_order=i, pos_category_ref=f"cat_{i}")
                db.add(cat)
                await db.flush()
                for item_name, price, is_shared in items:
                    db.add(MenuItem(
                        venue_id=venue.id,
                        category_id=cat.id,
                        name=item_name,
                        price=price,
                        is_shared=is_shared,
                        pos_item_ref=f"item_{item_name.lower().replace(' ', '_')}",
                    ))
            await db.flush()

        # Active table session
        r = await db.execute(select(TableSession).where(TableSession.table_id == table.id, TableSession.status == "open"))
        table_session = r.scalar_one_or_none()
        if not table_session:
            table_session = TableSession(venue_id=venue.id, table_id=table.id, status="open")
            db.add(table_session)
            await db.flush()

        # Customer session (always fresh so each call gives a usable token)
        customer_token = secrets.token_urlsafe(32)
        cs = CustomerSession(table_session_id=table_session.id, anonymous_token=customer_token, display_name="Test Müşteri")
        db.add(cs)
        await db.flush()

        # Reset: wipe existing check (cascade: claims → line_items → check)
        if reset:
            r = await db.execute(select(Check).where(Check.table_session_id == table_session.id))
            existing_check = r.scalar_one_or_none()
            if existing_check:
                from domains.split.models import SplitClaim
                # Get line item ids to delete their claims first
                r_li = await db.execute(select(CheckLineItem).where(CheckLineItem.check_id == existing_check.id))
                li_ids = [li.id for li in r_li.scalars().all()]
                if li_ids:
                    await db.execute(delete(SplitClaim).where(SplitClaim.check_line_item_id.in_(li_ids)))
                    await db.execute(delete(CheckLineItem).where(CheckLineItem.check_id == existing_check.id))
                await db.delete(existing_check)
                await db.flush()

        await db.commit()

        qr_token = table.qr_token
        session_id = table_session.id

        return {
            "venue": {"id": venue.id, "name": venue.name, "slug": venue.slug},
            "table": {"id": table.id, "name": table.name, "qr_token": qr_token},
            "table_session_id": session_id,
            "customer_token": customer_token,
            "check": "empty — items appear here after orders are placed from the menu",
            "urls": {
                "qr_scan": f"http://localhost:5173/table/demo-restoran:{qr_token}",
                "direct_check": f"http://localhost:5173/session/{session_id}/check",
                "menu": f"http://localhost:5173/session/{session_id}/menu",
                "api_docs": "http://localhost:8000/docs",
            },
            "merchant": {"email": "admin@payper.app", "password": "demo1234"},
        }


@app.websocket("/ws/session/{session_id}")
async def websocket_session(websocket: WebSocket, session_id: str):
    await manager.connect(websocket, session_id)
    try:
        while True:
            await websocket.receive_text()
    except WebSocketDisconnect:
        manager.disconnect(websocket, session_id)
