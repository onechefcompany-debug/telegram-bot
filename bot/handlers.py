"""Main handlers for Telegram bot"""
import asyncio
import logging
import os
import random
from datetime import datetime, timedelta
from io import BytesIO

from aiogram import Router, F
from aiogram.filters import Command, CommandObject
from aiogram.types import Message, FSInputFile, CallbackQuery
from aiogram.utils.formatting import Text, Bold, Code
from aiogram.types.input_file import BufferedInputFile

from bot.news import fetch_news, search_news
from bot.search import web_search
from bot.tasks import (
    scheduler, add_cron_task, add_interval_task,
    remove_task, get_tasks_info, add_history, get_history
)
from bot.excel import create_report_excel
from bot.monitor import BotMonitor

log = logging.getLogger(__name__)

router = Router()
monitor = None

def set_monitor(m):
    global monitor
    monitor = m


@router.message(Command("start"))
async def cmd_start(message: Message):
    await message.answer(
        "🚀 <b>Tony Stark Bot</b> — ваш умный помощник\n\n"
        "<b>📰 Новости</b>\n"
        "/news — последние новости\n"
        "/news_tech — технологии\n"
        "/news_business — бизнес\n"
        "/news_search <текст> — поиск в новостях\n\n"
        "<b>🔍 Поиск</b>\n"
        "/search <запрос> — поиск в интернете\n\n"
        "<b>📋 Задачи</b>\n"
        "/schedule <интервал_мин> <напоминание> — создать задачу\n"
        "/cron <выражение> <задача> — создать cron задачу\n"
        "/tasks — список задач\n"
        "/task_del <id> — удалить задачу\n"
        "/history — история выполнения\n\n"
        "<b>📊 Отчёты</b>\n"
        "/report — отчёт о системе\n"
        "/export — выгрузить историю в Excel\n\n"
        "<b>🤖 Мониторинг</b>\n"
        "/status — состояние бота\n"
        "/ping — проверка связи\n"
        "/health — проверка здоровья\n\n"
        "<b>🔧 Утилиты</b>\n"
        "/echo <текст> — повторить\n"
        "/time — текущее время\n"
        "/random <N> — случайное число"
    )


@router.message(Command("ping"))
async def cmd_ping(message: Message):
    await message.answer("🏓 <b>Понг!</b> Я жив и работаю.")


@router.message(Command("time"))
async def cmd_time(message: Message):
    now = datetime.now()
    await message.answer(f"🕐 <b>Текущее время:</b>\n<code>{now.strftime('%Y-%m-%d %H:%M:%S')}</code>")


@router.message(Command("random"))
async def cmd_random(message: Message, command: CommandObject):
    try:
        n = int(command.args) if command.args else 100
        n = max(1, min(n, 1000000))
        num = random.randint(1, n)
        await message.answer(f"🎲 Случайное число от 1 до {n}: <b>{num}</b>")
    except ValueError:
        await message.answer("❌ Использование: /random <число>")


@router.message(Command("echo"))
async def cmd_echo(message: Message, command: CommandObject):
    if command.args:
        await message.answer(f"🔊 <b>Эхо:</b>\n{command.args}")
    else:
        await message.answer("❌ Напиши текст после /echo")


# === NEWS ===

@router.message(Command("news"))
async def cmd_news(message: Message):
    await message.answer("📰 Загружаю новости...")
    text = await fetch_news("world")
    if len(text) > 4000:
        text = text[:4000] + "\n\n..."
    await message.answer(text)


@router.message(Command("news_tech"))
async def cmd_news_tech(message: Message):
    await message.answer("📰 Загружаю новости технологий...")
    text = await fetch_news("tech")
    if len(text) > 4000:
        text = text[:4000] + "\n\n..."
    await message.answer(text)


@router.message(Command("news_business"))
async def cmd_news_business(message: Message):
    await message.answer("📰 Загружаю новости бизнеса...")
    text = await fetch_news("business")
    if len(text) > 4000:
        text = text[:4000] + "\n\n..."
    await message.answer(text)


@router.message(Command("news_search"))
async def cmd_news_search(message: Message, command: CommandObject):
    if not command.args:
        await message.answer("❌ Использование: /news_search <запрос>")
        return
    await message.answer(f"🔎 Ищу новости по запросу '{command.args}'...")
    text = await search_news(command.args)
    if len(text) > 4000:
        text = text[:4000] + "\n\n..."
    await message.answer(text)


# === WEB SEARCH ===

@router.message(Command("search"))
async def cmd_search(message: Message, command: CommandObject):
    if not command.args:
        await message.answer("❌ Использование: /search <запрос>\nНапример: /search погода в Москве")
        return
    await message.answer(f"🔍 Ищу: <b>{command.args}</b>...")
    text = await web_search(command.args)
    if len(text) > 4000:
        text = text[:4000] + "\n\n..."
    await message.answer(text)


# === SCHEDULER / TASKS ===

@router.message(Command("schedule"))
async def cmd_schedule(message: Message, command: CommandObject):
    """Create a simple interval task: /schedule 60 Проверить сервер"""
    if not command.args:
        await message.answer("❌ Использование: /schedule <минуты> <напоминание>\nПример: /schedule 60 Проверить сервер")
        return

    parts = command.args.split(" ", 1)
    if len(parts) < 2:
        await message.answer("❌ Укажи интервал и текст напоминания")
        return

    try:
        minutes = int(parts[0])
        text = parts[1]
        job_id = f"task_{message.from_user.id}_{int(datetime.now().timestamp())}"

        async def task_func():
            try:
                await message.answer(f"⏰ <b>Напоминание:</b>\n{text}")
                add_history(job_id, "ok", text[:50])
            except Exception as e:
                add_history(job_id, "error", str(e))

        add_interval_task(job_id, task_func, minutes)
        add_history(job_id, "created", f"Каждые {minutes} мин: {text[:50]}")
        await message.answer(f"✅ Задача создана! Буду напоминать каждые {minutes} мин.\nID: <code>{job_id}</code>")
    except ValueError:
        await message.answer("❌ Интервал должен быть числом (в минутах)")


@router.message(Command("cron"))
async def cmd_cron(message: Message, command: CommandObject):
    """Create a cron task: /cron "*/5 * * * *" Проверить логи"""
    if not command.args:
        await message.answer(
            "❌ Использование: /cron <выражение> <задача>\n"
            "Формат: минута час день месяц день_недели\n"
            "Пример: /cron \"0 9 * * 1-5\" Утренняя сводка\n"
            "Пример: /cron \"*/30 * * * *\" Проверка каждые 30 мин"
        )
        return

    # First part is cron expression in quotes
    text = command.args
    if text.startswith('"'):
        end_quote = text.find('"', 1)
        if end_quote == -1:
            await message.answer("❌ Закрой кавычки")
            return
        cron_expr = text[1:end_quote]
        task_text = text[end_quote + 1:].strip()
    else:
        parts = text.split(" ", 5)
        if len(parts) < 6:
            await message.answer("❌ Укажи cron выражение (5 полей) и текст задачи")
            return
        cron_expr = " ".join(parts[:5])
        task_text = parts[5]

    job_id = f"cron_{message.from_user.id}_{int(datetime.now().timestamp())}"

    async def task_func():
        try:
            await message.answer(f"⏰ <b>Cron задача:</b>\n{task_text}")
            add_history(job_id, "ok", task_text[:50])
        except Exception as e:
            add_history(job_id, "error", str(e))

    try:
        add_cron_task(job_id, task_func, cron_expr)
        add_history(job_id, "created", f"Cron: {cron_expr} — {task_text[:50]}")
        await message.answer(f"✅ Cron задача создана!\nВыражение: <code>{cron_expr}</code>\nID: <code>{job_id}</code>")
    except Exception as e:
        await message.answer(f"❌ Ошибка: {e}")


@router.message(Command("tasks"))
async def cmd_tasks(message: Message):
    await message.answer(get_tasks_info(), disable_web_page_preview=True)


@router.message(Command("task_del"))
async def cmd_task_del(message: Message, command: CommandObject):
    if not command.args:
        await message.answer("❌ Использование: /task_del <id задачи>")
        return
    job_id = command.args.strip()
    if remove_task(job_id):
        await message.answer(f"✅ Задача <code>{job_id}</code> удалена.")
    else:
        await message.answer(f"❌ Задача <code>{job_id}</code> не найдена.")


@router.message(Command("history"))
async def cmd_history(message: Message):
    await message.answer(get_history(15), disable_web_page_preview=True)


# === REPORTS ===

@router.message(Command("report"))
async def cmd_report(message: Message):
    """Generate system report"""
    now = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    uptime = monitor.get_uptime() if monitor else "—"
    task_count = len(scheduler.get_jobs()) if scheduler else 0
    history_count = len(get_history(100))

    lines = [
        "📊 <b>Системный отчёт</b>\n",
        f"🕐 Сгенерирован: <code>{now}</code>",
        f"⏱ Аптайм: <code>{uptime}</code>",
        f"📋 Активных задач: <code>{task_count}</code>",
        f"📝 Записей в истории: <code>{len(end='')}</code>",
        "",
        "<b>Команды бота:</b>",
        "📰 /news — новости мира",
        "🔍 /search — поиск в интернете",
        "⏰ /schedule — создать напоминание",
        "📊 /export — Excel отчёт",
        "🤖 /status — состояние бота",
    ]
    await message.answer("\n".join(lines))


@router.message(Command("export"))
async def cmd_export(message: Message):
    """Export history to Excel"""
    await message.answer("📊 Генерирую Excel отчёт...")

    from bot.tasks import task_history

    data = []
    for entry in task_history[-50:]:
        data.append({
            "Task": entry["name"],
            "Status": entry["status"],
            "Details": entry["details"][:100] if entry["details"] else "",
            "Time": entry["time"]
        })

    if not data:
        data.append({"Task": "—", "Status": "—", "Details": "—", "Time": "Нет данных"})

    try:
        filepath = create_report_excel(data, "BotHistory")
        file = FSInputFile(filepath)
        await message.answer_document(file, caption="📊 Отчёт истории задач")
        os.remove(filepath)
    except Exception as e:
        log.error(f"Export error: {e}")
        await message.answer(f"❌ Ошибка создания Excel: {e}")


# === MONITORING ===

@router.message(Command("status"))
async def cmd_status(message: Message):
    if monitor:
        await message.answer(monitor.get_status())
    else:
        await message.answer("🤖 Мониторинг не активен.")


@router.message(Command("health"))
async def cmd_health(message: Message):
    """Detailed health check"""
    checks = []

    # Check scheduler
    try:
        jobs = scheduler.get_jobs()
        checks.append(("Scheduler", "✅", f"{len(jobs)} задач"))
    except Exception as e:
        checks.append(("Scheduler", "❌", str(e)))

    # Check bot connection
    try:
        me = await message.bot.get_me()
        checks.append(("Telegram API", "✅", f"@{me.username}"))
    except Exception as e:
        checks.append(("Telegram API", "❌", str(e)))

    # Check uptime
    if monitor:
        uptime = monitor.get_uptime()
        checks.append(("Uptime", "✅", uptime))

    # Check task history
    from bot.tasks import task_history
    checks.append(("History", "📝", f"{len(task_history)} записей"))

    lines = ["🏥 <b>Health Check</b>\n"]
    for name, icon, detail in checks:
        lines.append(f"{icon} <b>{name}</b>: {detail}")

    lines.append(f"\n🕐 <code>{datetime.now().strftime('%Y-%m-%d %H:%M:%S')}</code>")
    await message.answer("\n".join(lines))


# === FALLBACK ===

@router.message()
async def fallback(message: Message):
    text = message.text or message.caption or ""
    if text and not text.startswith("/"):
        await message.answer(
            f"❓ Я не знаю такой команды.\n"
            f"Напиши /start чтобы увидеть список доступных команд."
        )
