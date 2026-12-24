"""📋 Eslatmalarni ko'rish/o'chirish va umumiy fallback (eng oxirgi router)."""
import html

from aiogram import F, Router
from aiogram.exceptions import TelegramBadRequest
from aiogram.filters import StateFilter
from aiogram.fsm.context import FSMContext
from aiogram.types import CallbackQuery, InlineKeyboardButton, InlineKeyboardMarkup, Message

import database as db
import parsers
from keyboards import BTN_LIST, kb_for

router = Router()


async def render_list(uid: int):
    items = await db.list_items(uid)
    lines, rows = [], []

    def add_btn(kind, row, label):
        rows.append([InlineKeyboardButton(text=f"❌ {label[:40]}", callback_data=f"del:{kind}:{row['id']}")])

    if items["task"]:
        lines.append("📅 <b>Kundalik ishlar</b>")
        for r in items["task"]:
            lines.append(f"• {r['time']} — {html.escape(r['title'])}")
            add_btn("task", r, f"{r['time']} {r['title']}")
    if items["med"]:
        lines.append("\n💊 <b>Dorilar</b>")
        for r in items["med"]:
            lines.append(f"• {r['time']} — {html.escape(r['title'])}")
            add_btn("med", r, f"{r['time']} {r['title']}")
    if items["bday"]:
        lines.append("\n🎂 <b>Tug'ilgan kunlar</b>")
        for r in items["bday"]:
            who = "Sizniki" if r["kind"] == "self" else r["who"]
            d = parsers.fmt_date(r["day"], r["month"])
            lines.append(f"• {d} — {html.escape(who)}")
            add_btn("bday", r, f"{d} {who}")
    if items["event"]:
        lines.append("\n⭐ <b>Muhim ishlar</b>")
        for r in items["event"]:
            lines.append(f"• {r['run_at']} — {html.escape(r['title'])}")
            add_btn("event", r, f"{r['run_at'][5:]} {r['title']}")
    if not lines:
        return "Hozircha eslatmalar yo'q. Menyudan kerakli bo'limni tanlang 👇", None
    lines.append("\nO'chirish uchun tugmani bosing 👇")
    return "\n".join(lines), InlineKeyboardMarkup(inline_keyboard=rows)


@router.message(F.text == BTN_LIST)
async def btn_list(m: Message, state: FSMContext):
    await state.clear()
    await db.upsert_user(m.from_user.id)
    text, kb = await render_list(m.from_user.id)
    await m.answer(text, reply_markup=kb)


@router.callback_query(F.data.startswith("del:"))
async def cb_delete(cb: CallbackQuery):
    _, kind, item_id = cb.data.split(":")
    await db.delete_item(cb.from_user.id, kind, int(item_id))
    text, kb = await render_list(cb.from_user.id)
    try:
        await cb.message.edit_text(text, reply_markup=kb)
    except TelegramBadRequest:
        pass
    await cb.answer("O'chirildi ✅")


@router.message(StateFilter(None), F.text)
async def fallback(m: Message):
    await db.upsert_user(m.from_user.id)
    await m.answer("Menyudan kerakli bo'limni tanlang 👇", reply_markup=await kb_for(m.from_user.id))
