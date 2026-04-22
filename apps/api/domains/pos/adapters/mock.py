import logging
import uuid

from domains.pos.adapters.base import PosAdapter

logger = logging.getLogger(__name__)

MOCK_MENU = {
    "categories": [
        {
            "external_id": "cat_starters",
            "name": "Başlangıçlar",
            "items": [
                {"external_id": "item_bruschetta", "name": "Bruschetta", "price": 185.0, "active": True},
                {"external_id": "item_soup", "name": "Günün Çorbası", "price": 120.0, "active": True},
                {"external_id": "item_salad", "name": "Mevsim Salatası", "price": 145.0, "active": True},
            ],
        },
        {
            "external_id": "cat_mains",
            "name": "Ana Yemekler",
            "items": [
                {"external_id": "item_burger", "name": "Klasik Burger", "price": 320.0, "active": True},
                {"external_id": "item_steak", "name": "Antrikot (250g)", "price": 680.0, "active": True},
                {"external_id": "item_pasta", "name": "Fettuccine Carbonara", "price": 285.0, "active": True},
                {"external_id": "item_pizza", "name": "Margherita Pizza", "price": 265.0, "active": True},
            ],
        },
        {
            "external_id": "cat_drinks",
            "name": "İçecekler",
            "items": [
                {"external_id": "item_beer", "name": "Bira (50cl)", "price": 180.0, "active": True},
                {"external_id": "item_wine_r", "name": "Kırmızı Şarap (Kadeh)", "price": 220.0, "active": True},
                {"external_id": "item_coke", "name": "Kola", "price": 65.0, "active": True},
                {"external_id": "item_water", "name": "Su (50cl)", "price": 35.0, "active": True},
                {"external_id": "item_coffee", "name": "Türk Kahvesi", "price": 95.0, "active": True},
            ],
        },
        {
            "external_id": "cat_desserts",
            "name": "Tatlılar",
            "items": [
                {"external_id": "item_tiramisu", "name": "Tiramisu", "price": 185.0, "active": True},
                {"external_id": "item_baklava", "name": "Fıstıklı Baklava", "price": 165.0, "active": True},
            ],
        },
    ]
}


class MockPosAdapter(PosAdapter):
    async def fetch_menu(self, venue_id: str) -> dict:
        logger.info("mock_pos.fetch_menu", extra={"venue_id": venue_id})
        return MOCK_MENU

    async def fetch_active_check(self, table_ref: str) -> dict:
        logger.info("mock_pos.fetch_active_check", extra={"table_ref": table_ref})
        return {
            "check_ref": f"pos_check_{table_ref}",
            "subtotal_amount": 1200.0,
            "total_amount": 1200.0,
            "remaining_amount": 1200.0,
            "items": [
                {
                    "line_ref": "line_1",
                    "name": "Bira (50cl)",
                    "unit_price": 180.0,
                    "quantity_total": 2,
                    "quantity_paid": 0,
                    "quantity_unclaimed": 2,
                    "status": "open",
                },
                {
                    "line_ref": "line_2",
                    "name": "Klasik Burger",
                    "unit_price": 320.0,
                    "quantity_total": 2,
                    "quantity_paid": 0,
                    "quantity_unclaimed": 2,
                    "status": "open",
                },
                {
                    "line_ref": "line_3",
                    "name": "Kola",
                    "unit_price": 65.0,
                    "quantity_total": 2,
                    "quantity_paid": 0,
                    "quantity_unclaimed": 2,
                    "status": "open",
                },
                {
                    "line_ref": "line_4",
                    "name": "Tiramisu",
                    "unit_price": 185.0,
                    "quantity_total": 1,
                    "quantity_paid": 0,
                    "quantity_unclaimed": 1,
                    "status": "open",
                },
            ],
        }

    async def push_order(self, table_ref: str, order_payload: dict) -> dict:
        pos_order_ref = f"pos_order_{uuid.uuid4().hex[:8]}"
        logger.info("mock_pos.push_order", extra={"table_ref": table_ref, "pos_order_ref": pos_order_ref})
        return {"pos_order_ref": pos_order_ref, "status": "accepted"}

    async def refresh_table_status(self, table_ref: str) -> dict:
        return {"table_ref": table_ref, "is_open": True}
