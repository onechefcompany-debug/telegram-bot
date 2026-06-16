"""News module - fetch news from RSS feeds"""
import logging
import feedparser
import httpx
from datetime import datetime

log = logging.getLogger(__name__)

NEWS_SOURCES = {
    "world": "https://feeds.bbci.co.uk/news/world/rss.xml",
    "tech": "https://feeds.bbci.co.uk/news/technology/rss.xml",
    "business": "https://feeds.bbci.co.uk/news/business/rss.xml",
    "science": "https://feeds.bbci.co.uk/news/science_and_environment/rss.xml",
    "health": "https://feeds.bbci.co.uk/news/health/rss.xml",
    "sport": "https://feeds.bbci.co.uk/sport/rss.xml",
}

async def fetch_news(category: str = "world", limit: int = 5) -> str:
    """Fetch latest news from RSS feeds"""
    feed_url = NEWS_SOURCES.get(category)
    if not feed_url:
        available = ", ".join(NEWS_SOURCES.keys())
        return f"❌ Категория '{category}' не найдена. Доступны: {available}"

    try:
        async with httpx.AsyncClient(timeout=15.0) as client:
            resp = await client.get(feed_url)
            resp.raise_for_status()
            feed = feedparser.parse(resp.text)
    except Exception as e:
        log.error(f"News fetch error: {e}")
        return f"❌ Ошибка при получении новостей: {e}"

    if not feed.entries:
        return f"😕 Новостей по категории '{category}' не найдено."

    lines = [f"📰 <b>Новости — {category.title()}</b>\n"]
    for i, entry in enumerate(feed.entries[:limit], 1):
        title = entry.get("title", "Без заголовка")
        link = entry.get("link", "")
        pub = entry.get("published", "")
        lines.append(f"{i}. <a href='{link}'>{title}</a>")
        if pub:
            lines.append(f"   🕐 {pub[:16]}")
        lines.append("")

    return "\n".join(lines)

async def search_news(query: str, limit: int = 5) -> str:
    """Search news across categories"""
    results = []
    async with httpx.AsyncClient(timeout=10.0) as client:
        for cat, url in NEWS_SOURCES.items():
            try:
                resp = await client.get(url)
                feed = feedparser.parse(resp.text)
                for entry in feed.entries:
                    if query.lower() in (entry.get("title", "") + entry.get("summary", "")).lower():
                        results.append((cat, entry))
            except Exception:
                continue

    results = results[:limit]
    if not results:
        return f"😕 Ничего не найдено по запросу '{query}'."

    lines = [f"🔎 <b>Новости по запросу: {query}</b>\n"]
    for cat, entry in results:
        title = entry.get("title", "Без заголовка")
        link = entry.get("link", "")
        lines.append(f"• [{cat}] <a href='{link}'>{title}</a>")

    return "\n".join(lines)
