from aiogram import Router, F
from aiogram.types import Message

import database as db
from catalog import t, STATUS_MAP

router = Router()


@router.message(F.text.in_(["📦 Мои заказы", "📦 My Orders"]))
async def my_orders(message: Message):
    lang   = await db.get_user_language(message.from_user.id)
    orders = await db.get_user_orders(message.from_user.id)

    if not orders:
        await message.answer(t(lang, "orders_empty"))
        return

    lines = []
    for order_id, total, status, payment, created_at in orders:
        key = STATUS_MAP.get(status, {}).get(lang, "order_status_pending")
        status_label = t(lang, key)
        date = created_at[:10] if created_at else "—"
        lines.append(f"📦 <b>№{order_id}</b> | {date}\n💰 {total} ₽ | {status_label}\n💳 {payment.upper()}")

    header = "📋 <b>Ваши заказы:</b>\n\n" if lang == "ru" else "📋 <b>Your orders:</b>\n\n"
    await message.answer(header + "\n\n".join(lines), parse_mode="HTML")


@router.message(F.text.in_(["💬 Поддержка", "💬 Support"]))
async def support(message: Message):
    lang = await db.get_user_language(message.from_user.id)
    await message.answer(t(lang, "support_text"))
