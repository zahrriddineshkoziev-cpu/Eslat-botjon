"""Foydalanuvchi yuborgan matnlarni tahlil qilish (vaqt, sana, tugʻilgan kun, muhim ish)."""
import calendar
import re
from datetime import datetime

UZ_MONTHS = ["yanvar", "fevral", "mart", "aprel", "may", "iyun",
             "iyul", "avgust", "sentabr", "oktabr", "noyabr", "dekabr"]

_MONTH_KEYS = [("yan", 1), ("fev", 2), ("mar", 3), ("apr", 4), ("may", 5), ("iyun", 6),
               ("iyul", 7), ("avg", 8), ("sen", 9), ("okt", 10), ("noy", 11), ("dek", 12)]


def norm(s: str) -> str:
    for ch in ("ʻ", "ʼ", "’", "‘", "`"):
        s = s.replace(ch, "'")
    return s


def month_from_word(word: str):
    w = norm(word).lower()
    for key, num in _MONTH_KEYS:
        if w.startswith(key):
            return num
    return None


def valid_day_month(day: int, month: int) -> bool:
    return 1 <= month <= 12 and 1 <= day <= calendar.monthrange(2024, month)[1]


# ---------- Kundalik ishlar / dorilar ----------
_LINE = re.compile(r"^\s*(\d{1,2})\s*[:.]\s*(\d{2})\s*[.\-–—:)]*\s*(.+?)\s*$")


def parse_schedule(text: str):
    """'8:00. Maktabga boraman' koʻrinishidagi qatorlar. -> ([(HH:MM, nom)], [xato qatorlar])"""
    items, bad = [], []
    for line in text.splitlines():
        if not line.strip():
            continue
        m = _LINE.match(line)
        if not m:
            bad.append(line.strip())
            continue
        h, mi, title = int(m.group(1)), int(m.group(2)), m.group(3)
        if h > 23 or mi > 59:
            bad.append(line.strip())
            continue
        items.append((f"{h:02d}:{mi:02d}", title[:200]))
    return items, bad


# ---------- Tugʻilgan kun ----------
_REL = [
    ("aka", "akangning"), ("uka", "ukangning"), ("opa", "opangning"),
    ("singil", "singlingning"), ("ona", "onangning"), ("oyi", "onangning"),
    ("ota", "otangning"), ("dada", "otangning"), ("do'st", "do'stingning"),
    ("dost", "do'stingning"), ("buvi", "buvingning"), ("bobo", "bobongning"),
    ("amak", "amakingning"), ("tog'a", "tog'angning"), ("xola", "xolangning"),
    ("amma", "ammangning"), ("jiyan", "jiyaningning"), ("o'g'il", "o'g'lingning"),
    ("qizi", "qizingning"), ("xotin", "turmush o'rtog'ingning"),
]
_CUT = re.compile(r"(?i)[\s,]*(ning\s+)?tu[gG]['ʻʼ’`]?ilgan.*$")


def who_from(rest: str):
    """-> ('self', '') yoki ('other', 'akangning')"""
    s = norm(rest).lower().strip()
    if not s:
        return "other", "yaqin insoningizning"
    for stem, phrase in _REL:
        if re.search(r"\b" + re.escape(stem), s):
            return "other", phrase
    if re.search(r"\b(mening|men|meni|o'zim|o'zimning)\b", s):
        return "self", ""
    name = _CUT.sub("", norm(rest)).strip(" .,:-–—")
    if not name:
        return "other", "yaqin insoningizning"
    if not name.lower().endswith("ning"):
        name += "ning"
    return "other", name


def parse_birthday(text: str):
    """'7-dekabr. Mening tugʻilgan kunim' -> (day, month, kind, who). Xato boʻlsa ValueError."""
    t = text.strip()
    day = month = None
    rest = ""
    m = re.match(r"^(\d{1,2})\s*[-.\s]*\s*([^\W\d_]+)[\s.,\-–—:]*(.*)$", t, re.S)
    if m and month_from_word(m.group(2)):
        day, month, rest = int(m.group(1)), month_from_word(m.group(2)), m.group(3)
    else:
        m = re.match(r"^(\d{1,2})\s*[./-]\s*(\d{1,2})[\s.,\-–—:]*(.*)$", t, re.S)
        if m:
            day, month, rest = int(m.group(1)), int(m.group(2)), m.group(3)
    if day is None or not valid_day_month(day, month):
        raise ValueError("sana")
    kind, who = who_from(rest)
    return day, month, kind, who


# ---------- Muhim ish ----------
def parse_event(text: str):
    """'23-dekabr 2026 yil. Soat 18:00 da Uchrashuv' -> (datetime, nom). Xato boʻlsa ValueError."""
    t = text.strip()
    day = month = year = None
    m = re.search(r"(\d{1,2})\s*[-.\s]*\s*([^\W\d_]+)\s*,?\s*(\d{4})", t)
    if m and month_from_word(m.group(2)):
        day, month, year = int(m.group(1)), month_from_word(m.group(2)), int(m.group(3))
    else:
        m = re.search(r"(\d{1,2})\s*[./-]\s*(\d{1,2})\s*[./-]\s*(\d{4})", t)
        if m:
            day, month, year = int(m.group(1)), int(m.group(2)), int(m.group(3))
    if day is None:
        raise ValueError("sana")
    rest = t[m.end():]
    tm = re.search(r"(\d{1,2})\s*[:.]\s*(\d{2})", rest)
    if not tm:
        raise ValueError("vaqt")
    h, mi = int(tm.group(1)), int(tm.group(2))
    title = re.sub(r"^\s*(da\b|dan\b)?[\s.,\-–—:]*", "", rest[tm.end():]).strip()
    if not title:
        raise ValueError("nom")
    try:
        run_at = datetime(year, month, day, h, mi)
    except ValueError:
        raise ValueError("sana")
    return run_at, title[:200]


def fmt_date(day: int, month: int) -> str:
    return f"{day}-{UZ_MONTHS[month - 1]}"
