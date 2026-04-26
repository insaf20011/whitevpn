import asyncio
import logging
from aiogram import Bot, Dispatcher, types, F
from aiogram.filters import Command
from aiogram.utils.keyboard import InlineKeyboardBuilder
from aiogram.fsm.context import FSMContext
from aiogram.fsm.state import State, StatesGroup
from aiogram.types import LabeledPrice, PreCheckoutQuery

# --- НАСТРОЙКИ ---
TOKEN = "8553287050:AAFAbJlxlJwtVAiezSHHSqRg40VC_Wg1oXg"
ADMIN_ID = 5248344207  # Ваш ID (цифрами)

logging.basicConfig(level=logging.INFO)
bot = Bot(token=TOKEN)
dp = Dispatcher()

class Feedback(StatesGroup):
    waiting_for_reply = State()

# Данные городов и районов
DATA = {
    "Москва": ["ЦАО", "САО", "ЮАО"],
    "Санкт-Петербург": ["Центральный", "Приморский", "Невский"],
    "Новосибирск": ["Ленинский", "Октябрьский", "Центральный"],
    "Екатеринбург": ["Орджоникидзевский", "Чкаловский", "Верх-Исетский"],
    "Казань": ["Вахитовский", "Советский", "Ново-Савиновский"],
    "Нижний Новгород": ["Автозаводский", "Нижегородский", "Сормовский"],
    "Челябинск": ["Калининский", "Курчатовский", "Тракторозаводский"],
    "Красноярск": ["Советский", "Октябрьский", "Свердловский"],
    "Самара": ["Промышленный", "Кировский", "Октябрьский"],
    "Уфа": ["Кировский", "Октябрьский", "Калининский"],
    "Ростов-на-Дону": ["Ворошиловский", "Советский", "Первомайский"],
    "Омск": ["Центральный", "Советский", "Кировский"],
    "Краснодар": ["Прикубанский", "Карасунский", "Центральный"],
    "Воронеж": ["Коминтерновский", "Левобережный", "Советский"],
    "Пермь": ["Свердловский", "Мотовилихинский", "Индустриальный"],
    "Волгоград": ["Дзержинский", "Красноармейский", "Тракторозаводский"],
}

# Товары (название: цена_в_звездах)
PRODUCTS = {
    "hoodie_1": {"name": "Худи 1", "price": 2600},
    "hoodie_2": {"name": "Худи 2", "price": 5200},
    "hoodie_3": {"name": "Худи 3", "price": 7800},
}

WELCOME_TEXT = (
    "Добро пожаловать в <b>EUPHORIA SHOP!</b>\n"
    "У нас только качественный товар!\n\n"
    "По всем вопросам обращайтесь — <code>/manager сообщение</code>\n\n"
    "Пожалуйста, выберите ваш город:"
)

# --- КЛАВИАТУРЫ ---

def get_start_keyboard():
    builder = InlineKeyboardBuilder()
    for city in DATA.keys():
        builder.button(text=city, callback_data=f"city_{city}")
    builder.button(text="📜 Правила и Оферта", callback_data="show_rules")
    builder.adjust(2)
    return builder.as_markup()

def get_districts_keyboard(city):
    builder = InlineKeyboardBuilder()
    for district in DATA[city]:
        builder.button(text=district, callback_data=f"dist_{city}_{district}")
    builder.button(text="⬅️ Назад", callback_data="back_to_cities")
    builder.adjust(1)
    return builder.as_markup()

def get_products_keyboard(city, district):
    builder = InlineKeyboardBuilder()
    for key, item in PRODUCTS.items():
        # В кнопке пишем руб, но платить будем звездами
        builder.button(text=f"{item['name']} — {item['price']} руб", callback_data=f"buy_{key}")
    builder.button(text="⬅️ К районам", callback_data=f"city_{city}")
    builder.adjust(1)
    return builder.as_markup()

# --- ЛОГИКА ---

@dp.message(Command("start"))
async def cmd_start(message: types.Message):
    await message.answer(WELCOME_TEXT, reply_markup=get_start_keyboard(), parse_mode="HTML")

@dp.callback_query(F.data == "show_rules")
async def cb_rules(callback: types.CallbackQuery):
    rules = "<b>📜 ПРАВИЛА МАГАЗИНА</b>\n\n1. Никаких возвратов.\n2. Только цифровой контент."
    await callback.message.answer(rules, parse_mode="HTML")
    await callback.answer()

@dp.callback_query(F.data.startswith("city_"))
async def callbacks_city(callback: types.CallbackQuery):
    city = callback.data.split("_")[1]
    await callback.message.edit_text(f"📍 Город: {city}\nВыберите район:", reply_markup=get_districts_keyboard(city))

@dp.callback_query(F.data == "back_to_cities")
async def back_to_cities(callback: types.CallbackQuery):
    await callback.message.edit_text(WELCOME_TEXT, reply_markup=get_start_keyboard(), parse_mode="HTML")

@dp.callback_query(F.data.startswith("dist_"))
async def callbacks_dist(callback: types.CallbackQuery):
    data = callback.data.split("_")
    city, district = data[1], data[2]
    await callback.message.edit_text(
        f"📍 {city}, район {district}\n\n<b>Выберите товар для покупки:</b>",
        reply_markup=get_products_keyboard(city, district),
        parse_mode="HTML"
    )

# --- ОПЛАТА ЗВЕЗДАМИ ---

@dp.callback_query(F.data.startswith("buy_"))
async def create_invoice(callback: types.CallbackQuery):
    product_key = callback.data.replace("buy_", "") 
    
    if product_key in PRODUCTS:
        product = PRODUCTS[product_key]

        # Создание счета (Invoice)
        await callback.message.answer_invoice(
            title=f"Оплата {product['name']}",
            description=f"Покупка товара {product['name']} через Telegram Stars",
            payload=f"payload_{product_key}",
            currency="XTR",
            prices=[LabeledPrice(label=product['name'], amount=product['price'])],
        )
        await callback.answer()
    else:
        await callback.answer("❌ Товар не найден", show_alert=True)

    # Создание счета (Invoice)
    await callback.message.answer_invoice(
        title=f"Оплата {product['name']}",
        description=f"Покупка товара в районе через Telegram Stars",
        payload=f"payload_{product_key}",
        currency="XTR",  # Валюта - Звезды
        prices=[LabeledPrice(label=product['name'], amount=product['price'])],
    )
    await callback.answer()

# Подтверждение возможности оплаты (обязательно для Telegram)
@dp.pre_checkout_query()
async def process_pre_checkout(pre_checkout_query: PreCheckoutQuery):
    await bot.answer_pre_checkout_query(pre_checkout_query.id, ok=True)

# После успешной оплаты
@dp.message(F.successful_payment)
async def success_payment_handler(message: types.Message):
    await message.answer(
        "❤️ <b>Оплата прошла успешно!</b>\n\n"
        "Ваш товар Худи уже подготавливается. Ожидайте сообщения от менеджера или выдачи координат.",
        parse_mode="HTML"
    )
    # Уведомление админу об оплате
    await bot.send_message(
        ADMIN_ID, 
        f"💰 <b>НОВАЯ ОПЛАТА!</b>\nПользователь: @{message.from_user.username}\nСумма: {message.successful_payment.total_amount} Stars"
    )

# --- МЕНЕДЖЕР (ОБРАТНАЯ СВЯЗЬ) ---

@dp.message(Command("manager"))
async def cmd_manager(message: types.Message):
    text = message.text.replace("/manager", "").strip()
    if not text:
        await message.answer("❌ Напишите текст: <code>/manager Ваш вопрос</code>", parse_mode="HTML")
        return
    builder = InlineKeyboardBuilder()
    builder.button(text="Ответить", callback_data=f"reply_{message.from_user.id}")
    await bot.send_message(
        ADMIN_ID,
        text=f"📬 <b>Запрос!</b>\nОт: @{message.from_user.username}\nТекст: {text}",
        reply_markup=builder.as_markup(),
        parse_mode="HTML"
    )
    await message.answer("✅ Отправлено менеджеру.")

@dp.callback_query(F.data.startswith("reply_"))
async def cb_reply(callback: types.CallbackQuery, state: FSMContext):
    user_id = callback.data.split("_")[1]
    await state.update_data(reply_to_user_id=user_id)
    await state.set_state(Feedback.waiting_for_reply)
    await callback.message.answer(f"✍️ Пишите ответ для {user_id}:")
    await callback.answer()

@dp.message(Feedback.waiting_for_reply)
async def process_admin_reply(message: types.Message, state: FSMContext):
    if message.from_user.id != ADMIN_ID: return
    data = await state.get_data()
    user_id = data.get("reply_to_user_id")
    try:
        await bot.send_message(user_id, f"✉️ <b>Ответ менеджера:</b>\n\n{message.text}", parse_mode="HTML")
        await message.answer("✅ Отправлено.")
    except:
        await message.answer("❌ Ошибка отправки.")
    await state.clear()

async def main():
    await bot.delete_webhook(drop_pending_updates=True)
    await dp.start_polling(bot)

if __name__ == "__main__":
    asyncio.run(main())