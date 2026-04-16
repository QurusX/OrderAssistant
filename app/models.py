"""Модели данных для бота."""
import json
from typing import Any, Dict, Optional

from pydantic import BaseModel, field_validator, model_validator


class User(BaseModel):
    """Модель пользователя."""
    id: Optional[int] = None
    telegram_id: int
    app_status: Optional[str] = None
    order: Optional[Dict[str, Any]] = None
    last_message_id: Optional[int] = None

    @field_validator("order", mode="before")
    @classmethod
    def parse_json_order(cls, v):
        if isinstance(v, str):
            try:
                return json.loads(v)
            except:
                return v
        return v

    @classmethod
    def from_db_row(cls, row: Dict[str, Any]) -> "User":
        return cls(**row)

class OrderData(BaseModel):
    order_date: Optional[str] = None
    order_time: Optional[str] = None
    order_close: Optional[str] = None
    address: Optional[str] = None
    client: Optional[str] = None
    problem: Optional[str] = None
    phone: Optional[str] = None
    master: Optional[str] = None
    status: Optional[str] = None
    order_amount: Optional[str] = None
    spares: Optional[str] = None
    total_salary: Optional[str] = None
    for_change: Optional[str] = None
    my_salary: Optional[str] = None
    adv: Optional[str] = None
    city: Optional[str] = None
    row_number: Optional[int] = None

    @model_validator(mode='before')
    @classmethod
    def all_fields_to_str(cls, data: Any) -> Any:
        if isinstance(data, dict):
            for k, v in data.items():
                if v is not None and k != 'row_number':
                    data[k] = str(v)
        return data

    def to_sheets_dict(self) -> Dict[str, Any]:
        """Преобразовать в формат для Google Sheets."""
        return {
            "Дата_Заказа": self.order_date,
            "Время_Заказа": self.order_time,
            "Дата_Закрытия_Заказа": self.order_close,
            "Адрес": self.address,
            "Клиент": self.client,
            "Проблема": self.problem,
            "Телефон": self.phone,
            "Мастер": self.master,
            "Статус": self.status,
            "Общая": self.order_amount,
            "Зпч": self.spares,
            "Чистыми": self.total_salary,
            "К_сдаче": self.for_change,
            "Чистыми_мои": self.my_salary,
            "Реклама": self.adv,
            "Город": self.city,
        }

    def merge_with(self, patch: "OrderData") -> "OrderData":
        old_data = self.model_dump()
        new_data = patch.model_dump(exclude_none=True)

        for key, value in new_data.items():
            if value is not None and str(value).strip() != "" and value != "null":
                old_data[key] = value
        return OrderData(**old_data)


class SheetOrderRow(BaseModel):
    """Модель строки заказа из Google Sheets."""
    row_number: int
    data: Dict[str, Any]

    @property
    def order_number(self) -> Optional[str]:
        """Номер заказа."""
        return self.data.get("Номер_Заказа")

    @property
    def status(self) -> Optional[str]:
        """Статус заказа."""
        return self.data.get("Статус")

    def to_order_data(self) -> OrderData:
        """Преобразовать в OrderData."""
        return OrderData(
            order_date=self.data.get("Дата_Заказа"),
            order_time=self.data.get("Время_Заказа"),
            order_close=self.data.get("Дата_Закрытия_Заказа"),
            address=self.data.get("Адрес"),
            client=self.data.get("Клиент"),
            problem=self.data.get("Проблема"),
            phone=self.data.get("Телефон"),
            master=self.data.get("Мастер"),
            status=self.data.get("Статус"),
            order_amount=self.data.get("Общая"),
            spares=self.data.get("Зпч"),
            total_salary=self.data.get("Чистыми"),
            for_change=self.data.get("К_сдаче"),
            my_salary=self.data.get("Чистыми_мои"),
            adv=self.data.get("Реклама"),
            city=self.data.get("Город"),
            row_number=self.row_number,
        )


class AppStatus:
    """Константы статусов приложения."""
    AWAITING_ADD_ORDER = "awaiting_add_order"
    AWAITING_EDIT_ORDER = "awaiting_edit_order"
    AWAITING_EDIT_EXIST_ORDER = "awaiting_edit_exist_order"
    AWAITING_FIND_EXIST_ORDER = "awaiting_find_exist_order"
    AWAITING_VIEW_ORDERS = "awaiting_view_orders"

