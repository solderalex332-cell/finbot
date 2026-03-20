from __future__ import annotations

from aiogram.filters.callback_data import CallbackData
from aiogram.types import InlineKeyboardButton, InlineKeyboardMarkup
from aiogram.utils.keyboard import InlineKeyboardBuilder

from app.db.models import Category, TransactionType


# ── callback data schemas ──────────────────────────────────────────────
class CategoryCB(CallbackData, prefix="cat"):
    id: int
    action: str  # "select" | "delete"


class TxTypeCB(CallbackData, prefix="txtype"):
    value: str


class PeriodCB(CallbackData, prefix="period"):
    value: str  # "day" | "week" | "month" | "year"


class ConfirmCB(CallbackData, prefix="confirm"):
    value: str  # "yes" | "no"


class PageCB(CallbackData, prefix="page"):
    value: int


class MenuCB(CallbackData, prefix="menu"):
    action: str


# ── keyboard builders ──────────────────────────────────────────────────
def main_menu_kb() -> InlineKeyboardMarkup:
    builder = InlineKeyboardBuilder()
    builder.row(
        InlineKeyboardButton(
            text="➕ Расход", callback_data=MenuCB(action="expense").pack(),
        ),
        InlineKeyboardButton(
            text="💰 Доход", callback_data=MenuCB(action="income").pack(),
        ),
    )
    builder.row(
        InlineKeyboardButton(
            text="📊 Статистика", callback_data=MenuCB(action="stats").pack(),
        ),
        InlineKeyboardButton(
            text="📋 История", callback_data=MenuCB(action="history").pack(),
        ),
    )
    builder.row(
        InlineKeyboardButton(
            text="🎯 Бюджет", callback_data=MenuCB(action="budget").pack(),
        ),
        InlineKeyboardButton(
            text="⚙️ Настройки", callback_data=MenuCB(action="settings").pack(),
        ),
    )
    return builder.as_markup()


def categories_kb(
    categories: list[Category],
    action: str = "select",
) -> InlineKeyboardMarkup:
    builder = InlineKeyboardBuilder()
    for cat in categories:
        builder.button(
            text=cat.name,
            callback_data=CategoryCB(id=cat.id, action=action),
        )
    builder.adjust(2)
    builder.row(
        InlineKeyboardButton(
            text="◀️ Назад", callback_data=MenuCB(action="back").pack(),
        ),
    )
    return builder.as_markup()


def period_kb() -> InlineKeyboardMarkup:
    builder = InlineKeyboardBuilder()
    periods = [
        ("Сегодня", "day"),
        ("Неделя", "week"),
        ("Месяц", "month"),
        ("Год", "year"),
    ]
    for label, val in periods:
        builder.button(text=label, callback_data=PeriodCB(value=val))
    builder.adjust(2)
    builder.row(
        InlineKeyboardButton(
            text="◀️ Назад", callback_data=MenuCB(action="back").pack(),
        ),
    )
    return builder.as_markup()


def confirm_kb() -> InlineKeyboardMarkup:
    builder = InlineKeyboardBuilder()
    builder.button(text="✅ Да", callback_data=ConfirmCB(value="yes"))
    builder.button(text="❌ Нет", callback_data=ConfirmCB(value="no"))
    return builder.as_markup()


def settings_kb() -> InlineKeyboardMarkup:
    builder = InlineKeyboardBuilder()
    builder.row(
        InlineKeyboardButton(
            text="💱 Валюта", callback_data=MenuCB(action="currency").pack(),
        ),
    )
    builder.row(
        InlineKeyboardButton(
            text="📁 Категории", callback_data=MenuCB(action="manage_cats").pack(),
        ),
    )
    builder.row(
        InlineKeyboardButton(
            text="🗑 Удалить последнюю запись",
            callback_data=MenuCB(action="delete_last").pack(),
        ),
    )
    builder.row(
        InlineKeyboardButton(
            text="◀️ Назад", callback_data=MenuCB(action="back").pack(),
        ),
    )
    return builder.as_markup()


def currency_kb() -> InlineKeyboardMarkup:
    builder = InlineKeyboardBuilder()
    for code in ("RUB", "USD", "EUR", "KZT", "BYN", "UAH", "GEL", "TRY"):
        builder.button(text=code, callback_data=f"cur:{code}")
    builder.adjust(4)
    return builder.as_markup()
