from collections.abc import Awaitable, Callable
from datetime import datetime
from typing import Any

from aiogram import BaseMiddleware
from aiogram.types import CallbackQuery, Message, TelegramObject
from sqlalchemy import select

from api.models.database import AsyncSessionLocal
from api.models.subscription import Subscription
from config import get_settings


class SubscriptionMiddleware(BaseMiddleware):
    """Restrict bot actions that require a paid subscription."""

    PUBLIC_COMMANDS = {"/start", "/subscribe", "/status", "/join", "/admin"}
    PUBLIC_CALLBACK_PREFIXES = ("sub:", "open_subscriptions", "request_join", "join:")

    async def __call__(
        self,
        handler: Callable[[TelegramObject, dict[str, Any]], Awaitable[Any]],
        event: TelegramObject,
        data: dict[str, Any],
    ) -> Any:
        settings = get_settings()

        if isinstance(event, Message):
            user_id = event.from_user.id if event.from_user else None
            if event.text and event.text.split()[0] in self.PUBLIC_COMMANDS:
                return await handler(event, data)
            if event.successful_payment:
                return await handler(event, data)
        elif isinstance(event, CallbackQuery):
            user_id = event.from_user.id if event.from_user else None
            if event.data and event.data.startswith(self.PUBLIC_CALLBACK_PREFIXES):
                return await handler(event, data)
        else:
            return await handler(event, data)

        if user_id is None or user_id == settings.admin_telegram_id:
            return await handler(event, data)

        async with AsyncSessionLocal() as db:
            subscription = await db.scalar(
                select(Subscription)
                .where(
                    Subscription.user_id == user_id,
                    Subscription.is_active.is_(True),
                    Subscription.expires_at > datetime.utcnow(),
                )
                .limit(1)
            )
        if subscription is not None:
            return await handler(event, data)

        if isinstance(event, Message):
            await event.answer("Для доступа к сигналам нужна активная подписка. Нажми /subscribe.")
        elif isinstance(event, CallbackQuery):
            await event.answer("Нужна активная подписка", show_alert=True)
        return None
