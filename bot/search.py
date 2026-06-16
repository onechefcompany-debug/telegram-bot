"""Web search module - search the internet"""
import logging
import httpx
from bs4 import BeautifulSoup

log = logging.getLogger(__name__)

async def web_search(query: str, limit: int = 5) -> str:
    """Search the web using DuckDuckGo HTML search"""
    url = "https://html.duckduckgo.com/html/"
    params = {"q": query}

    try:
        async with httpx.AsyncClient(timeout=15.0, follow_redirects=True) as client:
            resp = await client.post(url, data=params, headers={
                "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36"
            })
            soup = BeautifulSoup(resp.text, "lxml")
            results = []
            for result in soup.select(".result")[:limit]:
                title_el = result.select_one(".result__title a")
                snippet_el = result.select_one(".result__snippet")
                if title_el:
                    title = title_el.get_text(strip=True)
                    link = title_el.get("href", "")
                    # Extract real URL from DuckDuckGo redirect
                    if "uddg=" in str(link):
                        from urllib.parse import parse_qs, urlparse
                        try:
                            parsed = urlparse(str(link))
                            qs = parse_qs(parsed.query)
                            link = qs.get("uddg", [str(link)])[0]
                        except Exception:
                            pass
                    snippet = snippet_el.get_text(strip=True) if snippet_el else ""
                    results.append((title, link, snippet))
    except Exception as e:
        log.error(f"Search error: {e}")
        # Fallback to a simple alternative
        try:
            async with httpx.AsyncClient(timeout=10.0) as client:
                resp = await client.get(
                    f"https://lite.duckduckgo.com/lite/?q={query}",
                    headers={"User-Agent": "Mozilla/5.0"}
                )
                soup = BeautifulSoup(resp.text, "lxml")
                results = []
                for link in soup.select("a")[:limit]:
                    text = link.get_text(strip=True)
                    href = link.get("href", "")
                    if text and href and "http" in href:
                        results.append((text, href, ""))
        except Exception as e2:
            return f"❌ Ошибка поиска: {e}"

    if not results:
        return f"😕 Ничего не найдено по запросу '{query}'."

    lines = [f"🔍 <b>Результаты поиска:</b> {query}\n"]
    for i, (title, link, snippet) in enumerate(results, 1):
        title_clean = title[:80] if title else "Результат"
        lines.append(f"{i}. <a href='{link}'>{title_clean}</a>")
        if snippet:
            lines.append(f"   {snippet[:150]}")

    return "\n".join(lines)
