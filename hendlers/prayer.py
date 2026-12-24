"""🕌 Namoz eslatmasi (yoqish/o'chirish, shahar tanlash)."""
import html

from aiogram import F, Router
from aiogram.exceptions import TelegramBadRequest
from aiogram.fsm.context import FSMContext
from aiogram.fsm.state import State, StatesGroup
from aiogram.types import CallbackQuery, Message

import database as db
import parsers
import prayer as prayer_api  # yuqori darajadagi prayer.py (API)
from config import now_naive
from keyboards import (BTN_PRAYER_OFF, BTN_PRAYER_ON, CITIES, MENU_TEXTS, change_city_kb,
                       cities_kb, main_kb)

router = Router()


class PrayerForm(StatesGroup):
    city = State()


async def enable_prayer(uid: int, label: str, api: str, target: Message):
    await db.set_city(uid, label, api)
    await db.set_prayer(uid, True)
    await target.answer(f"📍 Shahar: <b>{html.escape(label)}</b>\nNomozni eslatish yoqildi ✅",
                        reply_markup=main_kb(True))


@router.message(F.text.in_({BTN_PRAYER_ON, BTN_PRAYER_OFF}))
async def btn_prayer(m: Message, state: FSMContext):
    await state.clear()
    uid = m.from_user.id
    await db.upsert_user(uid)
    u = await db.get_user(uid)
    if u["prayer_on"]:
        await db.set_prayer(uid, False)
        await m.answer("Nomozni eslatish o'chirildi ❌", reply_markup=main_kb(False))
        return
    if not u["city_api"]:
        await m.answer("🕌 Namoz vaqtlarini aniq hisoblashim uchun shahringizni tanlang:",
                       reply_markup=cities_kb())
        return
    await db.set_prayer(uid, True)
    await m.answer("Nomozni eslatish yoqildi ✅", reply_markup=main_kb(True))
    await m.answer(f"📍 Shahar: <b>{html.escape(u['city_label'])}</b>", reply_markup=change_city_kb())


@router.callback_query(F.data.startswith("city:"))
async def cb_city(cb: CallbackQuery, state: FSMContext):
    arg = cb.data.split(":", 1)[1]
    if arg == "change":
        await cb.message.answer("Shahringizni tanlang:", reply_markup=cities_kb())
        await cb.answer()
        return
    if arg == "other":
        await state.set_state(PrayerForm.city)
        await cb.message.answer("Shahar nomini yozing (lotin harflarida, masalan: Kokand):")
        await cb.answer()
        return
    label, api = CITIES[int(arg)]
    if not await prayer_api.get_times(api, now_naive().date()):
        await cb.answer("Hozir namoz vaqtlarini olib bo'lmadi. Birozdan keyin urinib ko'ring.", show_alert=True)
        return
    await cb.answer()
    try:
        await cb.message.edit_text(f"📍 Shahar tanlandi: <b>{label}</b>")
    except TelegramBadRequest:
        pass
    await enable_prayer(cb.from_user.id, label, api, cb.message)


@router.message(PrayerForm.city, F.text, ~F.text.in_(MENU_TEXTS))
async def got_city(m: Message, state: FSMContext):
    name = parsers.norm(m.text).strip()
    if not name or len(name) > 40:
        await m.answer("Shahar nomini to'g'ri yozing.")
        return
    if not await prayer_api.get_times(name, now_naive().date()):
        await m.answer("❌ Bu shahar topilmadi yoki hozir vaqtlarni olib bo'lmadi. "
                       "Lotin harflarida qayta yozing (masalan: Kokand) yoki /cancel.")
        return
    await state.clear()
    await enable_prayer(m.from_user.id, name.title(), name, m)
