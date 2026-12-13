from datetime import datetime

import aiosqlite

from . import aliases

DEFAULT_DRINKS = ["пиво", "водка", "егермейстер", "вино"]


async def init_schema(db: aiosqlite.Connection):
    await db.execute(
        """CREATE TABLE IF NOT EXISTS chat_settings (
            chat_id INTEGER PRIMARY KEY,
            lang TEXT NOT NULL DEFAULT 'ru'
        )"""
    )
    await db.execute(
        """CREATE TABLE IF NOT EXISTS drinks (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            chat_id INTEGER NOT NULL,
            name TEXT NOT NULL,
            is_default INTEGER NOT NULL DEFAULT 0,
            UNIQUE(chat_id, name)
        )"""
    )
    await db.execute(
        """CREATE TABLE IF NOT EXISTS drink_aliases (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            chat_id INTEGER NOT NULL,
            alias TEXT NOT NULL,
            drink_name TEXT NOT NULL,
            UNIQUE(chat_id, alias)
        )"""
    )
    await db.execute(
        """CREATE TABLE IF NOT EXISTS drink_log (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            chat_id INTEGER NOT NULL,
            user_id INTEGER NOT NULL,
            username TEXT NOT NULL,
            drink_name TEXT NOT NULL,
            amount REAL NOT NULL,
            created_at TEXT NOT NULL
        )"""
    )
    await db.execute(
        """CREATE TABLE IF NOT EXISTS add_rate (
            chat_id INTEGER NOT NULL,
            user_id INTEGER NOT NULL,
            add_date TEXT NOT NULL,
            count INTEGER NOT NULL DEFAULT 0,
            PRIMARY KEY (chat_id, user_id, add_date)
        )"""
    )

    for drink in DEFAULT_DRINKS:
        await db.execute(
            "INSERT OR IGNORE INTO drinks (chat_id, name, is_default) VALUES (-1, ?, 1)",
            (drink,),
        )
        for alias in aliases.generate_aliases(drink):
            await db.execute(
                "INSERT OR IGNORE INTO drink_aliases (chat_id, alias, drink_name) VALUES (-1, ?, ?)",
                (alias, drink),
            )

    await _backfill_aliases(db)
    await db.commit()


async def _backfill_aliases(db: aiosqlite.Connection):
    cursor = await db.execute("SELECT chat_id, name FROM drinks")
    all_drinks = await cursor.fetchall()
    for chat_id, name in all_drinks:
        for alias in aliases.generate_aliases(name):
            await db.execute(
                "INSERT OR IGNORE INTO drink_aliases (chat_id, alias, drink_name) VALUES (?, ?, ?)",
                (chat_id, alias, name),
            )
    await db.commit()


async def ensure_chat(db: aiosqlite.Connection, chat_id: int):
    await db.execute(
        "INSERT OR IGNORE INTO chat_settings (chat_id, lang) VALUES (?, 'ru')",
        (chat_id,),
    )

    cursor = await db.execute(
        "SELECT COUNT(*) FROM drinks WHERE chat_id = ?", (chat_id,)
    )
    row = await cursor.fetchone()
    existing = row[0]

    if existing == 0:
        await db.execute(
            "INSERT OR IGNORE INTO drinks (chat_id, name, is_default) SELECT ?, name, 1 FROM drinks WHERE chat_id = -1",
            (chat_id,),
        )
        await db.execute(
            "INSERT OR IGNORE INTO drink_aliases (chat_id, alias, drink_name) SELECT ?, alias, drink_name FROM drink_aliases WHERE chat_id = -1",
            (chat_id,),
        )
        await _add_default_drinks(db, chat_id)

    await db.commit()


async def get_lang(db: aiosqlite.Connection, chat_id: int) -> str:
    cursor = await db.execute(
        "SELECT lang FROM chat_settings WHERE chat_id = ?", (chat_id,)
    )
    row = await cursor.fetchone()
    return row[0] if row else "ru"


async def set_lang(db: aiosqlite.Connection, chat_id: int, lang: str):
    await db.execute(
        "INSERT OR REPLACE INTO chat_settings (chat_id, lang) VALUES (?, ?)",
        (chat_id, lang),
    )
    await db.commit()


async def get_drinks(db: aiosqlite.Connection, chat_id: int):
    cursor = await db.execute(
        "SELECT id, name FROM drinks WHERE chat_id = ? OR chat_id = -1 GROUP BY name ORDER BY MIN(is_default) DESC, name",
        (chat_id,),
    )
    return await cursor.fetchall()


async def get_custom_drinks(db: aiosqlite.Connection, chat_id: int):
    cursor = await db.execute(
        "SELECT id, name FROM drinks WHERE chat_id = ? AND is_default = 0 ORDER BY name",
        (chat_id,),
    )
    return await cursor.fetchall()


async def get_drink_by_id(db: aiosqlite.Connection, drink_id: int):
    cursor = await db.execute(
        "SELECT name FROM drinks WHERE id = ?", (drink_id,)
    )
    row = await cursor.fetchone()
    return row[0] if row else None


async def add_drink(db: aiosqlite.Connection, chat_id: int, name: str) -> bool:
    cursor = await db.execute(
        "SELECT COUNT(*) FROM drinks WHERE chat_id = ? AND name = ?",
        (chat_id, name),
    )
    row = await cursor.fetchone()
    if row[0] > 0:
        return False

    await db.execute(
        "INSERT INTO drinks (chat_id, name, is_default) VALUES (?, ?, 0)",
        (chat_id, name),
    )
    for alias in aliases.generate_aliases(name):
        await db.execute(
            "INSERT OR IGNORE INTO drink_aliases (chat_id, alias, drink_name) VALUES (?, ?, ?)",
            (chat_id, alias, name),
        )
    await db.commit()
    return True


async def delete_drink_by_name(db: aiosqlite.Connection, chat_id: int, name: str):
    canonical = await resolve_drink(db, chat_id, name)

    cursor = await db.execute(
        "SELECT COUNT(*) FROM drinks WHERE chat_id = ? AND name = ? AND is_default = 1",
        (chat_id, canonical),
    )
    row = await cursor.fetchone()
    if row[0] > 0:
        return None

    cursor = await db.execute(
        "SELECT COUNT(*) FROM drinks WHERE chat_id = ? AND name = ?",
        (chat_id, canonical),
    )
    row = await cursor.fetchone()
    if row[0] == 0:
        return None

    await db.execute(
        "DELETE FROM drinks WHERE chat_id = ? AND name = ?", (chat_id, canonical)
    )
    await db.execute(
        "DELETE FROM drink_aliases WHERE chat_id = ? AND drink_name = ?",
        (chat_id, canonical),
    )
    await db.commit()
    return canonical


async def delete_drink(db: aiosqlite.Connection, chat_id: int, name: str) -> bool:
    cursor = await db.execute(
        "SELECT COUNT(*) FROM drinks WHERE chat_id = ? AND name = ? AND is_default = 1",
        (chat_id, name),
    )
    row = await cursor.fetchone()
    if row[0] > 0:
        return False

    await db.execute(
        "DELETE FROM drinks WHERE chat_id = ? AND name = ?", (chat_id, name)
    )
    await db.execute(
        "DELETE FROM drink_aliases WHERE chat_id = ? AND drink_name = ?", (chat_id, name)
    )
    await db.commit()
    return True


async def delete_drink_by_id(db: aiosqlite.Connection, chat_id: int, drink_id: int):
    cursor = await db.execute(
        "SELECT name FROM drinks WHERE id = ? AND chat_id = ? AND is_default = 0",
        (drink_id, chat_id),
    )
    row = await cursor.fetchone()
    if row is None:
        return None

    name = row[0]
    await db.execute("DELETE FROM drinks WHERE id = ?", (drink_id,))
    await db.execute(
        "DELETE FROM drink_aliases WHERE chat_id = ? AND drink_name = ?",
        (chat_id, name),
    )
    await db.commit()
    return name


async def _add_default_drinks(db: aiosqlite.Connection, chat_id: int):
    cursor = await db.execute(
        "SELECT name FROM drinks WHERE chat_id = -1"
    )
    rows = await cursor.fetchall()
    for (name,) in rows:
        for alias in aliases.generate_aliases(name):
            await db.execute(
                "INSERT OR IGNORE INTO drink_aliases (chat_id, alias, drink_name) VALUES (?, ?, ?)",
                (chat_id, alias, name),
            )
    await db.commit()


async def add_default_drinks(db: aiosqlite.Connection, chat_id: int):
    await _add_default_drinks(db, chat_id)


async def drink_exists(db: aiosqlite.Connection, chat_id: int, name: str) -> bool:
    cursor = await db.execute(
        "SELECT COUNT(*) FROM drinks WHERE (chat_id = ? OR chat_id = -1) AND name = ?",
        (chat_id, name),
    )
    row = await cursor.fetchone()
    if row[0] > 0:
        return True

    cursor = await db.execute(
        "SELECT COUNT(*) FROM drink_aliases WHERE (chat_id = ? OR chat_id = -1) AND alias = ?",
        (chat_id, name),
    )
    row = await cursor.fetchone()
    if row[0] > 0:
        return True

    return await _fuzzy_drink(db, chat_id, name) is not None


async def _fuzzy_drink(db: aiosqlite.Connection, chat_id: int, name: str):
    cursor = await db.execute(
        "SELECT DISTINCT name FROM drinks WHERE (chat_id = ? OR chat_id = -1)",
        (chat_id,),
    )
    rows = await cursor.fetchall()
    if not rows:
        return None
    return aliases.match_name(name, [row[0] for row in rows])


async def resolve_drink(db: aiosqlite.Connection, chat_id: int, name: str) -> str:
    cursor = await db.execute(
        "SELECT name FROM drinks WHERE (chat_id = ? OR chat_id = -1) AND name = ? LIMIT 1",
        (chat_id, name),
    )
    row = await cursor.fetchone()
    if row:
        return row[0]

    cursor = await db.execute(
        "SELECT drink_name FROM drink_aliases WHERE (chat_id = ? OR chat_id = -1) AND alias = ? LIMIT 1",
        (chat_id, name),
    )
    row = await cursor.fetchone()
    if row:
        return row[0]

    matched = await _fuzzy_drink(db, chat_id, name)
    return matched if matched else name


async def log_drink(
    db: aiosqlite.Connection,
    chat_id: int,
    user_id: int,
    username: str,
    drink_name: str,
    amount: float,
):
    now = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    await db.execute(
        "INSERT INTO drink_log (chat_id, user_id, username, drink_name, amount, created_at) VALUES (?, ?, ?, ?, ?, ?)",
        (chat_id, user_id, username, drink_name, amount, now),
    )
    await db.commit()


async def get_add_count_today(db: aiosqlite.Connection, chat_id: int, user_id: int) -> int:
    today = datetime.now().strftime("%Y-%m-%d")
    cursor = await db.execute(
        "SELECT COUNT(*) FROM add_rate WHERE chat_id = ? AND user_id = ? AND add_date = ?",
        (chat_id, user_id, today),
    )
    row = await cursor.fetchone()
    return row[0]


async def increment_add_count(db: aiosqlite.Connection, chat_id: int, user_id: int):
    today = datetime.now().strftime("%Y-%m-%d")
    await db.execute(
        """INSERT INTO add_rate (chat_id, user_id, add_date, count) VALUES (?, ?, ?, 1)
         ON CONFLICT(chat_id, user_id, add_date) DO UPDATE SET count = count + 1""",
        (chat_id, user_id, today),
    )
    await db.commit()


async def get_top(db: aiosqlite.Connection, chat_id: int, limit: int = 10):
    cursor = await db.execute(
        "SELECT username, SUM(amount) as total FROM drink_log WHERE chat_id = ? GROUP BY user_id ORDER BY total DESC LIMIT ?",
        (chat_id, limit),
    )
    return await cursor.fetchall()


async def get_top_by_drink(
    db: aiosqlite.Connection, chat_id: int, drink_name: str, limit: int = 10
):
    cursor = await db.execute(
        "SELECT username, SUM(amount) as total FROM drink_log WHERE chat_id = ? AND drink_name = ? GROUP BY user_id ORDER BY total DESC LIMIT ?",
        (chat_id, drink_name, limit),
    )
    return await cursor.fetchall()
