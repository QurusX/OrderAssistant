from app.models import OrderData

MAIN_GREETING = """
<b>Добро пожаловать в OrderAssistant!</b> 🤖

Я помогу вам быстро записывать и редактировать заказы в Google Таблице.

<b>Доступные команды:</b>
/add_order — Добавить новый заказ (можно текстом или голосом)
/edit_order — Редактировать существующий заказ по его номеру
/menu — Показать это сообщение

<b>Как добавить заказ:</b>
Просто введите /add_order, а затем пришлите детали заказа одним сообщением. 
Например: <i>"Завтра в 10 утра, ул. Ленина 15, клиент Иван, ремонт телевизора, мастер Петр"</i>.

<b>Как редактировать:</b>
Введите /edit_order, укажите номер заказа, а затем скажите, что именно изменить.
"""

ASK_NEW_ORDER = "Пришлите детали заказа (текстом или голосом). \nУкажите: дату, время, адрес, имя клиента, проблему, телефон, мастера."
ASK_EDIT_ORDER = "Укажите, что необходимо изменить в заказе (текстом или голосом)."
ASK_ORDER_NUMBER = "Введите номер заказа для редактирования:"
ADD_CANCELLED = "❌ Добавление заказа отменено"
EDIT_CANCELLED = "❌ Изменение заказа отменено"
ORDER_SAVED = "✅ Заказ успешно сохранен в таблицу!"
ORDER_NOT_FOUND = "🔍 Заказ с таким номером не найден."
PLEASE_WAIT = "🧠 Обрабатываю информацию, пожалуйста, подождите..."

def confirm_new_order_msg(order: OrderData) -> str:
    return (
        "<b>Проверьте данные нового заказа:</b>\n\n"
        f"📅 Дата: {order.order_date or '—'}\n"
        f"⏰ Время: {order.order_time or '—'}\n"
        f"📍 Адрес: {order.address or '—'}\n"
        f"👤 Клиент: {order.client or '—'}\n"
        f"🛠 Проблема: {order.problem or '—'}\n"
        f"📞 Телефон: {order.phone or '—'}\n"
        f"👨‍🔧 Мастер: {order.master or '—'}"
    )

def confirm_edit_order_msg(order: OrderData, date: str) -> str:
    return (
        f"<b>Заказ №{order.row_number or ''} (Дата: {date})</b>\n\n"
        f"⏰ Время: {order.order_time or '—'}\n"
        f"🏁 Закрыт: {order.order_close or '—'}\n"
        f"📍 Адрес: {order.address or '—'}\n"
        f"👤 Клиент: {order.client or '—'}\n"
        f"🛠 Проблема: {order.problem or '—'}\n"
        f"📊 Статус: {order.status or '—'}\n"
        f"💰 Сумма: {order.order_amount or '—'}\n"
        f"🔧 Запчасти: {order.spares or '—'}\n"
        f"💵 Моя ЗП: {order.my_salary or '—'}\n"
        f"📞 Телефон: {order.phone or '—'}\n"
        f"👨‍🔧 Мастер: {order.master or '—'}\n"
        f"🏙 Город: {order.city or '—'}"
    )