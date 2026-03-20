from __future__ import annotations

from decimal import Decimal, InvalidOperation

from aiogram import F, Router
from aiogram.fsm.context import FSMContext
from aiogram.types import CallbackQuery, Message
from sqlalchemy.ext.asyncio import AsyncSession

from app.db.models import TransactionType
from app.db.repository import BudgetRepo, CategoryRepo, TransactionRepo
from app.keyboards.inline import (
    CategoryCB,
    MenuCB,
    categories_kb,
    main_menu_kb,
)

from .states import AddTransaction

router = Router(name="transaction")


# ── choose tx type → show categories ───────────────────────────────────
@router.callback_query(MenuCB.filter(F.action.in_({"expense", "income"})))
async def choose_tx_type(
    callback: CallbackQuery,
    callback_data: MenuCB,
    state: FSMContext,
    session: AsyncSession,
) -> None:
    tx_type = (
        TransactionType.EXPENSE
        if callback_data.action == "expense"
        else TransactionType.INCOME
    )
    cats = await CategoryRepo(session).list_by_type(callback.from_user.id, tx_type)
    await state.set_state(AddTransaction.waiting_category)
    await state.update_data(tx_type=tx_type.value)

    label = "расхода" if tx_type == TransactionType.EXPENSE else "дохода"
    await callback.message.edit_text(
        f"Выберите категорию {label}:",
        reply_markup=categories_kb(cats),
    )
    await callback.answer()


# ── category selected → ask amount ─────────────────────────────────────
@router.callback_query(
    AddTransaction.waiting_category,
    CategoryCB.filter(F.action == "select"),
)
async def category_selected(
    callback: CallbackQuery,
    callback_data: CategoryCB,
    state: FSMContext,
) -> None:
    await state.update_data(category_id=callback_data.id)
    await state.set_state(AddTransaction.waiting_amount)
    await callback.message.edit_text(
        "Введите сумму (например, <code>1500</code> или <code>49.90</code>):",
    )
    await callback.answer()


# ── amount entered → ask description ───────────────────────────────────
@router.message(AddTransaction.waiting_amount)
async def amount_entered(
    message: Message,
    state: FSMContext,
) -> None:
    text = message.text.replace(",", ".").replace(" ", "")
    try:
        amount = Decimal(text)
        if amount <= 0:
            raise InvalidOperation
    except (InvalidOperation, ValueError):
        await message.answer("⚠️ Некорректная сумма. Попробуйте ещё раз:")
        return

    await state.update_data(amount=str(amount))
    await state.set_state(AddTransaction.waiting_description)
    await message.answer(
        "Добавьте комментарий или отправьте <b>—</b> чтобы пропустить:",
    )


# ── description entered → save ─────────────────────────────────────────
@router.message(AddTransaction.waiting_description)
async def description_entered(
    message: Message,
    state: FSMContext,
    session: AsyncSession,
) -> None:
    data = await state.get_data()
    description = None if message.text.strip() in ("—", "-") else message.text.strip()

    tx_type = TransactionType(data["tx_type"])
    amount = Decimal(data["amount"])

    tx_repo = TransactionRepo(session)
    await tx_repo.add(
        user_id=message.from_user.id,
        category_id=data["category_id"],
        amount=amount,
        tx_type=tx_type,
        description=description,
    )

    emoji = "📉" if tx_type == TransactionType.EXPENSE else "📈"
    await message.answer(
        f"{emoji} Записано: <b>{amount}</b>\n\n",
        reply_markup=main_menu_kb(),
    )

    if tx_type == TransactionType.EXPENSE:
        budget_repo = BudgetRepo(session)
        is_over, spent, limit = await budget_repo.check_alert(message.from_user.id)
        if is_over:
            await message.answer(
                f"🚨 <b>Бюджет превышен!</b>\n"
                f"Потрачено: {spent} / {limit}",
            )

    await state.clear()
