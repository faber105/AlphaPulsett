import asyncio
import logging

from aiogram import Bot, Dispatcher
from aiogram.client.default import DefaultBotProperties
from aiogram.enums import ParseMode

from api.models.database import init_db
from bot.handlers import admin, start, subscription
from bot.middlewares.auth import SubscriptionMiddleware
from config import get_settings

logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(name)s: %(message)s")
logger = logging.getLogger(__name__)


async def main() -> None:
    settings = get_settings()
    bot = Bot(
        token=settings.bot_token,
        default=DefaultBotProperties(parse_mode=ParseMode.HTML),
    )
    dispatcher = Dispatcher()
    dispatcher.message.middleware(SubscriptionMiddleware())
    dispatcher.callback_query.middleware(SubscriptionMiddleware())
    dispatcher.include_router(admin.router)
    dispatcher.include_router(subscription.router)
    dispatcher.include_router(start.router)

    await init_db()
    await bot.delete_webhook(drop_pending_updates=True)
    logger.info("Starting %s bot polling", settings.project_name)
    await dispatcher.start_polling(bot)


if __name__ == "__main__":
    asyncio.run(main())
