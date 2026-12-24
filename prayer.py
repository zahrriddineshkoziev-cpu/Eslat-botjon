"""Namoz vaqtlari (Aladhan API)."""
import logging
import re
import time
from datetime import date

import aiohttp

from config import PRAYER_METHOD, PRAYER_SCHOOL

log = logging.getLogger("prayer")

PRAYERS = [("Fajr", "Bomdod"), ("Dhuhr", "Peshin"), ("Asr", "Asr"),
           ("Maghrib", "Shom"), ("Isha", "Xufton")]

_cache: dict = {}
_fail_until: dict = {}


async def get_times(city: str, d: date):
    """-> {'Bomdod': '05:43', ...} yoki None"""
    key = (city.lower(), d)
    if key in _cache:
        return _cache[key]
    if _fail_until.get(key, 0) > time.time():
        return None
    url = f"https://api.aladhan.com/v1/timingsByCity/{d.strftime('%d-%m-%Y')}"
    params = {"city": city, "country": "Uzbekistan",
              "method": PRAYER_METHOD, "school": PRAYER_SCHOOL}
    try:
        timeout = aiohttp.ClientTimeout(total=15)
        async with aiohttp.ClientSession(timeout=timeout) as s:
            async with s.get(url, params=params) as r:
                data = await r.json(content_type=None)
        if data.get("code") != 200:
            raise RuntimeError(f"API javobi: {data.get('status')}")
        tm = data["data"]["timings"]
        res = {}
        for api_name, uz in PRAYERS:
            mm = re.match(r"(\d{1,2}):(\d{2})", tm[api_name])
            res[uz] = f"{int(mm.group(1)):02d}:{mm.group(2)}"
    except Exception as e:
        log.warning("Namoz vaqtini olib boʻlmadi (%s): %s", city, e)
        _fail_until[key] = time.time() + 300  # 5 daqiqadan keyin qayta urinadi
        return None
    for k in [k for k in _cache if k[1] < d]:
        _cache.pop(k, None)
    _cache[key] = res
    return res
