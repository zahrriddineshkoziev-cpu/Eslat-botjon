import libsql_client
from config import TURSO_DATABASE_URL, TURSO_AUTH_TOKEN

_db = None
SCHEMA = """
CREATE TABLE IF NOT EXISTS users(
  user_id INTEGER PRIMARY KEY,
  active INTEGER NOT NULL DEFAULT 1,
  prayer_on INTEGER NOT NULL DEFAULT 0,
  city_label TEXT, city_api TEXT
);
CREATE TABLE IF NOT EXISTS tasks(
  id INTEGER PRIMARY KEY AUTOINCREMENT,
  user_id INTEGER NOT NULL, kind TEXT NOT NULL, time TEXT NOT NULL, title TEXT NOT NULL
);
CREATE INDEX IF NOT EXISTS idx_tasks_time ON tasks(time);
CREATE TABLE IF NOT EXISTS birthdays(
  id INTEGER PRIMARY KEY AUTOINCREMENT,
  user_id INTEGER NOT NULL, day INTEGER NOT NULL, month INTEGER NOT NULL,
  kind TEXT NOT NULL, who TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS events(
  id INTEGER PRIMARY KEY AUTOINCREMENT,
  user_id INTEGER NOT NULL, run_at TEXT NOT NULL, remind_at TEXT NOT NULL, title TEXT NOT NULL,
  remind_sent INTEGER NOT NULL DEFAULT 0, start_sent INTEGER NOT NULL DEFAULT 0
);
CREATE TABLE IF NOT EXISTS sent_log(key TEXT PRIMARY KEY, created TEXT NOT NULL);
"""

_schema_done = False

def _client():
    url = TURSO_DATABASE_URL.replace("libsql://", "https://", 1)
    return libsql_client.create_client(url=url, auth_token=TURSO_AUTH_TOKEN)

async def init():
    global _schema_done
    if not _schema_done:
        client = _client()
        try:
            for stmt in SCHEMA.split(";"):
                if stmt.strip():
                    await client.execute(stmt)
        finally:
            await client.close()
        _schema_done = True

async def close():
    pass

async def _all(sql, args=()):
    client = _client()
    try:
        rs = await client.execute(sql, list(args))
        return [dict(zip(rs.columns, row)) for row in rs.rows]
    finally:
        await client.close()

class _Result:
    def __init__(self, rowcount): self.rowcount = rowcount

async def _run(sql, args=()):
    client = _client()
    try:
        rs = await client.execute(sql, list(args))
        return _Result(rs.rows_affected)
    finally:
        await client.close()

# ---- foydalanuvchi ----
async def upsert_user(uid):
    await _run("INSERT INTO users(user_id) VALUES(?) ON CONFLICT(user_id) DO UPDATE SET active=1", (uid,))


async def get_user(uid):
    rows = await _all("SELECT * FROM users WHERE user_id=?", (uid,))
    return rows[0] if rows else None


async def set_active(uid, val):
    await _run("UPDATE users SET active=? WHERE user_id=?", (val, uid))


async def set_prayer(uid, on):
    await _run("UPDATE users SET prayer_on=? WHERE user_id=?", (1 if on else 0, uid))


async def set_city(uid, label, api):
    await _run("UPDATE users SET city_label=?, city_api=? WHERE user_id=?", (label, api, uid))


async def prayer_users():
    return await _all("SELECT user_id, city_api FROM users WHERE active=1 AND prayer_on=1 AND city_api IS NOT NULL")


# ---- qoʻshish ----
async def add_tasks(uid, kind, items):
    for t, title in items:
        await _run("INSERT INTO tasks(user_id,kind,time,title) VALUES(?,?,?,?)", (uid, kind, t, title))


async def add_birthday(uid, day, month, kind, who):
    await _run("INSERT INTO birthdays(user_id,day,month,kind,who) VALUES(?,?,?,?,?)",
               (uid, day, month, kind, who))


async def add_event(uid, run_at, remind_at, title):
    await _run("INSERT INTO events(user_id,run_at,remind_at,title) VALUES(?,?,?,?)",
               (uid, run_at, remind_at, title))


# ---- roʻyxat / oʻchirish ----
async def list_items(uid):
    return {
        "task": await _all("SELECT * FROM tasks WHERE user_id=? AND kind='task' ORDER BY time", (uid,)),
        "med": await _all("SELECT * FROM tasks WHERE user_id=? AND kind='med' ORDER BY time", (uid,)),
        "bday": await _all("SELECT * FROM birthdays WHERE user_id=? ORDER BY month, day", (uid,)),
        "event": await _all("SELECT * FROM events WHERE user_id=? AND start_sent=0 ORDER BY run_at", (uid,)),
    }


_TABLES = {"task": "tasks", "med": "tasks", "bday": "birthdays", "event": "events"}


async def delete_item(uid, kind, item_id):
    table = _TABLES[kind]
    await _run(f"DELETE FROM {table} WHERE id=? AND user_id=?", (item_id, uid))


# ---- rejalashtiruvchi uchun ----
async def due_tasks(times):
    q = ",".join("?" * len(times))
    return await _all(
        f"SELECT t.* FROM tasks t JOIN users u ON u.user_id=t.user_id "
        f"WHERE u.active=1 AND t.time IN ({q})", tuple(times))


async def due_birthdays(pairs):
    cond = " OR ".join("(b.day=? AND b.month=?)" for _ in pairs)
    args = tuple(x for p in pairs for x in p)
    return await _all(
        f"SELECT b.* FROM birthdays b JOIN users u ON u.user_id=b.user_id "
        f"WHERE u.active=1 AND ({cond})", args)


async def expire_events(limit_str):
    await _run("UPDATE events SET remind_sent=1, start_sent=1 WHERE run_at < ?", (limit_str,))


async def due_remind(now_str):
    return await _all(
        "SELECT e.* FROM events e JOIN users u ON u.user_id=e.user_id "
        "WHERE u.active=1 AND e.remind_sent=0 AND e.remind_at<=?", (now_str,))


async def due_start(now_str):
    return await _all(
        "SELECT e.* FROM events e JOIN users u ON u.user_id=e.user_id "
        "WHERE u.active=1 AND e.start_sent=0 AND e.run_at<=?", (now_str,))


async def mark_event(event_id, field):
    assert field in ("remind_sent", "start_sent")
    await _run(f"UPDATE events SET {field}=1 WHERE id=?", (event_id,))


# ---- takroriy yuborishdan himoya ----
async def mark_sent(key) -> bool:
    cur = await _run("INSERT OR IGNORE INTO sent_log(key,created) VALUES(?,datetime('now'))", (key,))
    return cur.rowcount == 1


async def unmark_sent(key):
    await _run("DELETE FROM sent_log WHERE key=?", (key,))


async def cleanup_log():
    await _run("DELETE FROM sent_log WHERE created < datetime('now','-3 days')")
