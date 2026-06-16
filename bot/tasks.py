"""Cron tasks and scheduler module"""
import asyncio
import logging
from datetime import datetime, timedelta
from typing import Optional

from apscheduler.schedulers.asyncio import AsyncIOScheduler
from apscheduler.triggers.interval import IntervalTrigger
from apscheduler.triggers.cron import CronTrigger
from apscheduler.jobstores.memory import MemoryJobStore

log = logging.getLogger(__name__)

scheduler = AsyncIOScheduler(jobstores={"default": MemoryJobStore()})

# Store task history
task_history = []

async def init_scheduler(bot):
    """Initialize the scheduler"""
    if not scheduler.running:
        scheduler.start()
        log.info("Scheduler started")

async def stop_scheduler():
    if scheduler.running:
        scheduler.shutdown(wait=False)

def add_cron_task(job_id: str, func, cron_expr: str, args: list = None, kwargs: dict = None):
    """Add a cron task"""
    parts = cron_expr.split()
    if len(parts) != 5:
        raise ValueError("Cron expression must have 5 fields (min hour day mon week)")

    minute, hour, day, month, day_of_week = parts
    trigger = CronTrigger(
        minute=minute, hour=hour, day=day, month=month, day_of_week=day_of_week
    )
    scheduler.add_job(
        func, trigger, id=job_id, replace_existing=True,
        args=args or [], kwargs=kwargs or {}
    )
    return job_id

def add_interval_task(job_id: str, func, interval_minutes: int, args: list = None):
    """Add an interval task"""
    trigger = IntervalTrigger(minutes=interval_minutes)
    scheduler.add_job(
        func, trigger, id=job_id, replace_existing=True,
        args=args or []
    )
    return job_id

def remove_task(job_id: str) -> bool:
    """Remove a scheduled task"""
    try:
        scheduler.remove_job(job_id)
        return True
    except Exception:
        return False

def get_tasks_info() -> str:
    """Get info about all scheduled tasks"""
    jobs = scheduler.get_jobs()
    if not jobs:
        return "📋 Нет запланированных задач."

    lines = ["📋 <b>Запланированные задачи:</b>\n"]
    for job in jobs:
        next_run = job.next_run_time.strftime("%Y-%m-%d %H:%M") if job.next_run_time else "—"
        lines.append(f"• <code>{job.id}</code> → {next_run}")

    return "\n".join(lines)

def add_history(name: str, status: str, details: str = ""):
    """Add entry to task history"""
    task_history.append({
        "name": name,
        "status": status,
        "details": details,
        "time": datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    })
    if len(task_history) > 100:
        task_history.pop(0)

def get_history(limit: int = 10) -> str:
    """Get task history"""
    if not task_history:
        return "📋 История выполнения пуста."

    lines = ["📋 <b>История выполнения:</b>\n"]
    for entry in task_history[-limit:]:
        icon = "✅" if entry["status"] == "ok" else "❌" if entry["status"] == "error" else "⏳"
        lines.append(f"{icon} <b>{entry['name']}</b>")
        lines.append(f"   {entry['time']}")
        if entry["details"]:
            lines.append(f"   {entry['details'][:100]}")
        lines.append("")

    return "\n".join(lines)
