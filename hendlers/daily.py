"""📅 Kundalik ishlar."""
import html

from aiogram import F, Router
from aiogram.fsm.context import FSMContext
from aiogram.fsm.state import State, StatesGroup
from aiogram.types import Message

import database as db
import parsers
from keyboards import BTN_TASKS, MENU_TEXTS, kb_for

router = Router()


class DailyForm(StatesGroup):
    waiting = State()


SAMPLE = (
    "📅 <b>Kundalik ishlar</b>\n\n"
    "Quyidagi namunadagidek yuboring (har qatorda bitta ish):\n\n"
    "<code>6:00. Uyqudan turaman\n8:00. Maktabga boraman\n14:00. Trenirovkaga boraman\n"
    "18:00. Noutbukda ish qilaman\n22:00. Uxlayman</code>\n\n"
    "Har bir ish uchun kuniga 2 marta eslataman: aynan vaqtida va 5 daqiqadan keyin.\n"
    "Bekor qilish: /cancel"
)


async def save_schedule(m: Message, state: FSMContext, kind: str):
    """Kundalik ish ('task') va dori ('med') uchun umumiy saqlash funksiyasi."""
    items, bad = parsers.parse_schedule(m.text)
    if not items:
        sample = "8:00. Maktabga boraman" if kind == "task" else "8:00. Dori nomi"
        await m.answer("❌ Format noto'g'ri. Har qatorni shunday yozing:\n"
                       f"<code>{sample}</code>\nQayta yuboring yoki /cancel.")
        return
    await db.add_tasks(m.from_user.id, kind, items)
    await state.clear()
    lines = "\n".join(f"• {t} — {html.escape(n)}" for t, n in items)
    extra = ""
    if bad:
        extra = "\n\n⚠️ Tushunilmagan qatorlar o'tkazib yuborildi:\n" + "\n".join(html.escape(b) for b in bad)
    what = ("Har kuni aynan vaqtida va 5 daqiqadan keyin eslataman."
            if kind == "task" else "Har kuni 5 daqiqa oldin va vaqtida eslataman.")
    await m.answer(f"✅ Saqlandi:\n{lines}\n\n{what}{extra}", reply_markup=await kb_for(m.from_user.id))


@router.message(F.text == BTN_TASKS)
async def btn_tasks(m: Message, state: FSMContext):
    await db.upsert_user(m.from_user.id)
    await state.set_state(DailyForm.waiting)
    await m.answer(SAMPLE)


@router.message(DailyForm.waiting, F.text, ~F.text.in_(MENU_TEXTS))
async def got_tasks(m: Message, state: FSMContext):
    await save_schedule(m, state, "task")
