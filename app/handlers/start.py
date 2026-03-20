from __future__ import annotations

from aiogram import Router
from aiogram.filters import CommandStart
from aiogram.types import Message
from sqlalchemy.ext.asyncio import AsyncSession

from app.db.repository import UserRepo
from app.keyboards.inline import main_menu_kb

router = Router(name="start")


@router.message(CommandStart())
async def cmd_start(message: Message, session: AsyncSession) -> None:
    repo = UserRepo(session)
    await repo.get_or_create(
        user_id=message.from_user.id,
        username=message.from_user.username,
        first_name=message.from_user.first_name,
    )
    await message.answer(
        f"Привет, <b>{message.from_user.first_name}</b>!\n\n"
        "Я помогу держать финансы под контролем. "
        "Записывай расходы и доходы, следи за бюджетом "
        "и получай наглядную аналитику.\n\n"
        "Выбери действие 👇",
        reply_markup=main_menu_kb(),
    )
