"""Main entry point with monitoring and self-healing"""
import asyncio
import logging
import os
import signal

from aiogram import Bot, Dispatcher
from aiogram.client.default import DefaultBotProperties
from aiogram.enums import ParseMode

from bot.handlers import router, set_monitor
from bot.tasks import init_scheduler, scheduler
from bot.monitor import BotMonitor

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s | %(name)s | %(levelname)s | %(message)s",
)
log = logging.getLogger(__name__)

BOT_TOKEN = os.environ.get("BOT_TOKEN", "8962681573:AAG83MbmDCrkB2wQEjGtOu3yNXHKrHSBiac")


async def main():
    bot = Bot(
        token=BOT_TOKEN,
        default=DefaultBotProperties(parse_mode=ParseMode.HTML),
    )
    dp = Dispatcher()
    dp.include_router(router)

    # Init monitor
    monitor = BotMonitor(bot)
    set_monitor(monitor)
    await monitor.start()

    # Init scheduler
    await init_scheduler(bot)

    log.info("=" * 40)
    log.info("🚀 Bot starting with all systems online")
    log.info("=" * 40)

    webhook_url = os.environ.get("WEBHOOK_URL")
    if webhook_url:
        from aiogram.webhook.aiohttp_server import SimpleRequestHandler, setup_application
        from aiohttp import web

        app = web.Application()
        SimpleRequestHandler(dispatcher=dp, bot=bot).register(app, path="/webhook")
        setup_application(app, dp, bot=bot)

        runner = web.AppRunner(app)
        await runner.setup()
        site = web.TCPSite(runner, "0.0.0.0", int(os.environ.get("PORT", "8080")))
        await site.start()
        log.info(f"Webhook server started on port {os.environ.get('PORT', '8080')}")

        # Health check endpoint
        async def health_check(request):
            return web.Response(text='{"status":"ok"}', content_type="application/json")
        app.router.add_get("/health", health_check)

        await asyncio.Event().wait()
    else:
        log.info("Starting in polling mode")
        await dp.start_polling(bot, skip_updates=True)


if __name__ == "__main__":
    try:
        asyncio.run(main())
    except KeyboardInterrupt:
        log.info("Bot stopped by user")
    except Exception as e:
        log.error(f"Fatal error: {e}")
        raise
