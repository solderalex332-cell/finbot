# FinBot — Telegram-бот для учёта личных финансов

Бот помогает отслеживать расходы и доходы, контролировать месячный бюджет и получать наглядную аналитику прямо в Telegram.

## Возможности

| Функция | Описание |
|---|---|
| **Запись расходов / доходов** | Быстрое добавление через inline-кнопки и FSM-диалог |
| **Категории** | Предустановленные + пользовательские, раздельно для доходов и расходов |
| **Бюджет** | Месячный лимит расходов с автоматическим уведомлением при превышении |
| **Статистика** | Текстовый отчёт + круговая диаграмма за день / неделю / месяц / год |
| **История** | Последние 15 операций с типом, суммой, датой и комментарием |
| **Уведомления** | Ежедневная сводка в 21:00 и предупреждение при 80% бюджета |
| **Настройки** | Выбор валюты, управление категориями, удаление последней записи |

## Стек

- **Python 3.12**, **aiogram 3** — асинхронный фреймворк для Telegram Bot API
- **SQLAlchemy 2** (async) + **asyncpg** — ORM с полной поддержкой async/await
- **Alembic** — управление миграциями БД
- **PostgreSQL 16** — основная база данных
- **Redis** — хранение FSM-состояний (при масштабировании)
- **APScheduler** — планировщик фоновых задач (сводки, алерты)
- **matplotlib** — генерация диаграмм
- **pydantic-settings** — валидация конфигурации через `.env`
- **Docker / Docker Compose** — контейнеризация и оркестрация

## Архитектура

```
finbot/
├── app/
│   ├── __main__.py            # Точка входа: инициализация бота, middleware, scheduler
│   ├── config.py              # Pydantic-settings, валидация переменных окружения
│   ├── db/
│   │   ├── models.py          # SQLAlchemy ORM-модели (User, Transaction, Category, Budget)
│   │   ├── repository.py      # Data Access Layer: репозитории с бизнес-запросами
│   │   └── session.py         # Фабрика асинхронных сессий
│   ├── handlers/
│   │   ├── start.py           # /start — регистрация + главное меню
│   │   ├── transaction.py     # FSM-диалог добавления расхода/дохода
│   │   ├── budget.py          # Установка месячного бюджета
│   │   ├── stats.py           # Статистика + диаграмма
│   │   ├── history.py         # История операций
│   │   ├── settings.py        # Валюта, категории, удаление записи
│   │   └── states.py          # FSM StatesGroup
│   ├── keyboards/
│   │   └── inline.py          # CallbackData-фабрики + билдеры клавиатур
│   ├── middlewares/
│   │   ├── db.py              # Инъекция DB-сессии в каждый хэндлер
│   │   ├── logging.py         # Логирование update'ов с замером времени
│   │   └── throttle.py        # Rate limiting (скользящее окно)
│   └── services/
│       ├── analytics.py       # Формирование отчётов + matplotlib-диаграммы
│       └── scheduler.py       # Cron-задачи: дневная сводка, проверка бюджета
├── alembic/                   # Конфигурация и версии миграций
├── docker-compose.yml
├── Dockerfile
├── requirements.txt
└── .env.example
```

## Используемые паттерны и техники

- **Repository Pattern** — абстракция доступа к данным через классы-репозитории
- **Dependency Injection через middleware** — сессия БД инъектируется в `data["session"]`, хэндлеры получают её через аргумент
- **FSM (Finite State Machine)** — пошаговый диалог: выбор категории → ввод суммы → комментарий
- **CallbackData Factory** — типизированная сериализация callback_data с автоматическим prefix-роутингом
- **Outer / Inner middleware** — throttling на уровне update (outer), DB-сессия на уровне хэндлера (inner)
- **Sliding window rate limiter** — защита от флуда без внешних зависимостей
- **Async all the way** — asyncpg, aiohttp, async SQLAlchemy — ни одного блокирующего вызова
- **Pydantic Settings** — валидация `.env` с type coercion, автоматическая документация полей
- **Scheduled tasks** — APScheduler cron-задачи, работающие в том же event loop

## Запуск

```bash
# 1. Клонируйте репозиторий
git clone https://github.com/username/finbot.git && cd finbot

# 2. Создайте .env на основе примера
cp .env.example .env
# Заполните BOT_TOKEN

# 3. Запустите через Docker Compose
docker compose up -d --build

# 4. (Опционально) Применение миграций
docker compose exec bot alembic upgrade head
```

## Создание миграции

```bash
docker compose exec bot alembic revision --autogenerate -m "description"
docker compose exec bot alembic upgrade head
```

## Переменные окружения

| Переменная | Описание | По умолчанию |
|---|---|---|
| `BOT_TOKEN` | Токен Telegram-бота от @BotFather | — |
| `DATABASE_URL` | Строка подключения PostgreSQL (asyncpg) | `postgresql+asyncpg://finbot:finbot@db:5432/finbot` |
| `REDIS_URL` | Строка подключения Redis | `redis://redis:6379/0` |
| `RATE_LIMIT` | Макс. запросов в секунду на пользователя | `3` |
| `LOG_LEVEL` | Уровень логирования | `INFO` |
