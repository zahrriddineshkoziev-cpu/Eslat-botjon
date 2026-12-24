import database as db
from aiogram.types import InlineKeyboardButton, InlineKeyboardMarkup, KeyboardButton, ReplyKeyboardMarkup

BTN_TASKS = "📅 Kundalik ishlarni belgilash"
BTN_PRAYER_ON = "🕌 Namoz vaqtini eslatish"
BTN_PRAYER_OFF = "🕌 Namoz vaqtini o'chirish"
BTN_MED = "💊 Dori vaqtini eslatish"
BTN_BDAY = "🎂 Tug'ilgan kun belgilash"
BTN_EVENT = "⭐ Muhim ishlarni belgilash"
BTN_LIST = "📋 Mening eslatmalarim"

# (tugmadagi nom, API uchun nom)
CITIES = [("Toshkent", "Tashkent"), ("Samarqand", "Samarkand"), ("Buxoro", "Bukhara"),
          ("Andijon", "Andijan"), ("Namangan", "Namangan"), ("Farg'ona", "Fergana"),
          ("Qarshi", "Karshi"), ("Nukus", "Nukus"), ("Urganch", "Urgench"),
          ("Termiz", "Termez"), ("Jizzax", "Jizzakh"), ("Guliston", "Gulistan"),
          ("Navoiy", "Navoi")]


def main_kb(prayer_on: bool) -> ReplyKeyboardMarkup:
    prayer_btn = BTN_PRAYER_OFF if prayer_on else BTN_PRAYER_ON
    return ReplyKeyboardMarkup(
        keyboard=[
            [KeyboardButton(text=BTN_TASKS)],
            [KeyboardButton(text=prayer_btn)],
            [KeyboardButton(text=BTN_MED)],
            [KeyboardButton(text=BTN_BDAY)],
            [KeyboardButton(text=BTN_EVENT)],
            [KeyboardButton(text=BTN_LIST)],
        ],
        resize_keyboard=True,
    )


def cities_kb() -> InlineKeyboardMarkup:
    rows, row = [], []
    for i, (label, _) in enumerate(CITIES):
        row.append(InlineKeyboardButton(text=label, callback_data=f"city:{i}"))
        if len(row) == 2:
            rows.append(row)
            row = []
    if row:
        rows.append(row)
    rows.append([InlineKeyboardButton(text="✍️ Boshqa shahar", callback_data="city:other")])
    return InlineKeyboardMarkup(inline_keyboard=rows)


def change_city_kb() -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="📍 Shaharni o'zgartirish", callback_data="city:change")]])


MENU_TEXTS = {BTN_TASKS, BTN_PRAYER_ON, BTN_PRAYER_OFF, BTN_MED, BTN_BDAY, BTN_EVENT, BTN_LIST}


async def kb_for(uid: int) -> ReplyKeyboardMarkup:
    """Foydalanuvchi holatiga mos asosiy menyu."""
    u = await db.get_user(uid)
    return main_kb(bool(u and u["prayer_on"]))
