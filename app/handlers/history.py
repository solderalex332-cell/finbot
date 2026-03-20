from __future__ import annotations

from aiogram import F, Router
from aiogram.types import CallbackQuery
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.db.models import TransactionType
from app.db.repository import TransactionRepo
from app.keyboards.inline import MenuCB, main_menu_kb

router = Router(name="history")


@router.callback_query(MenuCB.filter(F.action == "history"))
async def show_history(
    callback: CallbackQuery,
    session: AsyncSession,
) -> None:
    repo = TransactionRepo(session)
    txs = await repo.recent(callback.from_user.id, limit=15)

    if not txs:
        await callback.message.edit_text(
            "📋 Записей пока нет.",
            reply_markup=main_menu_kb(),
        )
        await callback.answer()
        return

    lines: list[str] = ["📋 <b>Последние операции:</b>\n"]
    for tx in txs:
        arrow = "🔴" if tx.tx_type == TransactionType.EXPENSE else "🟢"
        date_str = tx.created_at.strftime("%d.%m %H:%M")
        desc = f" — {tx.description}" if tx.description else ""
        lines.append(f"{arrow} {date_str}  <b>{tx.amount}</b>{desc}")

    await callback.message.edit_text(
        "\n".join(lines),
        reply_markup=main_menu_kb(),
    )
    await callback.answer()
