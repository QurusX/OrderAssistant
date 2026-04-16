import json
import logging
from datetime import datetime, timezone
from typing import Optional

from openai import AsyncOpenAI
from app.models import OrderData

logger = logging.getLogger(__name__)

ORDER_SCHEMA = {
    "type": "object",
    "properties": {
        "order_date": {"type": ["string", "null"]},
        "order_time": {"type": ["string", "null"]},
        "order_close": {"type": ["string", "null"]},
        "address": {"type": ["string", "null"]},
        "client": {"type": ["string", "null"]},
        "problem": {"type": ["string", "null"]},
        "phone": {"type": ["string", "null"]},
        "master": {"type": ["string", "null"]},
        "status": {"type": ["string", "null"]},
        "order_amount": {"type": ["string", "null"]},
        "spares": {"type": ["string", "null"]},
        "total_salary": {"type": ["string", "null"]},
        "for_change": {"type": ["string", "null"]},
        "my_salary": {"type": ["string", "null"]},
        "adv": {"type": ["string", "null"]},
        "city": {"type": ["string", "null"]},
    },
    "required": [
        "order_date", "order_time", "order_close", "address", "client",
        "problem", "phone", "master", "status", "order_amount",
        "spares", "total_salary", "for_change", "my_salary", "adv", "city"
    ],
    "additionalProperties": False
}

NEW_ORDER_INSTRUCTIONS = """Task: Extract order data from text.
Rules:
- If it says "introduced himself as Alexander (name)" then that goes in the "problem" column.
- If you don't understand where to put some information, then add it to the problem.
- Fields can't start from math signs (-, +) like phone.
- Current date (format YYYY-MM-DD): {today}
"""

EDIT_ORDER_INSTRUCTIONS = """You are an AI processing orders. Update the current order state with new information.
- If you don't understand where to put some information, then add it to the problem.
- Fields can't start from math signs (-, +) like phone.
- Current date: {today}
"""


class LlmService:
    def __init__(self, api_key: str, base_url: Optional[str] = None):
        self.client = AsyncOpenAI(api_key=api_key, base_url=base_url)
        self.model = "gpt-4.1-mini"

    async def parse_new_order(self, text: str) -> OrderData:
        today = datetime.now(timezone.utc).date().isoformat()
        try:
            response = await self.client.responses.create(
                model=self.model,
                instructions=NEW_ORDER_INSTRUCTIONS.format(today=today),
                input=text,
                text={
                    "format": {
                        "type": "json_schema",
                        "name": "order_parsing",
                        "strict": True,
                        "schema": ORDER_SCHEMA
                    }
                }
            )
            data = json.loads(response.output_text)
            return OrderData(**data)
        except Exception as e:
            logger.error(f"Failed to parse new order: {e}")
            raise

    async def parse_edit_order(self, text: str, current: Optional[OrderData] = None) -> OrderData:
        today = datetime.now(timezone.utc).date().isoformat()

        instructions = EDIT_ORDER_INSTRUCTIONS.format(today=today)
        instructions += "\nCRITICAL: You must return the FULL updated JSON object. If a field is not mentioned in the changes, keep its value from the 'Current order state'."

        user_input = text
        if current:
            current_json = json.dumps(current.model_dump(exclude_none=True), ensure_ascii=False, indent=2)
            user_input = f"Current order state:\n{current_json}\n\nUser request for changes:\n{text}"

        try:
            response = await self.client.responses.create(
                model=self.model,
                instructions=instructions,
                input=user_input,
                text={
                    "format": {
                        "type": "json_schema",
                        "name": "order_editing",
                        "strict": True,
                        "schema": ORDER_SCHEMA
                    }
                }
            )
            data = json.loads(response.output_text)
            patch = OrderData(**data)
            if current:
                return current.merge_with(patch)
            return patch
        except Exception as e:
            logger.error(f"Failed to parse edit order: {e}")
            raise
