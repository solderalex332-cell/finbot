from __future__ import annotations

from aiogram import F, Router
from aiogram.types import BufferedInputFile, CallbackQuery
from sqlalchemy.ext.asyncio import AsyncSession

from app.keyboards.inline import MenuCB, PeriodCB, main_menu_kb, period_kb
from app.services.analytics import build_report

router = Router(name="stats")


@router.callback_query(MenuCB.filter(F.action == "stats"))
async def stats_menu(callback: CallbackQuery) -> None:
    await callback.message.edit_text(
        "📊 Выберите период отчёта:",
        reply_markup=period_kb(),
    )
    await callback.answer()


@router.callback_query(PeriodCB.filter())
async def stats_period(
    callback: CallbackQuery,
    callback_data: PeriodCB,
    session: AsyncSession,
) -> None:
    text, chart_bytes = await build_report(
        session, callback.from_user.id, callback_data.value,
    )

    if chart_bytes:
        photo = BufferedInputFile(chart_bytes, filename="chart.png")
        await callback.message.answer_photo(
            photo=photo,
            caption=text,
            reply_markup=main_menu_kb(),
        )
    else:
        await callback.message.edit_text(text, reply_markup=main_menu_kb())

    await callback.answer()
