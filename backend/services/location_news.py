"""
Newslytic – location-based news fetcher.

Fetches regional news for Indian states using NewsAPI
with state-specific queries and regional RSS feeds.
"""
from __future__ import annotations

import logging
from datetime import datetime
from typing import Any, Dict, List

import httpx
import feedparser

from config import get_settings

logger = logging.getLogger(__name__)
settings = get_settings()

# ── State → search keywords + RSS feeds ───────────────────────────────────────

STATE_CONFIG: Dict[str, Dict] = {
    "Tamil Nadu": {
        "keywords": ["Tamil Nadu", "Chennai", "TN government", "Tamil"],
        "rss": [
            "https://www.thehindu.com/news/national/tamil-nadu/feeder/default.rss",
            "https://timesofindia.indiatimes.com/rssfeeds/-2128936835.cms",
        ],
        "language": "ta",
    },
    "Maharashtra": {
        "keywords": ["Maharashtra", "Mumbai", "Pune", "Nashik"],
        "rss": [
            "https://timesofindia.indiatimes.com/rssfeeds/4719148.cms",
        ],
        "language": "en",
    },
    "Delhi": {
        "keywords": ["Delhi", "New Delhi", "NCR", "Delhi government"],
        "rss": [
            "https://timesofindia.indiatimes.com/rssfeeds/4719148.cms",
        ],
        "language": "en",
    },
    "Karnataka": {
        "keywords": ["Karnataka", "Bengaluru", "Bangalore", "Mysuru"],
        "rss": [],
        "language": "en",
    },
    "Kerala": {
        "keywords": ["Kerala", "Thiruvananthapuram", "Kochi", "Kozhikode"],
        "rss": [],
        "language": "en",
    },
    "Andhra Pradesh": {
        "keywords": ["Andhra Pradesh", "Amaravati", "Visakhapatnam", "Vijayawada"],
        "rss": [],
        "language": "en",
    },
    "Telangana": {
        "keywords": ["Telangana", "Hyderabad", "KTR", "BRS"],
        "rss": [],
        "language": "en",
    },
    "Gujarat": {
        "keywords": ["Gujarat", "Ahmedabad", "Surat", "Vadodara"],
        "rss": [],
        "language": "en",
    },
    "Rajasthan": {
        "keywords": ["Rajasthan", "Jaipur", "Jodhpur", "Udaipur"],
        "rss": [],
        "language": "en",
    },
    "Uttar Pradesh": {
        "keywords": ["Uttar Pradesh", "Lucknow", "Varanasi", "Agra", "UP government"],
        "rss": [],
        "language": "en",
    },
    "West Bengal": {
        "keywords": ["West Bengal", "Kolkata", "Mamata", "TMC"],
        "rss": [],
        "language": "en",
    },
    "Punjab": {
        "keywords": ["Punjab", "Chandigarh", "Amritsar", "Ludhiana"],
        "rss": [],
        "language": "en",
    },
    "Madhya Pradesh": {
        "keywords": ["Madhya Pradesh", "Bhopal", "Indore", "MP government"],
        "rss": [],
        "language": "en",
    },
    "Bihar": {
        "keywords": ["Bihar", "Patna", "Nitish Kumar", "Bihar government"],
        "rss": [],
        "language": "en",
    },
    "Odisha": {
        "keywords": ["Odisha", "Bhubaneswar", "Cuttack", "Puri"],
        "rss": [],
        "language": "en",
    },
}

# India-wide news RSS
INDIA_RSS_FEEDS = [
    "https://timesofindia.indiatimes.com/rssfeeds/-2128936835.cms",
    "https://www.thehindu.com/news/national/feeder/default.rss",
    "https://indianexpress.com/section/india/feed/",
    "https://www.ndtv.com/india/rss",
]


def _build_article(title, content, source, url, region="India",
                   published_date=None, image_url=None):
    return {
        "title": title,
        "content": content or title,
        "author": None,
        "published_date": published_date or datetime.utcnow(),
        "source": source,
        "url": url,
        "image_url": image_url,
        "category": None,
        "summary": None,
        "embedding": None,
        "is_duplicate": False,
        "region": region,
        "fetched_at": datetime.utcnow(),
    }


async def fetch_state_news(state: str) -> List[Dict[str, Any]]:
    """Fetch news specific to an Indian state."""
    config = STATE_CONFIG.get(state, {})
    if not config:
        return await fetch_india_news()

    articles = []

    # RSS feeds for this state
    for feed_url in config.get("rss", []):
        try:
            feed = feedparser.parse(feed_url)
            for entry in feed.entries[:8]:
                articles.append(_build_article(
                    title=entry.get("title", ""),
                    content=entry.get("summary") or entry.get("description") or "",
                    source=feed.feed.get("title", "RSS"),
                    url=entry.get("link", ""),
                    region=state,
                ))
        except Exception as exc:
            logger.error("RSS error for %s: %s", state, exc)

    # NewsAPI keyword search
    if settings.NEWSAPI_KEY:
        for keyword in config.get("keywords", [])[:2]:
            try:
                async with httpx.AsyncClient(timeout=15) as client:
                    resp = await client.get(
                        "https://newsapi.org/v2/everything",
                        params={
                            "q": keyword,
                            "language": "en",
                            "sortBy": "publishedAt",
                            "pageSize": 10,
                            "apiKey": settings.NEWSAPI_KEY,
                        }
                    )
                    data = resp.json()
                    for item in data.get("articles", []):
                        articles.append(_build_article(
                            title=item.get("title", ""),
                            content=item.get("content") or item.get("description") or "",
                            source=item.get("source", {}).get("name", "NewsAPI"),
                            url=item.get("url", ""),
                            region=state,
                            image_url=item.get("urlToImage"),
                        ))
            except Exception as exc:
                logger.error("NewsAPI error for %s: %s", keyword, exc)

    # Also include India-wide news
    india_articles = await fetch_india_news()
    articles.extend(india_articles[:10])

    # Deduplicate by URL
    seen, unique = set(), []
    for a in articles:
        if a["url"] and a["url"] not in seen:
            seen.add(a["url"])
            unique.append(a)

    logger.info("Fetched %d articles for state: %s", len(unique), state)
    return unique


async def fetch_india_news() -> List[Dict[str, Any]]:
    """Fetch India-wide news."""
    articles = []

    for feed_url in INDIA_RSS_FEEDS:
        try:
            feed = feedparser.parse(feed_url)
            for entry in feed.entries[:8]:
                articles.append(_build_article(
                    title=entry.get("title", ""),
                    content=entry.get("summary") or "",
                    source=feed.feed.get("title", "RSS"),
                    url=entry.get("link", ""),
                    region="India",
                ))
        except Exception as exc:
            logger.error("India RSS error: %s", exc)

    return articles
