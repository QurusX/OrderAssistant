"""Клиент для работы с Google Sheets."""
import asyncio
import logging
from typing import Any, Dict, List, Optional

import gspread
from gspread import Worksheet
from oauth2client.service_account import ServiceAccountCredentials

from app.models import SheetOrderRow

logger = logging.getLogger(__name__)


class SheetsClient:
    """Клиент для работы с Google Sheets."""

    def __init__(self, doc_id: str, creds_path):
        self.doc_id = doc_id
        self.creds_path = creds_path
        self._client: Optional[gspread.Client] = None
        self._lock = asyncio.Lock()

    async def _get_client(self) -> gspread.Client:
        """Получить клиент gspread (ленивая инициализация)."""
        async with self._lock:
            if self._client is None:
                scope = [
                    "https://spreadsheets.google.com/feeds",
                    "https://www.googleapis.com/auth/drive"
                ]
                credentials = ServiceAccountCredentials.from_json_keyfile_name(
                    self.creds_path,
                    scopes=scope
                )
                self._client = gspread.authorize(credentials)
            return self._client

    async def _sheet(self) -> Worksheet:
        """Получить первый лист таблицы."""
        client = await self._get_client()
        return await asyncio.to_thread(client.open_by_key(self.doc_id).get_worksheet, 0)

    async def append_order(self, payload: Dict[str, Any]) -> None:
        """Добавить заказ в таблицу."""
        sheet = await self._sheet()
        headers = await asyncio.to_thread(sheet.row_values, 1)
        row = [payload.get(h, "") for h in headers]
        await asyncio.to_thread(
            sheet.append_row,
            row,
            value_input_option="USER_ENTERED"
        )
        logger.info(f"Appended order to sheet: {payload.get('Номер_Заказа')}")

    async def find_orders_by_status(self, statuses: List[str]) -> List[Dict[str, Any]]:
        """Найти заказы по статусу."""
        sheet = await self._sheet()
        all_values = await asyncio.to_thread(sheet.get_all_values)
        if not all_values or len(all_values) < 2:
            return []

        # Превращаем список списков в список словарей, используя первую строку как ключи
        headers = all_values[0]
        rows = []
        statuses_lower = [s.lower() for s in statuses]

        for idx, row_values in enumerate(all_values[1:], start=2):
            row_dict = dict(zip(headers, row_values))
            status = row_dict.get("Статус")
            if status and status.lower() in statuses_lower:
                row_dict["row_number"] = idx
                rows.append(row_dict)
        return rows

    async def find_order_by_number(self, number: str) -> Optional[SheetOrderRow]:
        """Найти заказ по номеру."""
        sheet = await self._sheet()
        all_values = await asyncio.to_thread(sheet.get_all_values)
        if not all_values or len(all_values) < 2:
            return None

        headers = all_values[0]
        for idx, row_values in enumerate(all_values[1:], start=2):
            row_dict = dict(zip(headers, row_values))
            if str(row_dict.get("Номер_Заказа")) == str(number):
                return SheetOrderRow(row_number=idx, data=row_dict)
        return None

    async def count_orders_for_date(self, order_date: str) -> int:
        """Подсчитать количество заказов на дату."""
        sheet = await self._sheet()
        all_values = await asyncio.to_thread(sheet.get_all_values)
        if not all_values or len(all_values) < 2:
            return 0

        headers = all_values[0]
        if "Дата_Заказа" not in headers:
            return 0

        date_idx = headers.index("Дата_Заказа")
        count = 0
        for row in all_values[1:]:
            if len(row) > date_idx and str(row[date_idx]) == str(order_date):
                count += 1
        return count

    async def update_order_row(self, row_number: int, data: Dict[str, Any]) -> None:
        """Обновить строку заказа."""
        sheet = await self._sheet()
        headers = await asyncio.to_thread(sheet.row_values, 1)
        updates = []
        for key, value in data.items():
            if key in headers:
                col_idx = headers.index(key) + 1
                updates.append((row_number, col_idx, value))
        if not updates:
            return
        def _batch():
            for r, c, v in updates:
                sheet.update_cell(r, c, v)
        await asyncio.to_thread(_batch)
        logger.info(f"Updated order row {row_number}")

