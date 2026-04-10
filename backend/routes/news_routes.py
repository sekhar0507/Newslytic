"""
Newslytic – news API routes.

GET  /news/feed/{user_id}        → personalised world feed
GET  /news/local/{user_id}       → location-based local feed
GET  /news/{article_id}          → single article detail
POST /news/translate             → translate article summary
"""
from __future__ import annotations

import logging
from bson import ObjectId
from fastapi import APIRouter, Depends, HTTPException, Query
from motor.motor_asyncio import AsyncIOMotorDatabase

from database import get_db
from models.article import ArticleOut, FeedItem, TranslateRequest, TranslateResponse
from services.recommendation import recommend
from services.translator import translate
from services.location_news import fetch_state_news, fetch_india_news
from services.summarizer import summarise
from services.classifier import classify
from utils.embeddings import embed_single, is_duplicate
from utils.preprocessing import preprocess

logger = logging.getLogger(__name__)
router = APIRouter(prefix="/news", tags=["News"])


def _fmt_article(doc: dict) -> dict:
    doc["article_id"] = str(doc.pop("_id", doc.get("article_id", "")))
    doc.setdefault("audio_available", False)
    doc.setdefault("region", "world")
    return doc


def _translate_article(doc: dict, language: str) -> dict:
    if not language or language == "en":
        return doc
    translated = doc.copy()
    translated["title"] = translate(translated.get("title", ""), language)
    translated["summary"] = translate(translated.get("summary", ""), language)
    if translated.get("content"):
        translated["content"] = translate(translated.get("content", ""), language)
    return translated


async def _process_and_store(articles, db, existing_embeddings):
    """Run AI pipeline on raw articles and store in DB."""
    inserted = []
    for article in articles:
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
            doc["_id"] = result.upserted_id
            inserted.append(doc)
    return inserted


@router.get("/feed/{user_id}", response_model=list[FeedItem])
async def get_feed(
    user_id: str,
    limit: int = Query(20, ge=1, le=100),
    language: str | None = Query(default=None),
    db: AsyncIOMotorDatabase = Depends(get_db),
):
    """Return personalised world news feed for user."""
    user = await db["users"].find_one({"_id": ObjectId(user_id)})
    if not user:
        raise HTTPException(404, "User not found")

    articles = await db["articles"].find(
        {"summary": {"$ne": None}, "is_duplicate": False,
         "region": {"$in": ["world", "World", None]}}
    ).sort("published_date", -1).limit(200).to_list(200)

    lang = language or user.get("preferred_language", "en")
    ranked = recommend(user, articles, top_n=limit)
    feed_items = []
    for idx, item in enumerate(ranked):
        art = item["article"]
        translated = _translate_article(_fmt_article(art), lang)
        feed_items.append(FeedItem(
            feed_id=f"{user_id}_world_{art.get('_id', idx)}",
            article=ArticleOut(**translated),
            relevance_score=item["relevance_score"],
        ))
    return feed_items


@router.get("/local/{user_id}", response_model=list[FeedItem])
async def get_local_feed(
    user_id: str,
    limit: int = Query(20, ge=1, le=100),
    language: str | None = Query(default=None),
    db: AsyncIOMotorDatabase = Depends(get_db),
):
    """Return location-based local news feed for user."""
    user = await db["users"].find_one({"_id": ObjectId(user_id)})
    if not user:
        raise HTTPException(404, "User not found")

    state = user.get("location_state")
    if not state:
        raise HTTPException(400, "User location not set")

    # Check if we have recent local articles in DB
    existing = await db["articles"].find(
        {"region": state, "summary": {"$ne": None}}
    ).sort("published_date", -1).limit(50).to_list(50)

    # If less than 5 local articles, fetch fresh ones
    if len(existing) < 3:
        existing_embeddings = [
            doc["embedding"] for doc in
            await db["articles"].find({"embedding": {"$ne": None}}, {"embedding": 1})
            .limit(500).to_list(500)
        ]
        raw = await fetch_state_news(state)
        await _process_and_store(raw, db, existing_embeddings)

        existing = await db["articles"].find(
            {"region": {"$in": [state, "India"]}, "summary": {"$ne": None}}
        ).sort("published_date", -1).limit(100).to_list(100)

    lang = language or user.get("preferred_language", "en")
    ranked = recommend(user, existing, top_n=limit)
    feed_items = []
    for idx, item in enumerate(ranked):
        art = item["article"]
        translated = _translate_article(_fmt_article(art), lang)
        feed_items.append(FeedItem(
            feed_id=f"{user_id}_local_{art.get('_id', idx)}",
            article=ArticleOut(**translated),
            relevance_score=item["relevance_score"],
        ))
    return feed_items


@router.get("/{article_id}", response_model=ArticleOut)
async def get_article(
    article_id: str,
    language: str | None = Query(default=None),
    db: AsyncIOMotorDatabase = Depends(get_db),
):
    doc = await db["articles"].find_one({"_id": ObjectId(article_id)})
    if not doc:
        raise HTTPException(404, "Article not found")
    fmt_doc = _fmt_article(doc)
    return ArticleOut(**_translate_article(fmt_doc, language or "en"))


@router.post("/translate", response_model=TranslateResponse)
async def translate_article(
    req: TranslateRequest,
    db: AsyncIOMotorDatabase = Depends(get_db),
):
    doc = await db["articles"].find_one({"_id": ObjectId(req.article_id)})
    if not doc:
        raise HTTPException(404, "Article not found")
    summary = doc.get("summary", "")
    translated = translate(summary, req.target_language.value)
    return TranslateResponse(
        article_id=req.article_id,
        target_language=req.target_language,
        translated_summary=translated,
    )

# (patch applied above)
