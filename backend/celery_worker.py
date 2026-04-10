"""
Newslytic – Celery worker for background tasks.
"""
from __future__ import annotations

import asyncio
import logging
import os
import sys

# Ensure the /app directory is on the path so submodules (services, utils, etc.) are importable
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from datetime import datetime

from celery import Celery
from celery.schedules import crontab

from config import get_settings

logger = logging.getLogger(__name__)
settings = get_settings()

celery_app = Celery(
    "newslytic",
    broker=settings.REDIS_URL,
    backend=settings.REDIS_URL,
)

celery_app.conf.beat_schedule = {
    "fetch-news-every-30-min": {
        "task": "celery_worker.fetch_and_process_news",
        "schedule": crontab(minute="*/30"),
    }
}
celery_app.conf.timezone = "UTC"


@celery_app.task(name="celery_worker.fetch_and_process_news", bind=True, max_retries=3)
def fetch_and_process_news(self):
    """Fetch news from all sources and run the full pipeline."""
    try:
        asyncio.run(_async_fetch_and_process())
    except Exception as exc:
        logger.error("fetch_and_process_news failed: %s", exc)
        raise self.retry(exc=exc, countdown=60)


async def _async_fetch_and_process():
    from motor.motor_asyncio import AsyncIOMotorClient
    from services.news_fetcher import fetch_all_news
    from services.summarizer import summarise
    from services.classifier import classify
    from utils.embeddings import embed_single, is_duplicate
    from utils.preprocessing import preprocess

    client = AsyncIOMotorClient(settings.MONGODB_URL)
    db = client[settings.MONGODB_DB]
    articles_col = db["articles"]

    raw_articles = await fetch_all_news()
    logger.info("Processing %d raw articles.", len(raw_articles))

    # Fetch existing embeddings for duplicate check (last 500 articles)
    existing_docs = await articles_col.find(
        {"embedding": {"$ne": None}},
        {"embedding": 1},
    ).sort("fetched_at", -1).limit(500).to_list(500)
    existing_embeddings = [doc["embedding"] for doc in existing_docs]

    inserted = 0
    for article in raw_articles:
        # Skip articles with no meaningful content
        if not article["title"] or not article["content"]:
            continue

        # Preprocess
        processed = preprocess(article["content"])
        clean_text = processed["clean_text"]

        # Embed
        embedding = embed_single(article["title"] + " " + clean_text[:500])

        # Duplicate detection
        if is_duplicate(embedding, existing_embeddings):
            logger.debug("Duplicate skipped: %s", article["title"][:60])
            continue

        # Classify
        category = classify(article["title"], clean_text)

        # Summarise
        summary = summarise(clean_text)

        doc = {
            **article,
            "category": category,
            "summary": summary,
            "embedding": embedding,
            "processed_at": datetime.utcnow(),
        }

        # Upsert by URL
        await articles_col.update_one(
            {"url": article["url"]},
            {"$setOnInsert": doc},
            upsert=True,
        )
        existing_embeddings.append(embedding)
        inserted += 1

    logger.info("Pipeline complete: %d new articles stored.", inserted)
    client.close()

@celery_app.task(name="celery_worker.fetch_local_news_task", bind=True)
def fetch_local_news_task(self, state: str):
    """Fetch location-specific news in the background."""
    try:
        asyncio.run(_async_fetch_local(state))
    except Exception as exc:
        logger.error("fetch_local_news_task failed for %s: %s", state, exc)

async def _async_fetch_local(state: str):
    from motor.motor_asyncio import AsyncIOMotorClient
    from services.location_news import fetch_state_news
    from services.summarizer import summarise
    from services.classifier import classify
    from utils.embeddings import embed_single, is_duplicate
    from utils.preprocessing import preprocess

    client = AsyncIOMotorClient(settings.MONGODB_URL)
    db = client[settings.MONGODB_DB]
    
    raw = await fetch_state_news(state)
    logger.info("Processing %d raw local articles for %s", len(raw), state)

    existing_docs = await db["articles"].find({"embedding": {"$ne": None}}, {"embedding": 1}).sort("published_date", -1).limit(500).to_list(500)
    existing_embeddings = [doc["embedding"] for doc in existing_docs]

    inserted = 0
    for article in raw:
        if not article.get("title") or not article.get("content"):
            continue
        processed = preprocess(article["content"])
        clean_text = processed["clean_text"]
        
        embedding = embed_single(article["title"] + " " + clean_text[:500])
        if is_duplicate(embedding, existing_embeddings):
            continue

        category = classify(article["title"], clean_text)
        summary = summarise(clean_text)

        doc = {
            **article,
            "category": category,
            "summary": summary,
            "embedding": embedding,
        }

        result = await db["articles"].update_one(
            {"url": article["url"]},
            {"$setOnInsert": doc},
            upsert=True,
        )
        existing_embeddings.append(embedding)
        if result.upserted_id:
            inserted += 1

    logger.info("Local pipeline complete: %d new articles for %s", inserted, state)
    client.close()
