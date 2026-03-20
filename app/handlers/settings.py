from __future__ import annotations

from aiogram import F, Router
from aiogram.fsm.context import FSMContext
from aiogram.types import CallbackQuery, Message
from sqlalchemy.ext.asyncio import AsyncSession

from app.db.models import TransactionType
from app.db.repository import CategoryRepo, TransactionRepo, UserRepo
from app.keyboards.inline import (
    MenuCB,
    categories_kb,
    currency_kb,
    main_menu_kb,
    settings_kb,
)

from .states import AddCategory

router = Router(name="settings")


@router.callback_query(MenuCB.filter(F.action == "settings"))
async def settings_menu(callback: CallbackQuery) -> None:
    await callback.message.edit_text(
        "⚙️ <b>Настройки</b>",
        reply_markup=settings_kb(),
    )
    await callback.answer()


# ── currency ───────────────────────────────────────────────────────────
@router.callback_query(MenuCB.filter(F.action == "currency"))
async def currency_menu(callback: CallbackQuery) -> None:
    await callback.message.edit_text(
        "Выберите валюту:",
        reply_markup=currency_kb(),
    )
    await callback.answer()


@router.callback_query(F.data.startswith("cur:"))
async def set_currency(
    callback: CallbackQuery,
    session: AsyncSession,
) -> None:
    code = callback.data.split(":")[1]
    await UserRepo(session).set_currency(callback.from_user.id, code)
    await callback.message.edit_text(
        f"✅ Валюта изменена на <b>{code}</b>",
        reply_markup=main_menu_kb(),
    )
    await callback.answer()


# ── manage categories ──────────────────────────────────────────────────
@router.callback_query(MenuCB.filter(F.action == "manage_cats"))
async def manage_categories(
    callback: CallbackQuery,
    session: AsyncSession,
) -> None:
    cats = await CategoryRepo(session).list_by_type(
        callback.from_user.id, TransactionType.EXPENSE,
    )
    await callback.message.edit_text(
        "📁 Ваши категории расходов.\n"
        "Нажмите на категорию, чтобы удалить, "
        "или отправьте название новой (например: <code>☕ Кофе</code>):",
        reply_markup=categories_kb(cats, action="delete"),
    )
    await callback.answer()


@router.callback_query(F.data.startswith("cat:"))
async def delete_category_cb(
    callback: CallbackQuery,
    session: AsyncSession,
) -> None:
    parts = callback.data.split(":")
    if len(parts) >= 3 and parts[2] == "delete":
        cat_id = int(parts[1])
        await CategoryRepo(session).delete(cat_id)
        await callback.answer("Категория удалена")

        cats = await CategoryRepo(session).list_by_type(
            callback.from_user.id, TransactionType.EXPENSE,
        )
        await callback.message.edit_text(
            "📁 Ваши категории расходов:",
            reply_markup=categories_kb(cats, action="delete"),
        )
    else:
        await callback.answer()


# ── delete last tx ─────────────────────────────────────────────────────
@router.callback_query(MenuCB.filter(F.action == "delete_last"))
async def delete_last(
    callback: CallbackQuery,
    session: AsyncSession,
) -> None:
    deleted = await TransactionRepo(session).delete_last(callback.from_user.id)
    text = "🗑 Последняя запись удалена." if deleted else "Записей нет."
    await callback.message.edit_text(text, reply_markup=main_menu_kb())
    await callback.answer()


# ── back to main ───────────────────────────────────────────────────────
@router.callback_query(MenuCB.filter(F.action == "back"))
async def back_to_main(
    callback: CallbackQuery,
    state: FSMContext,
) -> None:
    await state.clear()
    await callback.message.edit_text(
        "Выберите действие 👇",
        reply_markup=main_menu_kb(),
    )
    await callback.answer()
