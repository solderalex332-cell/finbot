from __future__ import annotations

import io
from datetime import datetime, timedelta
from decimal import Decimal

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

from sqlalchemy.ext.asyncio import AsyncSession

from app.db.models import TransactionType
from app.db.repository import TransactionRepo


PERIOD_OFFSETS = {
    "day": lambda now: now.replace(hour=0, minute=0, second=0, microsecond=0),
    "week": lambda now: now - timedelta(days=now.weekday()),
    "month": lambda now: now.replace(day=1, hour=0, minute=0, second=0, microsecond=0),
    "year": lambda now: now.replace(
        month=1, day=1, hour=0, minute=0, second=0, microsecond=0,
    ),
}

PERIOD_LABELS = {
    "day": "Сегодня",
    "week": "Эта неделя",
    "month": "Этот месяц",
    "year": "Этот год",
}


async def build_report(
    session: AsyncSession,
    user_id: int,
    period: str,
) -> tuple[str, bytes | None]:
    """Return (text_report, png_chart_bytes | None)."""
    now = datetime.utcnow()
    start = PERIOD_OFFSETS.get(period, PERIOD_OFFSETS["month"])(now)
    end = now

    repo = TransactionRepo(session)
    expense_sum = await repo.get_period_sum(
        user_id, TransactionType.EXPENSE, start, end,
    )
    income_sum = await repo.get_period_sum(
        user_id, TransactionType.INCOME, start, end,
    )
    by_category = await repo.get_by_category(
        user_id, TransactionType.EXPENSE, start, end,
    )

    label = PERIOD_LABELS.get(period, period)
    balance = income_sum - expense_sum

    lines = [
        f"📊 <b>Отчёт — {label}</b>\n",
        f"💰 Доходы: <b>{income_sum}</b>",
        f"📉 Расходы: <b>{expense_sum}</b>",
        f"📎 Баланс: <b>{balance:+}</b>\n",
    ]

    if by_category:
        lines.append("<b>Расходы по категориям:</b>")
        for name, total in by_category:
            pct = (total / expense_sum * 100) if expense_sum else Decimal(0)
            bar = "█" * max(1, int(pct / 5))
            lines.append(f"  {name}: {total}  ({pct:.0f}%) {bar}")

    text = "\n".join(lines)
    chart = _build_pie(by_category) if by_category else None
    return text, chart


def _build_pie(data: list[tuple[str, Decimal]]) -> bytes:
    labels = [name for name, _ in data]
    values = [float(v) for _, v in data]

    palette = [
        "#4dc9f6", "#f67019", "#f53794", "#537bc4",
        "#acc236", "#166a8f", "#00a950", "#58595b",
    ]

    fig, ax = plt.subplots(figsize=(5, 5))
    wedges, texts, autotexts = ax.pie(
        values,
        labels=labels,
        autopct="%1.0f%%",
        startangle=140,
        colors=palette[: len(values)],
        textprops={"fontsize": 10},
    )
    for t in autotexts:
        t.set_fontsize(9)
        t.set_color("white")
    ax.set_title("Расходы по категориям", fontsize=13, pad=14)

    buf = io.BytesIO()
    fig.savefig(buf, format="png", bbox_inches="tight", dpi=120)
    plt.close(fig)
    buf.seek(0)
    return buf.read()
