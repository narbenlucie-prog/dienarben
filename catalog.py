from aiogram import Router, F
from aiogram.types import Message, CallbackQuery
from aiogram.fsm.context import FSMContext

import database as db
from catalog import t, PRODUCTS
from keyboards import catalog_keyboard, product_keyboard, cart_keyboard, main_menu

router = Router()


# ── Catalog ────────────────────────────────────────────
@router.message(F.text.in_(["🧶 Каталог", "🧶 Catalog"]))
async def show_catalog(message: Message):
    lang = await db.get_user_language(message.from_user.id)
    await message.answer(
        "Narbën — One Size" if lang == "en" else "Narbën — One Size",
        reply_markup=catalog_keyboard(lang)
    )


@router.callback_query(F.data.startswith("product:"))
async def show_product(callback: CallbackQuery):
    product_id = callback.data.split(":")[1]
    lang = await db.get_user_language(callback.from_user.id)
    product = PRODUCTS.get(product_id)
    if not product:
        await callback.answer("Product not found")
        return

    name = product[f"name_{lang}"]
    desc = product[f"desc_{lang}"]
    price = product["price"]
    text = f"<b>{name}</b>\n\n{desc}\n\n💰 <b>{price} ₽</b>"

    await callback.message.answer(
        text,
        parse_mode="HTML",
        reply_markup=product_keyboard(product_id, lang)
    )
    await callback.answer()


@router.callback_query(F.data == "back_catalog")
async def back_catalog(callback: CallbackQuery):
    lang = await db.get_user_language(callback.from_user.id)
    await callback.message.edit_reply_markup(reply_markup=None)
    await callback.message.answer(
        "Narbën — One Size",
        reply_markup=catalog_keyboard(lang)
    )
    await callback.answer()


# ── Add to cart ────────────────────────────────────────
@router.callback_query(F.data.startswith("addcart:"))
async def add_to_cart(callback: CallbackQuery):
    product_id = callback.data.split(":")[1]
    lang = await db.get_user_language(callback.from_user.id)
    product = PRODUCTS.get(product_id)
    if not product:
        await callback.answer("Not found")
        return

    await db.add_to_cart(
        callback.from_user.id,
        product["id"],
        product[f"name_{lang}"],
        product["size"],
        product["price"]
    )
    await callback.answer(t(lang, "added"), show_alert=True)


# ── Cart ───────────────────────────────────────────────
@router.message(F.text.in_(["🛒 Корзина", "🛒 Cart"]))
async def show_cart(message: Message):
    await _show_cart(message, message.from_user.id)


@router.callback_query(F.data == "showcart")
async def show_cart_cb(callback: CallbackQuery):
    await _show_cart(callback.message, callback.from_user.id)
    await callback.answer()


async def _show_cart(message_obj, user_id):
    lang = await db.get_user_language(user_id)
    items = await db.get_cart(user_id)
    if not items:
        await message_obj.answer(t(lang, "cart_empty"))
        return

    lines = []
    total = 0
    for item_id, name, size, qty, price in items:
        subtotal = qty * price
        total += subtotal
        lines.append(f"• {name}\n  {size} × {qty} = {subtotal} ₽")

    text = f"{t(lang, 'cart_title')}\n\n" + "\n\n".join(lines) + f"\n\n{t(lang, 'cart_total')}: <b>{total} ₽</b>"
    await message_obj.answer(text, parse_mode="HTML", reply_markup=cart_keyboard(items, lang))


@router.callback_query(F.data.startswith("removeitem:"))
async def remove_item(callback: CallbackQuery):
    item_id = int(callback.data.split(":")[1])
    lang = await db.get_user_language(callback.from_user.id)
    await db.remove_cart_item(item_id)
    await callback.answer("Удалено" if lang == "ru" else "Removed")
    await callback.message.delete()
    await _show_cart(callback.message, callback.from_user.id)


@router.callback_query(F.data == "clearcart")
async def clear_cart(callback: CallbackQuery):
    lang = await db.get_user_language(callback.from_user.id)
    await db.clear_cart(callback.from_user.id)
    await callback.message.edit_text(t(lang, "cart_empty"))
    await callback.answer()
