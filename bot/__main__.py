import asyncio
import logging
import os

from aiogram import Bot, Dispatcher
from aiogram.client.default import DefaultBotProperties
from aiogram.enums import ParseMode

from bot.handlers import router

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s | %(name)s | %(levelname)s | %(message)s",
)
log = logging.getLogger(__name__)

BOT_TOKEN = os.environ["BOT_TOKEN"]


async def main():
    bot = Bot(
        token=BOT_TOKEN,
        default=DefaultBotProperties(parse_mode=ParseMode.HTML),
    )
    dp = Dispatcher()
    dp.include_router(router)

    # webhook mode: use WEBHOOK_URL env var
    webhook_url = os.environ.get("WEBHOOK_URL")
    if webhook_url:
        log.info("Starting in webhook mode on %s", webhook_url)
        from aiogram.webhook.aiohttp_server import SimpleRequestHandler, setup_application
        from aiohttp import web

        app = web.Application()
        SimpleRequestHandler(dispatcher=dp, bot=bot).register(app, path="/webhook")
        setup_application(app, dp, bot=bot)

        runner = web.AppRunner(app)
        await runner.setup()
        site = web.TCPSite(runner, "0.0.0.0", int(os.environ.get("PORT", "8080")))
        await site.start()
        log.info("Bot webhook server started on port %s", os.environ.get("PORT", "8080"))
        await asyncio.Event().wait()
    else:
        log.info("Starting in polling mode")
        await dp.start_polling(bot)


if __name__ == "__main__":
    asyncio.run(main())
