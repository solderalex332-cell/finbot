from __future__ import annotations

from decimal import Decimal, InvalidOperation

from aiogram import F, Router
from aiogram.fsm.context import FSMContext
from aiogram.types import CallbackQuery, Message
from sqlalchemy.ext.asyncio import AsyncSession

from app.db.repository import BudgetRepo
from app.keyboards.inline import MenuCB, main_menu_kb

from .states import SetBudget

router = Router(name="budget")


@router.callback_query(MenuCB.filter(F.action == "budget"))
async def budget_menu(
    callback: CallbackQuery,
    state: FSMContext,
    session: AsyncSession,
) -> None:
    repo = BudgetRepo(session)
    budget = await repo.get_total(callback.from_user.id)
    current = f"<b>{budget.monthly_limit}</b>" if budget else "не задан"

    await callback.message.edit_text(
        f"🎯 Текущий месячный бюджет: {current}\n\n"
        "Введите новый лимит расходов на месяц:",
    )
    await state.set_state(SetBudget.waiting_amount)
    await callback.answer()


@router.message(SetBudget.waiting_amount)
async def budget_amount(
    message: Message,
    state: FSMContext,
    session: AsyncSession,
) -> None:
    text = message.text.replace(",", ".").replace(" ", "")
    try:
        amount = Decimal(text)
        if amount <= 0:
            raise InvalidOperation
    except (InvalidOperation, ValueError):
        await message.answer("⚠️ Некорректная сумма. Попробуйте ещё раз:")
        return

    repo = BudgetRepo(session)
    await repo.set_total(message.from_user.id, amount)

    await message.answer(
        f"✅ Месячный бюджет установлен: <b>{amount}</b>\n\n"
        "Я предупрежу, когда расходы приблизятся к лимиту.",
        reply_markup=main_menu_kb(),
    )
    await state.clear()
