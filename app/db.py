import asyncio
import json
from contextlib import asynccontextmanager
from typing import Any, Dict, Optional

import asyncpg


class Database:
    def __init__(self, dsn: str):
        self._dsn = dsn
        self._pool: Optional[asyncpg.Pool] = None
        self._lock = asyncio.Lock()

    async def init(self) -> None:
        async with self._lock:
            if self._pool is None:
                self._pool = await asyncpg.create_pool(
                    dsn=self._dsn,
                    min_size=1,
                    max_size=10,
                    statement_cache_size=0,
                )

    @asynccontextmanager
    async def connection(self) -> asyncpg.Connection:
        if self._pool is None:
            await self.init()
        assert self._pool is not None
        async with self._pool.acquire() as conn:
            yield conn

    async def fetchrow(self, query: str, *args: Any) -> Optional[asyncpg.Record]:
        async with self.connection() as conn:
            return await conn.fetchrow(query, *args)

    async def fetch(self, query: str, *args: Any):
        async with self.connection() as conn:
            return await conn.fetch(query, *args)

    async def execute(self, query: str, *args: Any) -> str:
        async with self.connection() as conn:
            return await conn.execute(query, *args)

    async def ensure_schema(self) -> None:
        users_sql = """
        CREATE TABLE IF NOT EXISTS users (
            id SERIAL PRIMARY KEY,
            telegram_id BIGINT UNIQUE NOT NULL,
            created_at TIMESTAMPTZ NOT NULL DEFAULT now(),
            updated_at TIMESTAMPTZ NOT NULL DEFAULT now(),
            app_status TEXT NULL,
            "order" JSONB NULL,
            last_message_id BIGINT NULL
        );
        """
        block_sql = """
        CREATE TABLE IF NOT EXISTS block (
            id SERIAL PRIMARY KEY,
            telegram_id BIGINT UNIQUE NOT NULL
        );
        """
        async with self.connection() as conn:
            await conn.execute(users_sql)
            await conn.execute(block_sql)

    async def get_user(self, telegram_id: int) -> Optional[Dict[str, Any]]:
        row = await self.fetchrow("SELECT * FROM users WHERE telegram_id=$1", telegram_id)
        return dict(row) if row else None

    async def upsert_user(
            self,
            telegram_id: int,
            app_status: Optional[str] = None,
            order: Optional[Dict[str, Any]] = None,
            last_message_id: Optional[int] = None,
    ) -> None:
        # Всегда превращаем в строку для БД
        order_to_save = json.dumps(order) if isinstance(order, dict) else order

        await self.execute(
            """
            INSERT INTO users (telegram_id, app_status, "order", last_message_id)
            VALUES ($1, $2, $3, $4)
            ON CONFLICT (telegram_id)
            DO UPDATE SET
              app_status = EXCLUDED.app_status,
              "order" = EXCLUDED."order",
              last_message_id = EXCLUDED.last_message_id,
              updated_at = now();
            """,
            telegram_id,
            app_status,
            order_to_save,
            last_message_id,
        )

    async def update_user_fields(
            self,
            telegram_id: int,
            *,
            app_status: Optional[str] = None,
            order: Optional[Dict[str, Any]] = None,
            last_message_id: Optional[int] = None,
            reset_order: bool = False,
            reset_last_message: bool = False,
    ) -> None:
        current = await self.get_user(telegram_id)
        if current is None:
            await self.upsert_user(telegram_id, app_status=app_status, order=order, last_message_id=last_message_id)
            return

        # Определяем, что сохранять в order
        if reset_order:
            new_order_data = None
        elif order is not None:
            new_order_data = order  # Новый словарь
        else:
            new_order_data = current.get("order")  # Старый словарь или строка

        # Финальная конвертация в строку для asyncpg
        order_json = json.dumps(new_order_data) if isinstance(new_order_data, dict) else new_order_data

        new_last = None if reset_last_message else (
            last_message_id if last_message_id is not None else current.get("last_message_id"))
        new_status = app_status if app_status is not None else current.get("app_status")

        await self.execute(
            """
            UPDATE users
            SET app_status=$2, "order"=$3, last_message_id=$4, updated_at=now()
            WHERE telegram_id=$1
            """,
            telegram_id,
            new_status,
            order_json,
            new_last,
        )

    async def set_block(self, telegram_id: int) -> None:
        await self.execute(
            "INSERT INTO block (telegram_id) VALUES ($1) ON CONFLICT (telegram_id) DO NOTHING",
            telegram_id,
        )

    async def clear_block(self, telegram_id: int) -> None:
        await self.execute("DELETE FROM block WHERE telegram_id=$1", telegram_id)

    async def is_blocked(self, telegram_id: int) -> bool:
        row = await self.fetchrow("SELECT 1 FROM block WHERE telegram_id=$1", telegram_id)
        return row is not None


