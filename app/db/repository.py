from __future__ import annotations

from datetime import datetime, timedelta
from decimal import Decimal

from sqlalchemy import delete, func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.db.models import Budget, Category, Transaction, TransactionType, User

DEFAULT_EXPENSE_CATEGORIES = [
    ("🍔 Еда", "🍔"),
    ("🚗 Транспорт", "🚗"),
    ("🏠 Жильё", "🏠"),
    ("🎮 Развлечения", "🎮"),
    ("🛒 Покупки", "🛒"),
    ("💊 Здоровье", "💊"),
    ("📚 Образование", "📚"),
    ("📦 Прочее", "📦"),
]

DEFAULT_INCOME_CATEGORIES = [
    ("💰 Зарплата", "💰"),
    ("💸 Фриланс", "💸"),
    ("🎁 Подарки", "🎁"),
    ("📈 Инвестиции", "📈"),
]


class UserRepo:
    def __init__(self, session: AsyncSession) -> None:
        self._s = session

    async def get_or_create(
        self,
        user_id: int,
        username: str | None,
        first_name: str,
    ) -> User:
        user = await self._s.get(User, user_id)
        if user:
            return user

        user = User(id=user_id, username=username, first_name=first_name)
        self._s.add(user)

        for name, emoji in DEFAULT_EXPENSE_CATEGORIES:
            self._s.add(
                Category(
                    user_id=user_id,
                    name=name,
                    emoji=emoji,
                    tx_type=TransactionType.EXPENSE,
                ),
            )
        for name, emoji in DEFAULT_INCOME_CATEGORIES:
            self._s.add(
                Category(
                    user_id=user_id,
                    name=name,
                    emoji=emoji,
                    tx_type=TransactionType.INCOME,
                ),
            )

        await self._s.commit()
        return user

    async def set_currency(self, user_id: int, currency: str) -> None:
        user = await self._s.get(User, user_id)
        if user:
            user.currency = currency
            await self._s.commit()


class CategoryRepo:
    def __init__(self, session: AsyncSession) -> None:
        self._s = session

    async def list_by_type(
        self, user_id: int, tx_type: TransactionType,
    ) -> list[Category]:
        result = await self._s.execute(
            select(Category)
            .where(Category.user_id == user_id, Category.tx_type == tx_type)
            .order_by(Category.id),
        )
        return list(result.scalars().all())

    async def create(
        self,
        user_id: int,
        name: str,
        emoji: str,
        tx_type: TransactionType,
    ) -> Category:
        cat = Category(user_id=user_id, name=name, emoji=emoji, tx_type=tx_type)
        self._s.add(cat)
        await self._s.commit()
        return cat

    async def delete(self, category_id: int) -> None:
        await self._s.execute(
            delete(Transaction).where(Transaction.category_id == category_id),
        )
        await self._s.execute(
            delete(Category).where(Category.id == category_id),
        )
        await self._s.commit()


class TransactionRepo:
    def __init__(self, session: AsyncSession) -> None:
        self._s = session

    async def add(
        self,
        user_id: int,
        category_id: int,
        amount: Decimal,
        tx_type: TransactionType,
        description: str | None = None,
    ) -> Transaction:
        tx = Transaction(
            user_id=user_id,
            category_id=category_id,
            amount=amount,
            tx_type=tx_type,
            description=description,
        )
        self._s.add(tx)
        await self._s.commit()
        return tx

    async def get_period_sum(
        self,
        user_id: int,
        tx_type: TransactionType,
        start: datetime,
        end: datetime,
    ) -> Decimal:
        result = await self._s.execute(
            select(func.coalesce(func.sum(Transaction.amount), 0)).where(
                Transaction.user_id == user_id,
                Transaction.tx_type == tx_type,
                Transaction.created_at >= start,
                Transaction.created_at < end,
            ),
        )
        return result.scalar_one()

    async def get_by_category(
        self,
        user_id: int,
        tx_type: TransactionType,
        start: datetime,
        end: datetime,
    ) -> list[tuple[str, Decimal]]:
        result = await self._s.execute(
            select(Category.name, func.sum(Transaction.amount))
            .join(Category, Transaction.category_id == Category.id)
            .where(
                Transaction.user_id == user_id,
                Transaction.tx_type == tx_type,
                Transaction.created_at >= start,
                Transaction.created_at < end,
            )
            .group_by(Category.name)
            .order_by(func.sum(Transaction.amount).desc()),
        )
        return list(result.all())

    async def recent(
        self, user_id: int, limit: int = 10,
    ) -> list[Transaction]:
        result = await self._s.execute(
            select(Transaction)
            .where(Transaction.user_id == user_id)
            .order_by(Transaction.created_at.desc())
            .limit(limit),
        )
        return list(result.scalars().all())

    async def delete_last(self, user_id: int) -> bool:
        result = await self._s.execute(
            select(Transaction)
            .where(Transaction.user_id == user_id)
            .order_by(Transaction.created_at.desc())
            .limit(1),
        )
        tx = result.scalar_one_or_none()
        if not tx:
            return False
        await self._s.delete(tx)
        await self._s.commit()
        return True


class BudgetRepo:
    def __init__(self, session: AsyncSession) -> None:
        self._s = session

    async def set_total(self, user_id: int, limit: Decimal) -> Budget:
        result = await self._s.execute(
            select(Budget).where(
                Budget.user_id == user_id,
                Budget.category_id.is_(None),
            ),
        )
        budget = result.scalar_one_or_none()
        if budget:
            budget.monthly_limit = limit
        else:
            budget = Budget(user_id=user_id, monthly_limit=limit)
            self._s.add(budget)
        await self._s.commit()
        return budget

    async def get_total(self, user_id: int) -> Budget | None:
        result = await self._s.execute(
            select(Budget).where(
                Budget.user_id == user_id,
                Budget.category_id.is_(None),
            ),
        )
        return result.scalar_one_or_none()

    async def check_alert(self, user_id: int) -> tuple[bool, Decimal, Decimal]:
        """Return (is_over, spent, limit)."""
        budget = await self.get_total(user_id)
        if not budget:
            return False, Decimal(0), Decimal(0)

        now = datetime.utcnow()
        start = now.replace(day=1, hour=0, minute=0, second=0, microsecond=0)
        if now.month == 12:
            end = start.replace(year=start.year + 1, month=1)
        else:
            end = start.replace(month=start.month + 1)

        tx_repo = TransactionRepo(self._s)
        spent = await tx_repo.get_period_sum(
            user_id, TransactionType.EXPENSE, start, end,
        )
        return spent >= budget.monthly_limit, spent, budget.monthly_limit
