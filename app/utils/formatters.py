"""Утилиты для форматирования."""
from typing import List

from app.models import SheetOrderRow


def format_orders_html(rows: List[SheetOrderRow], title: str) -> str:
    """Форматировать список заказов в HTML."""
    if not rows:
        return f"✅ {title}: ничего нет."
    blocks = []
    for row in rows:
        lines = [f"<b>Заказ №{row.order_number}</b>"]
        if row.data.get("Адрес"):
            lines.append(f"📍 <b>Адрес:</b> <code>{row.data.get('Адрес')}</code>")
        if row.data.get("Клиент"):
            lines.append(f"👤 <b>Клиент:</b> {row.data.get('Клиент')}")
        if row.data.get("Телефон"):
            lines.append(f"📞 <b>Телефон:</b> <i>{row.data.get('Телефон')}</i>")
        if row.data.get("Проблема"):
            lines.append(f"📝 <b>Проблема:</b> <i>{row.data.get('Проблема')}</i>")
        financial_lines = []
        if row.data.get("Общая"):
            financial_lines.append(f"  - Общая: {row.data.get('Общая')}")
        if row.data.get("Зпч"):
            financial_lines.append(f"  - Запчасти: {row.data.get('Зпч')}")
        if row.data.get("Чистыми_мои"):
            financial_lines.append(f"  - <b>Мои чистыми: {row.data.get('Чистыми_мои')}</b>")
        if financial_lines:
            lines.append("💰 <b>Финансы:</b>")
            lines.append("\n".join(financial_lines))
        blocks.append("\n".join(lines))
    return f"<b>{title}:</b>\n\n" + "\n\n".join(blocks)

