"""
Newslytic – audio / TTS routes.

POST /audio/generate    → generate MP3 from article summary
GET  /audio/{audio_id}  → stream the MP3 file
"""
from __future__ import annotations

import logging
import uuid
from datetime import datetime
from pathlib import Path

from bson import ObjectId
from fastapi import APIRouter, Depends, HTTPException
from fastapi.responses import FileResponse

from config import get_settings
from database import get_db
from models.article import AudioRequest, AudioResponse
from services.tts import generate_audio

logger = logging.getLogger(__name__)
router = APIRouter(prefix="/audio", tags=["Audio"])
settings = get_settings()


@router.post("/generate", response_model=AudioResponse)
async def create_audio(req: AudioRequest, db=Depends(get_db)):
    """Generate an MP3 summary for the given article."""
    article = await db["articles"].find_one({"_id": ObjectId(req.article_id)})
    if not article:
        raise HTTPException(404, "Article not found")

    summary = article.get("summary")
    if not summary:
        raise HTTPException(422, "Article has no summary yet")

    try:
        file_path = generate_audio(summary, req.language.value, settings.TTS_OUTPUT_DIR)
    except RuntimeError as exc:
        raise HTTPException(500, str(exc))

    audio_id = uuid.uuid4().hex
    doc = {
        "_id": audio_id,
        "article_id": req.article_id,
        "audio_file_path": file_path,
        "language": req.language.value,
        "created_at": datetime.utcnow(),
    }
    await db["audio_summaries"].insert_one(doc)

    return AudioResponse(
        audio_id=audio_id,
        article_id=req.article_id,
        audio_url=f"/audio/{audio_id}",
        language=req.language,
    )


@router.get("/{audio_id}")
async def stream_audio(audio_id: str, db=Depends(get_db)):
    """Stream the MP3 audio file."""
    doc = await db["audio_summaries"].find_one({"_id": audio_id})
    if not doc:
        raise HTTPException(404, "Audio not found")

    path = Path(doc["audio_file_path"])
    if not path.exists():
        raise HTTPException(410, "Audio file no longer available")

    return FileResponse(path, media_type="audio/mpeg", filename=path.name)
