from abc import ABC, abstractmethod


class PosAdapter(ABC):
    @abstractmethod
    async def fetch_menu(self, venue_id: str) -> dict:
        """
        Returns normalized menu:
        {
            "categories": [
                {
                    "external_id": str,
                    "name": str,
                    "items": [
                        {"external_id": str, "name": str, "price": float, "active": bool}
                    ]
                }
            ]
        }
        """
        ...

    @abstractmethod
    async def fetch_active_check(self, table_ref: str) -> dict:
        """
        Returns normalized check:
        {
            "check_ref": str,
            "subtotal_amount": float,
            "total_amount": float,
            "remaining_amount": float,
            "items": [
                {
                    "line_ref": str,
                    "name": str,
                    "unit_price": float,
                    "quantity_total": int,
                    "quantity_paid": int,
                    "quantity_unclaimed": int,
                    "status": str
                }
            ]
        }
        """
        ...

    @abstractmethod
    async def push_order(self, table_ref: str, order_payload: dict) -> dict:
        """
        Sends order to POS.
        Returns: {"pos_order_ref": str, "status": str}
        """
        ...

    @abstractmethod
    async def refresh_table_status(self, table_ref: str) -> dict:
        """
        Returns: {"table_ref": str, "is_open": bool}
        """
        ...
