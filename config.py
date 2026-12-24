import os
from pathlib import Path
from zoneinfo import ZoneInfo

from dotenv import load_dotenv

BASE_DIR = Path(__file__).resolve().parent
load_dotenv(BASE_DIR / ".env")

BOT_TOKEN = os.getenv("BOT_TOKEN", "").strip()
TZ = ZoneInfo(os.getenv("TIMEZONE", "Asia/Tashkent"))
DB_PATH = os.getenv("DB_PATH", str(BASE_DIR / "eslatma.db"))
PRAYER_METHOD = os.getenv("PRAYER_METHOD", "3")
PRAYER_SCHOOL = os.getenv("PRAYER_SCHOOL", "1")
ASSETS_DIR = BASE_DIR / "assets"


def now_naive():
    """Hozirgi mahalliy vaqt (soniyasiz, tz-siz)."""
    from datetime import datetime
    return datetime.now(TZ).replace(tzinfo=None, second=0, microsecond=0)

TURSO_DATABASE_URL = os.getenv("TURSO_DATABASE_URL", "").strip()
TURSO_AUTH_TOKEN = os.getenv("TURSO_AUTH_TOKEN", "").strip()
CRON_SECRET = os.getenv("CRON_SECRET", "").strip()
