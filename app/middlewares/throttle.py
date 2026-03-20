from __future__ import annotations

import time
from collections import defaultdict
from typing import Any, Awaitable, Callable

from aiogram import BaseMiddleware
from aiogram.types import TelegramObject, Update


class ThrottleMiddleware(BaseMiddleware):
    """Per-user rate limiting based on a sliding window."""

    def __init__(self, rate_limit: int = 3, window: float = 1.0) -> None:
        self._rate_limit = rate_limit
        self._window = window
        self._timestamps: dict[int, list[float]] = defaultdict(list)

    async def __call__(
        self,
        handler: Callable[[TelegramObject, dict[str, Any]], Awaitable[Any]],
        event: TelegramObject,
        data: dict[str, Any],
    ) -> Any:
        if not isinstance(event, Update):
            return await handler(event, data)

        user = data.get("event_from_user")
        if not user:
            return await handler(event, data)

        now = time.monotonic()
        uid = user.id
        self._timestamps[uid] = [
            ts for ts in self._timestamps[uid] if now - ts < self._window
        ]

        if len(self._timestamps[uid]) >= self._rate_limit:
            return None

        self._timestamps[uid].append(now)
        return await handler(event, data)
