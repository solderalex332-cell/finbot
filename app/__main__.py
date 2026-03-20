import asyncio
import logging

from aiogram import Bot, Dispatcher
from aiogram.client.default import DefaultBotProperties
from aiogram.enums import ParseMode
from aiogram.fsm.storage.memory import MemoryStorage

from app.config import get_settings
from app.db.session import async_session, engine
from app.db.models import Base
from app.handlers import budget, history, settings, start, stats, transaction
from app.middlewares.db import DbSessionMiddleware
from app.middlewares.logging import RequestLoggingMiddleware
from app.middlewares.throttle import ThrottleMiddleware
from app.services.scheduler import setup_scheduler


async def on_startup(bot: Bot) -> None:
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)


async def main() -> None:
    cfg = get_settings()

    logging.basicConfig(
        level=cfg.log_level,
        format="%(asctime)s | %(levelname)-7s | %(name)s | %(message)s",
        datefmt="%Y-%m-%d %H:%M:%S",
    )

    bot = Bot(
        token=cfg.bot_token,
        default=DefaultBotProperties(parse_mode=ParseMode.HTML),
    )

    dp = Dispatcher(storage=MemoryStorage())

    dp.update.outer_middleware(RequestLoggingMiddleware())
    dp.update.outer_middleware(ThrottleMiddleware(rate_limit=cfg.rate_limit))
    dp.update.middleware(DbSessionMiddleware(async_session))

    dp.include_routers(
        start.router,
        transaction.router,
        budget.router,
        stats.router,
        history.router,
        settings.router,
    )

    dp.startup.register(on_startup)

    scheduler = setup_scheduler(bot, async_session)
    scheduler.start()

    try:
        await dp.start_polling(bot, allowed_updates=dp.resolve_used_update_types())
    finally:
        scheduler.shutdown()
        await bot.session.close()


if __name__ == "__main__":
    asyncio.run(main())
