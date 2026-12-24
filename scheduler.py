"""Har daqiqada ishlaydigan eslatma yuboruvchi.

Har daqiqa bazadan shu daqiqaga tegishli eslatmalar tekshiriladi.
Bot oʻchib yoqilsa ham eslatmalar yoʻqolmaydi (hammasi bazada), takroriy yuborish
esa sent_log jadvali orqali oldi olinadi.
"""
import asyncio
import logging
import random
from datetime import datetime, timedelta

from aiogram import Bot
from aiogram.exceptions import TelegramForbiddenError
from aiogram.types import FSInputFile

import database as db
import prayer
from config import ASSETS_DIR, TZ
from parsers import UZ_MONTHS, fmt_date
import html

log = logging.getLogger("scheduler")

MED_PRE = [
    "💊 Eslatma: 5 daqiqadan keyin ({t}) «{n}» ichishingiz kerak. Tayyorlanib qo'ying.",
    "💊 Hurmatli foydalanuvchi, 5 daqiqadan so'ng ({t}) «{n}» ichish vaqti. Iltimos, unutmang.",
    "💊 Salomatligingiz uchun: {t} da «{n}» ichishingiz zarur. 5 daqiqa qoldi.",
]
MED_NOW = [
    "💊 {t} bo'ldi. «{n}» ichishingiz zarur. Iltimos, ichib oling.",
    "💊 Dori vaqti bo'ldi ({t}). Marhamat, «{n}» ichib oling.",
    "💊 {t}. Iltimos, «{n}» ichishni unutmang. Sog'ligingiz muhim!",
]
SELF_GREETS = [
    "Tug'ilgan kuningiz muborak bo'lsin! Sizga sihat-salomatlik, baxt va yangi marralar tilayman 🎂",
    "Yangi yoshingiz quvonch va omad olib kelsin! Orzularingiz ushalsin 🎈",
    "Tug'ilgan kuningiz bilan! Hayotingiz mazmunli, uyingiz fayzli bo'lsin 🌟",
]
OTHER_GREETS = [
    "Uni tabriklashni unutmang! Tabrik matni:\n\n«Tug'ilgan kuning muborak bo'lsin! Sihat-salomatlik, baxt-saodat va barcha orzularing ushalishini tilayman 🎂»",
    "Qo'ng'iroq qiling yoki xabar yuboring! Tabrik matni:\n\n«Yangi yoshing qutlug' bo'lsin! Hayotingda faqat yaxshi kunlar, quvonch va omad hamroh bo'lsin 🎈»",
    "Tabriklashni unutmang! Tabrik matni:\n\n«Tug'ilgan kuning bilan! Doimo xursand, sog' va omadli bo'l. Seni juda qadrlayman 🌟»",
]

_audio_ids: dict = {}


def shift(now: datetime, minutes: int) -> str:
    return (now + timedelta(minutes=minutes)).strftime("%H:%M")


def human_delta(minutes: int) -> str:
    if minutes >= 60:
        h, r = divmod(minutes, 60)
        return f"{h} soat" + (f" {r} daqiqa" if r else "")
    return f"{max(minutes, 1)} daqiqa"


async def safe_send(bot: Bot, uid: int, text: str, key: str) -> bool:
    if not await db.mark_sent(key):
        return False
    try:
        await bot.send_message(uid, text)
        await asyncio.sleep(0.05)
        return True
    except TelegramForbiddenError:
        await db.set_active(uid, 0)  # bot bloklangan
        return False
    except Exception as e:
        log.warning("Yuborib boʻlmadi (%s): %s", uid, e)
        await db.unmark_sent(key)  # keyingi daqiqada qayta uriniladi
        return False


async def send_azon(bot: Bot, uid: int, name: str):
    fname = "azon.mp3"
    if name == "Bomdod" and (ASSETS_DIR / "azon_bomdod.mp3").exists():
        fname = "azon_bomdod.mp3"
    path = ASSETS_DIR / fname
    if not path.exists():
        return
    try:
        fid = _audio_ids.get(fname)
        if fid:
            await bot.send_audio(uid, fid, title="Azon")
        else:
            msg = await bot.send_audio(uid, FSInputFile(path), title="Azon")
            _audio_ids[fname] = msg.audio.file_id
    except TelegramForbiddenError:
        await db.set_active(uid, 0)
    except Exception as e:
        log.warning("Azon yuborilmadi (%s): %s", uid, e)


async def process_minute(bot: Bot, now: datetime):
    ms = now.strftime("%H:%M")
    day = now.strftime("%Y-%m-%d")
    now_str = now.strftime("%Y-%m-%d %H:%M")

    # 1) Kundalik ishlar va dorilar
    for r in await db.due_tasks([ms, shift(now, -5), shift(now, 5)]):
        uid, t, title = r["user_id"], r["time"], html.escape(r["title"])
        if r["kind"] == "task":
            if t == ms:
                await safe_send(bot, uid, f"⏰ {t}. {title}\nVaqti bo'ldi!", f"task:{r['id']}:{day}:now")
            elif t == shift(now, -5):
                await safe_send(bot, uid, f"⏰ Eslatma ({t}): {title}\nUnutmang!", f"task:{r['id']}:{day}:late")
        else:
            if t == shift(now, 5):
                txt = random.choice(MED_PRE).format(t=t, n=title)
                await safe_send(bot, uid, txt, f"med:{r['id']}:{day}:pre")
            elif t == ms:
                txt = random.choice(MED_NOW).format(t=t, n=title)
                await safe_send(bot, uid, txt, f"med:{r['id']}:{day}:now")

    # 2) Tugʻilgan kunlar (00:00 dan keyin birinchi soat ichida, takrorlanmaydi)
    if now.hour == 0:
        pairs = [(now.day, now.month)]
        is_leap = now.year % 4 == 0 and (now.year % 100 != 0 or now.year % 400 == 0)
        if now.month == 2 and now.day == 28 and not is_leap:
            pairs.append((29, 2))
        for b in await db.due_birthdays(pairs):
            d = fmt_date(b["day"], b["month"])
            if b["kind"] == "self":
                text = f"🎉 Bugun {d} — sizning tug'ilgan kuningiz!\n\n{random.choice(SELF_GREETS)}"
            else:
                text = f"🎉 Bugun {d} va {html.escape(b['who'])} tug'ilgan kuni!\n\n{random.choice(OTHER_GREETS)}"
            await safe_send(bot, b["user_id"], text, f"bday:{b['id']}:{now.year}")

    # 3) Muhim ishlar
    await db.expire_events((now - timedelta(hours=1)).strftime("%Y-%m-%d %H:%M"))
    for e in await db.due_remind(now_str):
        run_at = datetime.strptime(e["run_at"], "%Y-%m-%d %H:%M")
        left = int((run_at - now).total_seconds() // 60)
        text = f"⏳ {human_delta(left)}dan keyin «{html.escape(e['title'])}»ga borishingiz zarur."
        await safe_send(bot, e["user_id"], text, f"event:{e['id']}:remind")
        await db.mark_event(e["id"], "remind_sent")
    for e in await db.due_start(now_str):
        text = f"📌 Hozir «{html.escape(e['title'])}» vaqti keldi!"
        await safe_send(bot, e["user_id"], text, f"event:{e['id']}:start")
        await db.mark_event(e["id"], "start_sent")

    # 4) Namoz vaqtlari
    by_city: dict = {}
    for u in await db.prayer_users():
        by_city.setdefault(u["city_api"], []).append(u["user_id"])
    for city, uids in by_city.items():
        times = await prayer.get_times(city, now.date())
        if not times:
            continue
        for name, t in times.items():
            if t == shift(now, 10):
                for uid in uids:
                    await safe_send(bot, uid, f"🕌 {name} namoziga 10 daqiqa qoldi, tayyorgarlik ko'ring.",
                                    f"pray:{uid}:{day}:{name}:pre")
            elif t == ms:
                for uid in uids:
                    sent = await safe_send(bot, uid, f"🕌 {name} namozi vaqti bo'ldi!",
                                           f"pray:{uid}:{day}:{name}:now")
                    if sent:
                        await send_azon(bot, uid, name)

    if ms == "03:00":
        await db.cleanup_log()


async def run_ticker(bot: Bot):
    last = datetime.now(TZ).replace(tzinfo=None, second=0, microsecond=0) - timedelta(minutes=2)
    while True:
        now = datetime.now(TZ).replace(tzinfo=None, second=0, microsecond=0)
        m = last + timedelta(minutes=1)
        while m <= now:  # oʻtkazib yuborilgan daqiqalarni ham qamrab oladi
            try:
                await process_minute(bot, m)
            except Exception:
                log.exception("process_minute xatosi")
            last = m
            m += timedelta(minutes=1)
        await asyncio.sleep(60 - datetime.now(TZ).second + 0.5)
