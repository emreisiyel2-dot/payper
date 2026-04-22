"""
Seed script — creates complete demo data for local development.
Run: python seed.py
"""
import asyncio
import json
import sys
import os

sys.path.insert(0, os.path.dirname(__file__))


async def main():
    from core.db import async_session_maker, create_all_tables
    from core.security import hash_password
    from domains.venue.models import Table, Venue
    from domains.merchant.models import MerchantAccount, MerchantVenueAccess
    from domains.venue.repository import TableRepository
    from domains.menu.models import MenuCategory, MenuItem

    print("Creating tables...")
    await create_all_tables()

    async with async_session_maker() as db:
        from sqlalchemy import select
        existing = await db.execute(select(Venue).where(Venue.slug == "demo-restoran"))
        if existing.scalar_one_or_none():
            print("Already seeded. Skipping.")
            return

        # Merchant
        merchant = MerchantAccount(
            email="admin@payper.app",
            hashed_password=hash_password("demo1234"),
            name="Demo Admin",
        )
        db.add(merchant)
        await db.flush()
        print(f"Merchant created: {merchant.email}")

        # Venue
        venue = Venue(
            name="Demo Restoran",
            slug="demo-restoran",
            currency="TRY",
            timezone="Europe/Istanbul",
        )
        db.add(venue)
        await db.flush()
        print(f"Venue created: {venue.name} (id={venue.id})")

        # Merchant → Venue access
        access = MerchantVenueAccess(merchant_id=merchant.id, venue_id=venue.id)
        db.add(access)
        await db.flush()
        print("Merchant venue access granted")

        # VenuePaymentAccount (mock provider)
        from domains.payment.models import VenuePaymentAccount
        account = VenuePaymentAccount(
            venue_id=venue.id,
            provider_name="mock",
            display_name="Mock Odeme",
            is_active=True,
            environment="sandbox",
            credentials_json=json.dumps({}),
        )
        db.add(account)
        await db.flush()
        print("Venue payment account created (mock)")

        # Tables
        tables = []
        for i in range(1, 5):
            qr_token = TableRepository.generate_qr_token()
            table = Table(venue_id=venue.id, name=f"Masa {i}", qr_token=qr_token)
            db.add(table)
            tables.append(table)
        await db.flush()
        print(f"{len(tables)} tables created")

        # Menu
        menu_data = [
            ("Baslangiclar", [
                ("Patates Kizartmasi", 95.0, True),
                ("Karistik Baslangic", 145.0, True),
                ("Nachos", 120.0, True),
                ("Sogan Halkasi", 85.0, True),
                ("Humus Tabagi", 110.0, True),
                ("Mozzarella Stick", 130.0, True),
            ]),
            ("Burger & Pizza", [
                ("Classic Burger", 295.0, False),
                ("Cheeseburger", 320.0, False),
                ("Double Burger", 365.0, False),
                ("Pizza Margarita", 265.0, False),
                ("Pepperoni Pizza", 295.0, False),
            ]),
            ("Ana Yemekler", [
                ("Tavuk Bowl", 220.0, False),
                ("Izgara Tavuk", 245.0, False),
                ("Kofte Tabak", 265.0, False),
                ("Makarna Alfredo", 195.0, False),
                ("Somon Bowl", 310.0, False),
            ]),
            ("Icecekler", [
                ("Kola", 65.0, False),
                ("Zero Kola", 65.0, False),
                ("Soda", 45.0, False),
                ("Su", 35.0, False),
                ("Limonata", 75.0, False),
                ("Ice Tea", 75.0, False),
            ]),
            ("Kokteyller", [
                ("Mojito", 195.0, False),
                ("Margarita", 210.0, False),
                ("Espresso Martini", 225.0, False),
                ("Gin Tonic", 195.0, False),
            ]),
            ("Tatlilar", [
                ("Tiramisu", 185.0, False),
                ("San Sebastian", 195.0, True),
                ("Brownie", 145.0, False),
                ("Dondurma Kasesi", 125.0, True),
                ("Cheesecake", 165.0, False),
            ]),
        ]
        for i, (cat_name, items) in enumerate(menu_data):
            cat = MenuCategory(venue_id=venue.id, name=cat_name, sort_order=i)
            db.add(cat)
            await db.flush()
            for item_name, price, is_shared in items:
                db.add(MenuItem(
                    venue_id=venue.id,
                    category_id=cat.id,
                    name=item_name,
                    price=price,
                    is_shared=is_shared,
                ))
        await db.flush()
        print("Menu created")

        await db.commit()

        print("\n" + "=" * 50)
        print("SEED COMPLETE")
        print("=" * 50)
        print(f"Venue slug:     demo-restoran")
        print(f"Merchant login: admin@payper.app / demo1234")
        print(f"Payment:        mock (auto-configured)")
        print("\nTable QR tokens:")
        for table in tables:
            print(f"  {table.name}: http://localhost:5173/table/{table.qr_token}")
        print(f"\nMerchant panel: http://localhost:5174")
        print(f"API docs:       http://localhost:8000/docs")
        print("=" * 50)


if __name__ == "__main__":
    asyncio.run(main())
