import asyncio
import logging
import os

from aiogram import Bot, Dispatcher, F
from aiogram.types import Message, CallbackQuery
from aiogram.filters import CommandStart, Command
from aiogram.fsm.storage.memory import MemoryStorage

import database as db
from catalog import t
from keyboards import main_menu
from handlers import catalog, checkout, orders

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(name)s: %(message)s"
)
logger = logging.getLogger(__name__)

BOT_TOKEN = os.getenv("BOT_TOKEN", "")
ADMIN_ID  = int(os.getenv("ADMIN_TELEGRAM_ID", "0"))


async def main():
    if not BOT_TOKEN:
        raise ValueError("BOT_TOKEN environment variable is not set!")

    await db.init_db()

    bot = Bot(token=BOT_TOKEN)
    dp  = Dispatcher(storage=MemoryStorage())

    # Register routers
    dp.include_router(catalog.router)
    dp.include_router(checkout.router)
    dp.include_router(orders.router)

    # ── /start ─────────────────────────────────────────
    @dp.message(CommandStart())
    async def cmd_start(message: Message):
        lang = "ru"
        # Detect language from Telegram locale
        if message.from_user.language_code and not message.from_user.language_code.startswith("ru"):
            lang = "en"

        await db.upsert_user(
            message.from_user.id,
            message.from_user.username,
            message.from_user.full_name,
            lang
        )
        await message.answer(
            t(lang, "welcome"),
            parse_mode="HTML",
            reply_markup=main_menu(lang)
        )

    # ── /admin ─────────────────────────────────────────
    @dp.message(Command("admin"))
    async def cmd_admin(message: Message):
        if message.from_user.id != ADMIN_ID:
            return
        await message.answer(
            "🔧 <b>Админ-панель Narbën</b>\n\n"
            "Доступные команды:\n"
            "/stats — статистика\n"
            "/orders_all — все заказы\n\n"
            "Управление заказами — через кнопки в уведомлениях.",
            parse_mode="HTML"
        )

    @dp.message(Command("stats"))
    async def cmd_stats(message: Message):
        if message.from_user.id != ADMIN_ID:
            return
        async with __import__("aiosqlite").connect(db.DB_PATH) as conn:
            async with conn.execute("SELECT COUNT(*) FROM orders") as cur:
                total_orders = (await cur.fetchone())[0]
            async with conn.execute("SELECT COUNT(*) FROM orders WHERE status='delivered'") as cur:
                delivered = (await cur.fetchone())[0]
            async with conn.execute("SELECT SUM(total) FROM orders WHERE status NOT IN ('cancelled','pending')") as cur:
                revenue = (await cur.fetchone())[0] or 0
            async with conn.execute("SELECT COUNT(*) FROM users") as cur:
                users = (await cur.fetchone())[0]

        await message.answer(
            f"📊 <b>Статистика Narbën</b>\n\n"
            f"👥 Пользователей: {users}\n"
            f"🛍 Заказов всего: {total_orders}\n"
            f"📦 Доставлено: {delivered}\n"
            f"💰 Выручка: {revenue:,} ₽",
            parse_mode="HTML"
        )

    # ── Language toggle ────────────────────────────────
    @dp.message(F.text.in_(["🌐 EN", "🌐 RU"]))
    async def toggle_language(message: Message):
        current = await db.get_user_language(message.from_user.id)
        new_lang = "en" if current == "ru" else "ru"
        await db.set_user_language(message.from_user.id, new_lang)
        await message.answer(
            t(new_lang, "welcome"),
            parse_mode="HTML",
            reply_markup=main_menu(new_lang)
        )

    # ── Run ────────────────────────────────────────────
    logger.info("Narbën bot starting...")
    await dp.start_polling(bot, allowed_updates=dp.resolve_used_update_types())


if __name__ == "__main__":
    asyncio.run(main())
