"""Утилиты для работы с датами из естественного языка."""
from __future__ import annotations

from datetime import datetime, timedelta
from zoneinfo import ZoneInfo


def infer_relative_date(text: str, tz: str = "Europe/Moscow") -> str | None:
    """
    Попробовать понять относительную дату из текста.

    Поддерживаем простые варианты: сегодня / завтра / послезавтра.
    Возвращает строку в формате YYYY-MM-DD или None, если не распознано.
    """
    lowered = text.lower()
    if not lowered:
        return None

    now = datetime.now(ZoneInfo(tz)).date()
    if "послезавтра" in lowered or "после завтра" in lowered:
        return (now + timedelta(days=2)).isoformat()
    if "завтра" in lowered:
        return (now + timedelta(days=1)).isoformat()
    if "сегодня" in lowered:
        return now.isoformat()
    return None

