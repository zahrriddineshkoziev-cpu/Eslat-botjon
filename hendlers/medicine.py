"""💊 Dori vaqti."""
from aiogram import F, Router
from aiogram.fsm.context import FSMContext
from aiogram.fsm.state import State, StatesGroup
from aiogram.types import Message

import database as db
from keyboards import BTN_MED, MENU_TEXTS
from .daily import save_schedule

router = Router()


class MedForm(StatesGroup):
    waiting = State()


SAMPLE = (
    "💊 <b>Dori vaqti</b>\n\n"
    "Quyidagi namunadagidek yuboring:\n\n"
    "<code>8:00. Dori nomini yozing\n9:00. Dori nomini yozing\n18:00. Dori nomini yozing</code>\n\n"
    "Dori vaqtidan 5 daqiqa oldin eslataman, vaqti kelganda yana muloyim eslatma yuboraman.\n"
    "Bekor qilish: /cancel"
)


@router.message(F.text == BTN_MED)
async def btn_med(m: Message, state: FSMContext):
    await db.upsert_user(m.from_user.id)
    await state.set_state(MedForm.waiting)
    await m.answer(SAMPLE)


@router.message(MedForm.waiting, F.text, ~F.text.in_(MENU_TEXTS))
async def got_meds(m: Message, state: FSMContext):
    await save_schedule(m, state, "med")
