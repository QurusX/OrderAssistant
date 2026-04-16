"""Сервис для работы с заказами."""
import logging
from typing import List, Optional

from app.models import OrderData, SheetOrderRow
from app.sheets import SheetsClient

logger = logging.getLogger(__name__)


class OrderService:
    """Сервис для управления заказами."""

    def __init__(self, sheets: SheetsClient):
        self.sheets = sheets

    async def create_order(self, order: OrderData, order_date: str) -> str:
        """
        Создать новый заказ в Google Sheets.
        Возвращает номер заказа.
        """
        count = await self.sheets.count_orders_for_date(order_date)
        order_number = f"{order_date.replace('-', '')}{str(count + 1).zfill(2)}"

        payload = order.to_sheets_dict()
        payload["Номер_Заказа"] = order_number
        payload["Статус"] = "Ждет"

        # Убираем None значения
        payload = {k: v for k, v in payload.items() if v is not None}

        await self.sheets.append_order(payload)
        logger.info(f"Created order {order_number} for date {order_date}")
        return order_number

    async def find_order_by_number(self, number: str) -> Optional[OrderData]:
        """Найти заказ по номеру."""
        found = await self.sheets.find_order_by_number(number.strip())
        if not found:
            return None
        return found.to_order_data()

    async def update_order(self, row_number: int, order: OrderData) -> None:
        """Обновить существующий заказ."""
        payload = order.to_sheets_dict()
        # Убираем None значения
        payload = {k: v for k, v in payload.items() if v is not None}
        await self.sheets.update_order_row(row_number, payload)
        logger.info(f"Updated order at row {row_number}")

    async def find_orders_by_status(self, statuses: List[str]) -> List[SheetOrderRow]:
        """Найти заказы по статусу."""
        rows_data = await self.sheets.find_orders_by_status(statuses)
        return [SheetOrderRow(row_number=r["row_number"], data=r) for r in rows_data]

