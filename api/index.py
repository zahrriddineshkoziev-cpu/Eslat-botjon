import asyncio, os, sys
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from flask import Flask, request, jsonify
from aiogram import Bot, Dispatcher
from aiogram.client.default import DefaultBotProperties
from aiogram.enums import ParseMode
from aiogram.fsm.storage.memory import MemoryStorage
from aiogram.types import Update, BotCommand
import database as db
from config import BOT_TOKEN, CRON_SECRET, now_naive
from handlers import get_router
from scheduler import process_minute
from datetime import timedelta

app = Flask(__name__)
dp = Dispatcher(storage=MemoryStorage())
dp.include_router(get_router())

def make_bot():
    return Bot(BOT_TOKEN, default=DefaultBotProperties(parse_mode=ParseMode.HTML))

@app.route('/')
def index():
    return "Eslatma bot ishlayapti ✅"

@app.route('/api/webhook', methods=['POST'])
def webhook():
    data = request.get_json(force=True)
    async def process():
        await db.init()
        async with make_bot() as bot:
            update = Update.model_validate(data, context={"bot": bot})
            await dp.feed_update(bot, update)
    asyncio.run(process())
    return jsonify(ok=True)

@app.route('/api/tick')
def tick():
    if CRON_SECRET and request.args.get("key") != CRON_SECRET:
        return jsonify(ok=False), 403
    async def process():
        await db.init()
        async with make_bot() as bot:
            now = now_naive()
            await process_minute(bot, now - timedelta(minutes=1))
            await process_minute(bot, now)
    asyncio.run(process())
    return jsonify(ok=True)

@app.route('/api/set-webhook')
def set_webhook():
    async def process():
        async with make_bot() as bot:
            await bot.set_my_commands([BotCommand(command="start", description="Botni ishga tushirish"), BotCommand(command="cancel", description="Bekor qilish")])
            return await bot.set_webhook("https://" + request.host + "/api/webhook", drop_pending_updates=True)
    return jsonify(ok=asyncio.run(process()), webhook="https://" + request.host + "/api/webhook")

@app.route('/api/health')
def health():
    return jsonify(ok=True, token_set=bool(BOT_TOKEN))
