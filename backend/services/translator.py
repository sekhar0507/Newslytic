"""
Newslytic – multilingual translation service.

Uses deep-translator (Google Translate) as primary.
Falls back to Helsinki-NLP MarianMT if offline.

Supported target languages:
  en – English (no-op)
  ta – Tamil
  hi – Hindi
  ar – Arabic
  fr – French
"""
from __future__ import annotations

import logging
from functools import lru_cache

logger = logging.getLogger(__name__)

LANG_MAP = {
    "en": "english",
    "ta": "tamil",
    "hi": "hindi",
    "te": "telugu",
    "kn": "kannada",
    "ml": "malayalam",
    "bn": "bengali",
    "mr": "marathi",
    "gu": "gujarati",
    "pa": "punjabi",
    "ur": "urdu",
    "ar": "arabic",
    "fr": "french",
}

GOOGLE_LANG_MAP = {
    "en": "en",
    "ta": "ta",
    "hi": "hi",
    "te": "te",
    "kn": "kn",
    "ml": "ml",
    "bn": "bn",
    "mr": "mr",
    "gu": "gu",
    "pa": "pa",
    "ur": "ur",
    "ar": "ar",
    "fr": "fr",
}


def translate(text: str, target_language: str) -> str:
    """
    Translate *text* from English into *target_language*.
    Returns original text if translation fails.
    """
    if not text or target_language == "en":
        return text

    if target_language not in GOOGLE_LANG_MAP:
        return text

    # Try Google Translate via deep-translator first (fast, no model download)
    try:
        from deep_translator import GoogleTranslator
        lang_code = GOOGLE_LANG_MAP[target_language]
        # deep-translator has 5000 char limit per call, chunk if needed
        chunks = _chunk_text(text, max_chars=4500)
        translated = []
        for chunk in chunks:
            result = GoogleTranslator(source="en", target=lang_code).translate(chunk)
            translated.append(result or chunk)
        return " ".join(translated)
    except Exception as exc:
        logger.warning("Google Translate failed (%s), trying MarianMT fallback.", exc)

    # Fallback: Helsinki-NLP MarianMT (works offline)
    try:
        return _marian_translate(text, target_language)
    except Exception as exc:
        logger.error("All translation methods failed: %s", exc)
        return text


def _marian_translate(text: str, target_language: str) -> str:
    """Offline fallback using Helsinki-NLP MarianMT models."""
    from transformers import MarianMTModel, MarianTokenizer

    MODEL_MAP = {
        "ta": "Helsinki-NLP/opus-mt-en-dra",
        "hi": "Helsinki-NLP/opus-mt-en-hi",
        "te": "Helsinki-NLP/opus-mt-en-mul",
        "kn": "Helsinki-NLP/opus-mt-en-mul",
        "ml": "Helsinki-NLP/opus-mt-en-mul",
        "bn": "Helsinki-NLP/opus-mt-en-mul",
        "mr": "Helsinki-NLP/opus-mt-en-mul",
        "gu": "Helsinki-NLP/opus-mt-en-mul",
        "pa": "Helsinki-NLP/opus-mt-en-mul",
        "ur": "Helsinki-NLP/opus-mt-en-ur",
        "ar": "Helsinki-NLP/opus-mt-en-ar",
        "fr": "Helsinki-NLP/opus-mt-en-fr",
    }

    if target_language not in MODEL_MAP:
        return text

    model_name = MODEL_MAP[target_language]
    tokenizer = MarianTokenizer.from_pretrained(model_name)
    model = MarianMTModel.from_pretrained(model_name)

    chunks = _chunk_text(text, max_chars=400)
    translated_chunks = []
    for chunk in chunks:
        encoded = tokenizer([chunk], return_tensors="pt", padding=True, truncation=True)
        tokens = model.generate(**encoded)
        translated_chunks.append(tokenizer.decode(tokens[0], skip_special_tokens=True))
    return " ".join(translated_chunks)


def _chunk_text(text: str, max_chars: int = 4500) -> list[str]:
    """Split text into chunks on sentence boundaries."""
    import re
    sentences = re.split(r"(?<=[.!?])\s+", text)
    chunks, current = [], ""
    for sentence in sentences:
        if len(current) + len(sentence) > max_chars and current:
            chunks.append(current.strip())
            current = sentence
        else:
            current += " " + sentence
    if current.strip():
        chunks.append(current.strip())
    return chunks or [text]
