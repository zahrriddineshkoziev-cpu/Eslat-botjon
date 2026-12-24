"""⭐ Muhim ishlar."""
import html
from datetime import timedelta

from aiogram import F, Router
from aiogram.fsm.context import FSMContext
from aiogram.fsm.state import State, StatesGroup
from aiogram.types import Message

import database as db
import parsers
from config import now_naive
from keyboards import BTN_EVENT, MENU_TEXTS, kb_for

router = Router()


class EventForm(StatesGroup):
    waiting = State()


SAMPLE = (
    "⭐ <b>Muhim ish</b>\n\n"
    "Quyidagi namunadagidek yuboring:\n\n"
    "<code>23-dekabr 2026 yil. Soat 18:00 da Uchrashuv</code>\n\n"
    "Ish vaqtidan 2 soat oldin eslataman.\n"
    "Bekor qilish: /cancel"
)


@router.message(F.text == BTN_EVENT)
async def btn_event(m: Message, state: FSMContext):
    await db.upsert_user(m.from_user.id)
    await state.set_state(EventForm.waiting)
    await m.answer(SAMPLE)


@router.message(EventForm.waiting, F.text, ~F.text.in_(MENU_TEXTS))
async def got_event(m: Message, state: FSMContext):
    try:
        run_at, title = parsers.parse_event(m.text)
    except ValueError:
        await m.answer("❌ Formatni tushunmadim. Namuna:\n"
                       "<code>23-dekabr 2026 yil. Soat 18:00 da Uchrashuv</code>\nQayta yuboring yoki /cancel.")
        return
    now = now_naive()
    if run_at <= now:
        await m.answer("❌ Xatolik: bu sana o'tib ketgan. Iltimos, kelajakdagi sanani kiriting.")
        return
    remind_at = run_at - timedelta(hours=2)
    soon = remind_at <= now
    if soon:
        remind_at = now
    fmt = "%Y-%m-%d %H:%M"
    await db.add_event(m.from_user.id, run_at.strftime(fmt), remind_at.strftime(fmt), title)
    await state.clear()
    text = f"✅ Saqlandi: {run_at.strftime('%d.%m.%Y %H:%M')} — {html.escape(title)}\n"
    if soon:
        text += "Ish vaqtigacha 2 soatdan kam qolgan, shuning uchun eslatma hoziroq yuboriladi."
    else:
        text += f"⏳ Eslatma: {remind_at.strftime('%d.%m.%Y %H:%M')} da (2 soat oldin)."
    await m.answer(text, reply_markup=await kb_for(m.from_user.id))
