from __future__ import annotations

import logging
from datetime import datetime

from aiogram import Bot
from apscheduler.schedulers.asyncio import AsyncIOScheduler
from sqlalchemy import select
from sqlalchemy.ext.asyncio import async_sessionmaker

from app.db.models import Budget, TransactionType, User
from app.db.repository import TransactionRepo

logger = logging.getLogger(__name__)


def setup_scheduler(
    bot: Bot,
    session_factory: async_sessionmaker,
) -> AsyncIOScheduler:
    scheduler = AsyncIOScheduler(timezone="Europe/Moscow")

    scheduler.add_job(
        _daily_summary,
        "cron",
        hour=21,
        minute=0,
        kwargs={"bot": bot, "sf": session_factory},
        id="daily_summary",
        replace_existing=True,
    )

    scheduler.add_job(
        _budget_check,
        "cron",
        hour=12,
        minute=0,
        kwargs={"bot": bot, "sf": session_factory},
        id="budget_check",
        replace_existing=True,
    )

    return scheduler


async def _daily_summary(bot: Bot, sf: async_sessionmaker) -> None:
    async with sf() as session:
        users = (await session.execute(select(User))).scalars().all()
        repo = TransactionRepo(session)

        now = datetime.utcnow()
        start = now.replace(hour=0, minute=0, second=0, microsecond=0)

        for user in users:
            expense = await repo.get_period_sum(
                user.id, TransactionType.EXPENSE, start, now,
            )
            income = await repo.get_period_sum(
                user.id, TransactionType.INCOME, start, now,
            )
            if not expense and not income:
                continue

            text = (
                "📅 <b>Итоги дня</b>\n\n"
                f"📉 Расходы: <b>{expense}</b>\n"
                f"💰 Доходы: <b>{income}</b>"
            )
            try:
                await bot.send_message(user.id, text)
            except Exception:
                logger.warning("Cannot send daily summary to %s", user.id)


async def _budget_check(bot: Bot, sf: async_sessionmaker) -> None:
    async with sf() as session:
        result = await session.execute(
            select(Budget).where(Budget.category_id.is_(None)),
        )
        budgets = result.scalars().all()
        repo = TransactionRepo(session)

        now = datetime.utcnow()
        start = now.replace(day=1, hour=0, minute=0, second=0, microsecond=0)

        for budget in budgets:
            spent = await repo.get_period_sum(
                budget.user_id, TransactionType.EXPENSE, start, now,
            )
            ratio = spent / budget.monthly_limit if budget.monthly_limit else 0
            if ratio >= 0.8:
                pct = int(ratio * 100)
                text = (
                    f"⚠️ <b>Внимание:</b> израсходовано "
                    f"<b>{pct}%</b> месячного бюджета\n"
                    f"({spent} из {budget.monthly_limit})"
                )
                try:
                    await bot.send_message(budget.user_id, text)
                except Exception:
                    logger.warning(
                        "Cannot send budget alert to %s", budget.user_id,
                    )
