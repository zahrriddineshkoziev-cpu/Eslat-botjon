from aiogram import Router
from aiogram.filters import Command, CommandStart
from aiogram.fsm.context import FSMContext
from aiogram.types import Message

import database as db
from keyboards import kb_for

router = Router()

WELCOME = (
    "Assalomu alaykum! 👋 Men <b>Eslatma botman</b>.\n\n"
    "Men sizga quyidagilarni eslataman:\n"
    "📅 Kundalik ishlaringizni\n"
    "🕌 Namoz vaqtlarini (azon bilan)\n"
    "💊 Dori ichish vaqtini\n"
    "🎂 Tug'ilgan kunlarni (har yili tabriklayman)\n"
    "⭐ Muhim ishlarni (2 soat oldin)\n\n"
    "Quyidagi menyudan kerakli bo'limni tanlang 👇"
)


@router.message(CommandStart())
async def cmd_start(m: Message, state: FSMContext):
    await state.clear()
    await db.upsert_user(m.from_user.id)
    await m.answer(WELCOME, reply_markup=await kb_for(m.from_user.id))


@router.message(Command("cancel"))
async def cmd_cancel(m: Message, state: FSMContext):
    await state.clear()
    await db.upsert_user(m.from_user.id)
    await m.answer("Bekor qilindi.", reply_markup=await kb_for(m.from_user.id))
