# Narbën Bot — Инструкция по запуску

## Структура проекта
```
narben_bot/
├── bot.py              # Точка входа
├── catalog.py          # Товары и переводы
├── database.py         # SQLite база данных
├── keyboards.py        # Клавиатуры и кнопки
├── handlers/
│   ├── catalog.py      # Каталог и корзина
│   ├── checkout.py     # Оформление и оплата
│   └── orders.py       # История заказов
├── requirements.txt
├── railway.toml        # Деплой на Railway
└── .env.example        # Шаблон переменных окружения
```

---

## Шаг 1 — Создать бота

1. Открой [@BotFather](https://t.me/BotFather) в Telegram
2. Отправь `/newbot`
3. Введи имя: `Narbën`
4. Введи username: `narben_shop_bot` (или любой свободный)
5. Скопируй полученный **токен**

---

## Шаг 2 — Узнать свой Telegram ID

Напиши боту [@userinfobot](https://t.me/userinfobot) — он пришлёт твой числовой ID (например `123456789`)

---

## Шаг 3 — Деплой на Railway (бесплатно)

1. Зарегистрируйся на [railway.app](https://railway.app) (через GitHub)
2. Нажми **New Project → Deploy from GitHub repo**
3. Загрузи папку `narben_bot` в новый GitHub-репозиторий
4. В Railway нажми **Variables** и добавь:

| Ключ | Значение |
|------|----------|
| `BOT_TOKEN` | токен от BotFather |
| `ADMIN_TELEGRAM_ID` | твой числовой ID |
| `SBP_PHONE` | +7XXXXXXXXXX |
| `SBP_BANK` | Сбербанк |
| `CRYPTO_WALLET` | адрес USDT TRC-20 |
| `USDT_RATE` | 90 (курс ₽/USDT) |

5. Railway сам запустит бота — увидишь `Narbën bot starting...` в логах

---

## Шаг 4 — Добавить фото товаров

В файле `handlers/catalog.py` в функции `show_product` вместо текстового сообщения
можно отправлять фото:

```python
# Загрузи фото один раз и получи file_id:
await message.answer_photo(
    photo=FSInputFile("путь/к/фото.jpg"),
    caption=text,
    parse_mode="HTML",
    reply_markup=product_keyboard(product_id, lang)
)
```

Или через file_id (быстрее, Telegram кэширует):
```python
PHOTO_IDS = {
    "him": "AgACAgIАА...",  # вставить после первой загрузки
    "her": "AgACAgIАА...",
}
```

---

## Управление заказами (Администратор)

При каждом новом заказе ты получишь сообщение с кнопками:
- ✅ Подтвердить
- 💰 Оплачен
- 🧶 В производстве
- 🚚 Отправлен
- 📦 Доставлен
- ❌ Отменить

Нажимая кнопку — покупатель **автоматически получает уведомление** о смене статуса.

### Команды администратора:
- `/admin` — панель управления
- `/stats` — статистика (пользователи, заказы, выручка)

---

## Способы оплаты

### СБП
Бот отправляет покупателю номер телефона и банк.
Покупатель переводит и нажимает «Я оплатил».
Тебе приходит уведомление — ты проверяешь и меняешь статус.

### Криптовалюта (USDT TRC-20)
Аналогично — бот отправляет адрес кошелька и сумму в USDT.

### ЮКасса
Требует подключения магазина на [yookassa.ru](https://yookassa.ru).
Вставь токен в `UKASSA_TOKEN` — бот автоматически создаст платёжную ссылку.

---

## База данных

SQLite файл `narben.db` создаётся автоматически.
На Railway данные сохраняются между перезапусками.

Таблицы:
- `users` — все пользователи, язык, контакты
- `cart` — корзины (очищаются после заказа)
- `orders` — все заказы с полной историей

---

## Добавление новых товаров

В файле `catalog.py` в словарь `PRODUCTS` добавь новый товар по образцу:

```python
"new_product_id": {
    "id": "new_product_id",
    "name_ru": "Название RU",
    "name_en": "Name EN",
    "desc_ru": "Описание...",
    "desc_en": "Description...",
    "price": 9900,
    "size": "One Size",
    "gender_ru": "Унисекс",
    "gender_en": "Unisex",
    "photo": "new",
},
```

Затем добавь кнопку в `keyboards.py` → `catalog_keyboard()`.
