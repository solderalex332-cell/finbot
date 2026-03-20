from __future__ import annotations

import logging
import time
from typing import Any, Awaitable, Callable

from aiogram import BaseMiddleware
from aiogram.types import TelegramObject, Update

logger = logging.getLogger(__name__)


class RequestLoggingMiddleware(BaseMiddleware):
    """Logs every incoming update with processing time."""

    async def __call__(
        self,
        handler: Callable[[TelegramObject, dict[str, Any]], Awaitable[Any]],
        event: TelegramObject,
        data: dict[str, Any],
    ) -> Any:
        start = time.perf_counter()
        user = data.get("event_from_user")
        uid = user.id if user else "?"

        if isinstance(event, Update):
            update_type = event.event_type
        else:
            update_type = type(event).__name__

        logger.info("⤵  [%s] user=%s", update_type, uid)

        try:
            result = await handler(event, data)
        except Exception:
            elapsed = (time.perf_counter() - start) * 1000
            logger.exception("✗  [%s] user=%s  %.1fms", update_type, uid, elapsed)
            raise

        elapsed = (time.perf_counter() - start) * 1000
        logger.info("✓  [%s] user=%s  %.1fms", update_type, uid, elapsed)
        return result
