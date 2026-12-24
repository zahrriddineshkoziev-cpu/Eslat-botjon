"""🎂 Tug'ilgan kunlar."""
import html

from aiogram import F, Router
from aiogram.fsm.context import FSMContext
from aiogram.fsm.state import State, StatesGroup
from aiogram.types import Message

import database as db
import parsers
from keyboards import BTN_BDAY, MENU_TEXTS, kb_for

router = Router()


class BdayForm(StatesGroup):
    waiting = State()


SAMPLE = (
    "🎂 <b>Tug'ilgan kun</b>\n\n"
    "Quyidagi namunadagidek yuboring:\n\n"
    "<code>7-dekabr. Mening tug'ilgan kunim</code>\n"
    "<code>15-mart. Akamning tug'ilgan kuni</code>\n\n"
    "Har yili shu sanada soat 00:00 da tabriklayman.\n"
    "Bekor qilish: /cancel"
)


@router.message(F.text == BTN_BDAY)
async def btn_bday(m: Message, state: FSMContext):
    await db.upsert_user(m.from_user.id)
    await state.set_state(BdayForm.waiting)
    await m.answer(SAMPLE)


@router.message(BdayForm.waiting, F.text, ~F.text.in_(MENU_TEXTS))
async def got_bday(m: Message, state: FSMContext):
    try:
        day, month, kind, who = parsers.parse_birthday(m.text)
    except ValueError:
        await m.answer("❌ Sanani tushunmadim. Namuna:\n<code>7-dekabr. Mening tug'ilgan kunim</code>\n"
                       "Qayta yuboring yoki /cancel.")
        return
    await db.add_birthday(m.from_user.id, day, month, kind, who)
    await state.clear()
    d = parsers.fmt_date(day, month)
    whom = "sizning tug'ilgan kuningiz" if kind == "self" else f"{who} tug'ilgan kuni"
    await m.answer(f"✅ Saqlandi: {d} — {html.escape(whom)}.\nHar yili shu kuni soat 00:00 da tabriklayman 🎉",
                   reply_markup=await kb_for(m.from_user.id))
