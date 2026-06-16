"""Monitoring and self-healing module"""
import asyncio
import logging
import os
import subprocess
import time
from datetime import datetime
from typing import Optional

log = logging.getLogger(__name__)

class BotMonitor:
    """Self-monitoring and healing system"""

    def __init__(self, bot):
        self.bot = bot
        self.start_time = time.time()
        self.health_checks = 0
        self.consecutive_failures = 0
        self.max_failures = 3
        self.last_restart = None
        self._running = False

    async def start(self):
        """Start monitoring loop"""
        self._running = True
        asyncio.create_task(self._monitor_loop())
        log.info("Bot monitor started")

    async def stop(self):
        self._running = False

    async def _monitor_loop(self):
        """Periodic health check loop"""
        while self._running:
            await asyncio.sleep(60)  # Check every minute
            await self._health_check()

    async def _health_check(self):
        """Perform health check"""
        self.health_checks += 1
        try:
            me = await self.bot.get_me()
            self.consecutive_failures = 0
        except Exception as e:
            self.consecutive_failures += 1
            log.warning(f"Health check failed ({self.consecutive_failures}/{self.max_failures}): {e}")

            if self.consecutive_failures >= self.max_failures:
                log.error("Max failures reached, attempting self-healing...")
                await self._self_heal()

    async def _self_heal(self):
        """Attempt to self-heal"""
        self.last_restart = datetime.now()
        log.info("Self-healing: recreating bot session...")

        try:
            await self.bot.session.close()
            from aiogram.client.default import DefaultBotProperties
            from aiogram.enums import ParseMode
            from aiogram import Bot
            # Create new session
            self.bot.session = None
            self.bot._session = None
            self.bot.session = self.bot._make_session()
            log.info("Self-healing: bot session recreated successfully")
            self.consecutive_failures = 0
        except Exception as e:
            log.error(f"Self-healing failed: {e}")

    def get_uptime(self) -> str:
        uptime_seconds = time.time() - self.start_time
        hours = int(uptime_seconds // 3600)
        minutes = int((uptime_seconds % 3600) // 60)
        return f"{hours}ч {minutes}м"

    def get_status(self) -> str:
        now = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        uptime = self.get_uptime()

        try:
            import psutil
            cpu = f"{psutil.cpu_percent()}%"
            mem = f"{psutil.virtual_memory().percent}%"
        except ImportError:
            cpu = "—"
            mem = "—"

        last_restart = self.last_restart.strftime("%Y-%m-%d %H:%M:%S") if self.last_restart else "—"

        lines = [
            "🤖 <b>Мониторинг бота</b>\n",
            f"🕐 Время: <code>{now}</code>",
            f"⏱ Аптайм: <code>{uptime}</code>",
            f"🏥 Проверок: <code>{self.health_checks}</code>",
            f"🔄 Последний перезапуск: <code>{last_restart}</code>",
            f"💾 CPU: <code>{cpu}</code>  |  RAM: <code>{mem}</code>",
        ]
        return "\n".join(lines)
