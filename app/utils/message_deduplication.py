"""Утилита для предотвращения повторной обработки сообщений."""
from collections import deque
from typing import Tuple

from aiogram.types import Message


class MessageDeduplicator:
    """Предотвращает повторную обработку одного и того же сообщения."""

    def __init__(self, max_size: int = 500):
        self._max_size = max_size
        self._processed: deque[Tuple[int, int]] = deque(maxlen=max_size)
        self._processed_set: set[Tuple[int, int]] = set()

    def is_processed(self, message: Message) -> bool:
        """Проверить, было ли сообщение уже обработано."""
        msg_id = (message.chat.id, message.message_id)
        if msg_id in self._processed_set:
            return True
        self._processed.append(msg_id)
        self._processed_set.add(msg_id)
        while len(self._processed_set) > self._max_size and self._processed:
            old = self._processed.popleft()
            self._processed_set.discard(old)
        return False

