"""
Newslytic – news aggregation service.

Fetches articles from:
  • NewsAPI  (newsapi.org)
  • GNews API (gnews.io)
  • RSS feeds (feedparser)

Scheduled every 30 minutes via Celery (see celery_app.py).
"""
from __future__ import annotations

import logging
from datetime import datetime
from typing import Any, Dict, List

import feedparser
import httpx

from config import get_settings

logger = logging.getLogger(__name__)
settings = get_settings()

RSS_FEEDS: List[str] = [
    "http://feeds.bbci.co.uk/news/rss.xml",
    "https://rss.nytimes.com/services/xml/rss/nyt/World.xml",
    "https://feeds.skynews.com/feeds/rss/technology.xml",
    "https://www.theguardian.com/world/rss",
]

NEWSAPI_CATEGORIES = [
    "technology", "business", "sports", "health", "science", "entertainment",
]


# ── helpers ──────────────────────────────────────────────────────────────────

def _build_article(
    title: str,
    content: str,
    source: str,
    url: str,
    *,
    author: str | None = None,
    published_date: datetime | None = None,
    image_url: str | None = None,
) -> Dict[str, Any]:
    return {
        "title": title,
        "content": content or title,
        "author": author,
        "published_date": published_date or datetime.utcnow(),
        "source": source,
        "url": url,
        "image_url": image_url,
        "category": None,           # filled later by classifier
        "summary": None,            # filled later by summariser
        "embedding": None,          # filled later by embeddings util
        "is_duplicate": False,
        "fetched_at": datetime.utcnow(),
    }


# ── NewsAPI ───────────────────────────────────────────────────────────────────

async def fetch_newsapi(category: str = "general") -> List[Dict[str, Any]]:
    if not settings.NEWSAPI_KEY:
        logger.warning("NEWSAPI_KEY not set – skipping NewsAPI fetch.")
        return []

    url = "https://newsapi.org/v2/top-headlines"
    params = {
        "category": category,
        "language": "en",
        "pageSize": 20,
        "apiKey": settings.NEWSAPI_KEY,
    }
    async with httpx.AsyncClient(timeout=15) as client:
        resp = await client.get(url, params=params)
        resp.raise_for_status()
        data = resp.json()

    articles = []
    for item in data.get("articles", []):
        articles.append(
            _build_article(
                title=item.get("title", ""),
                content=item.get("content") or item.get("description") or "",
                source=item.get("source", {}).get("name", "NewsAPI"),
                url=item.get("url", ""),
                author=item.get("author"),
                published_date=_parse_date(item.get("publishedAt")),
                image_url=item.get("urlToImage"),
            )
        )
    return articles


# ── GNews ─────────────────────────────────────────────────────────────────────

async def fetch_gnews(topic: str = "world") -> List[Dict[str, Any]]:
    if not settings.GNEWS_API_KEY:
        logger.warning("GNEWS_API_KEY not set – skipping GNews fetch.")
        return []

    url = "https://gnews.io/api/v4/top-headlines"
    params = {
        "topic": topic,
        "lang": "en",
        "max": 20,
        "token": settings.GNEWS_API_KEY,
    }
    async with httpx.AsyncClient(timeout=15) as client:
        resp = await client.get(url, params=params)
        resp.raise_for_status()
        data = resp.json()

    articles = []
    for item in data.get("articles", []):
        articles.append(
            _build_article(
                title=item.get("title", ""),
                content=item.get("content") or item.get("description") or "",
                source=item.get("source", {}).get("name", "GNews"),
                url=item.get("url", ""),
                published_date=_parse_date(item.get("publishedAt")),
                image_url=item.get("image"),
            )
        )
    return articles


# ── RSS ───────────────────────────────────────────────────────────────────────

def fetch_rss() -> List[Dict[str, Any]]:
    articles = []
    for feed_url in RSS_FEEDS:
        try:
            feed = feedparser.parse(feed_url)
            for entry in feed.entries[:10]:
                articles.append(
                    _build_article(
                        title=entry.get("title", ""),
                        content=entry.get("summary") or entry.get("description") or "",
                        source=feed.feed.get("title", "RSS"),
                        url=entry.get("link", ""),
                        published_date=_parse_struct_time(entry.get("published_parsed")),
                    )
                )
        except Exception as exc:
            logger.error("RSS fetch failed for %s: %s", feed_url, exc)
    return articles


# ── aggregator ────────────────────────────────────────────────────────────────

async def fetch_all_news() -> List[Dict[str, Any]]:
    """Fetch from all sources and return a deduplicated-by-url list."""
    results: List[Dict[str, Any]] = []

    # RSS (sync – fast)
    results.extend(fetch_rss())

    # NewsAPI
    for cat in NEWSAPI_CATEGORIES:
        try:
            results.extend(await fetch_newsapi(cat))
        except Exception as exc:
            logger.error("NewsAPI error (%s): %s", cat, exc)

    # GNews
    for topic in ["world", "technology", "business", "sports", "health"]:
        try:
            results.extend(await fetch_gnews(topic))
        except Exception as exc:
            logger.error("GNews error (%s): %s", topic, exc)

    # Deduplicate by URL
    seen_urls: set[str] = set()
    unique = []
    for a in results:
        if a["url"] and a["url"] not in seen_urls:
            seen_urls.add(a["url"])
            unique.append(a)

    logger.info("Fetched %d unique articles from all sources.", len(unique))
    return unique


# ── private helpers ───────────────────────────────────────────────────────────

def _parse_date(date_str: str | None) -> datetime:
    if not date_str:
        return datetime.utcnow()
    try:
        return datetime.fromisoformat(date_str.replace("Z", "+00:00"))
    except Exception:
        return datetime.utcnow()


def _parse_struct_time(st) -> datetime:
    if not st:
        return datetime.utcnow()
    import time
    try:
        return datetime.utcfromtimestamp(time.mktime(st))
    except Exception:
        return datetime.utcnow()
