import aiosqlite
import json
from datetime import datetime

DB_PATH = "narben.db"

async def init_db():
    async with aiosqlite.connect(DB_PATH) as db:
        await db.execute("""
            CREATE TABLE IF NOT EXISTS users (
                id INTEGER PRIMARY KEY,
                telegram_id INTEGER UNIQUE,
                username TEXT,
                full_name TEXT,
                language TEXT DEFAULT 'ru',
                phone TEXT,
                created_at TEXT DEFAULT CURRENT_TIMESTAMP
            )
        """)
        await db.execute("""
            CREATE TABLE IF NOT EXISTS cart (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                telegram_id INTEGER,
                product_id TEXT,
                product_name TEXT,
                size TEXT,
                quantity INTEGER DEFAULT 1,
                price INTEGER
            )
        """)
        await db.execute("""
            CREATE TABLE IF NOT EXISTS orders (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                telegram_id INTEGER,
                items TEXT,
                total INTEGER,
                payment_method TEXT,
                status TEXT DEFAULT 'pending',
                address TEXT,
                phone TEXT,
                full_name TEXT,
                created_at TEXT DEFAULT CURRENT_TIMESTAMP,
                updated_at TEXT DEFAULT CURRENT_TIMESTAMP
            )
        """)
        await db.commit()

# ── Users ──────────────────────────────────────────────
async def upsert_user(telegram_id, username, full_name, language="ru"):
    async with aiosqlite.connect(DB_PATH) as db:
        await db.execute("""
            INSERT INTO users (telegram_id, username, full_name, language)
            VALUES (?, ?, ?, ?)
            ON CONFLICT(telegram_id) DO UPDATE SET
                username=excluded.username,
                full_name=excluded.full_name
        """, (telegram_id, username, full_name, language))
        await db.commit()

async def get_user_language(telegram_id):
    async with aiosqlite.connect(DB_PATH) as db:
        async with db.execute(
            "SELECT language FROM users WHERE telegram_id=?", (telegram_id,)
        ) as cur:
            row = await cur.fetchone()
            return row[0] if row else "ru"

async def set_user_language(telegram_id, lang):
    async with aiosqlite.connect(DB_PATH) as db:
        await db.execute(
            "UPDATE users SET language=? WHERE telegram_id=?", (lang, telegram_id)
        )
        await db.commit()

# ── Cart ───────────────────────────────────────────────
async def add_to_cart(telegram_id, product_id, product_name, size, price):
    async with aiosqlite.connect(DB_PATH) as db:
        existing = await db.execute(
            "SELECT id, quantity FROM cart WHERE telegram_id=? AND product_id=? AND size=?",
            (telegram_id, product_id, size)
        )
        row = await existing.fetchone()
        if row:
            await db.execute(
                "UPDATE cart SET quantity=quantity+1 WHERE id=?", (row[0],)
            )
        else:
            await db.execute(
                "INSERT INTO cart (telegram_id, product_id, product_name, size, price) VALUES (?,?,?,?,?)",
                (telegram_id, product_id, product_name, size, price)
            )
        await db.commit()

async def get_cart(telegram_id):
    async with aiosqlite.connect(DB_PATH) as db:
        async with db.execute(
            "SELECT id, product_name, size, quantity, price FROM cart WHERE telegram_id=?",
            (telegram_id,)
        ) as cur:
            return await cur.fetchall()

async def clear_cart(telegram_id):
    async with aiosqlite.connect(DB_PATH) as db:
        await db.execute("DELETE FROM cart WHERE telegram_id=?", (telegram_id,))
        await db.commit()

async def remove_cart_item(item_id):
    async with aiosqlite.connect(DB_PATH) as db:
        await db.execute("DELETE FROM cart WHERE id=?", (item_id,))
        await db.commit()

# ── Orders ─────────────────────────────────────────────
async def create_order(telegram_id, items, total, payment_method, address, phone, full_name):
    async with aiosqlite.connect(DB_PATH) as db:
        cursor = await db.execute("""
            INSERT INTO orders (telegram_id, items, total, payment_method, address, phone, full_name)
            VALUES (?,?,?,?,?,?,?)
        """, (telegram_id, json.dumps(items, ensure_ascii=False), total, payment_method, address, phone, full_name))
        await db.commit()
        return cursor.lastrowid

async def get_order(order_id):
    async with aiosqlite.connect(DB_PATH) as db:
        async with db.execute("SELECT * FROM orders WHERE id=?", (order_id,)) as cur:
            return await cur.fetchone()

async def get_user_orders(telegram_id):
    async with aiosqlite.connect(DB_PATH) as db:
        async with db.execute(
            "SELECT id, total, status, payment_method, created_at FROM orders WHERE telegram_id=? ORDER BY id DESC",
            (telegram_id,)
        ) as cur:
            return await cur.fetchall()

async def update_order_status(order_id, status):
    async with aiosqlite.connect(DB_PATH) as db:
        await db.execute(
            "UPDATE orders SET status=?, updated_at=? WHERE id=?",
            (status, datetime.now().isoformat(), order_id)
        )
        await db.commit()
