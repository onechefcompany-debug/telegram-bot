import logging

from aiogram import Router
from aiogram.filters import Command, CommandStart
from aiogram.types import Message

log = logging.getLogger(__name__)

router = Router()


@router.message(CommandStart())
async def cmd_start(message: Message) -> None:
    await message.answer(
        "👋 <b>Привет! Я всегда онлайн.</b>\n\n"
        "Я запущен на нескольких серверах одновременно, "
        "поэтому если один упадёт — другой подхватит.\n\n"
        "Доступные команды:\n"
        "/start — это сообщение\n"
        "/ping — проверить, что я жив\n"
        "/status — информация о сервере"
    )


@router.message(Command("ping"))
async def cmd_ping(message: Message) -> None:
    await message.answer("🏓 <b>Понг!</b> Я жив и работаю.")


@router.message(Command("status"))
async def cmd_status(message: Message) -> None:
    import os
    import platform
    import datetime

    host = platform.node()
    py_ver = platform.python_version()
    uptime_hours = "—"

    try:
        with open("/proc/uptime") as f:
            uptime_seconds = float(f.read().split()[0])
            uptime_hours = f"{uptime_seconds / 3600:.1f}"
    except Exception:
        pass

    text = (
        f"📊 <b>Статус бота</b>\n\n"
        f"🖥 Хост: <code>{host}</code>\n"
        f"🐍 Python: <code>{py_ver}</code>\n"
        f"⏱ Аптайм: <code>{uptime_hours} ч</code>\n"
        f"🕐 Время: <code>{datetime.datetime.utcnow().strftime('%Y-%m-%d %H:%M:%S')} UTC</code>\n"
    )
    await message.answer(text)


@router.message()
async def echo(message: Message) -> None:
    await message.answer(
        f"Я получил твоё сообщение, но у меня нет команд для него.\n"
        f"Используй /start чтобы увидеть доступные команды."
    )
