"""
Newslytic – AI summarisation service.

Model: facebook/bart-large-cnn
Falls back gracefully when GPU/memory is limited.
"""
from __future__ import annotations

import logging
from functools import lru_cache

from transformers import pipeline

from config import get_settings

logger = logging.getLogger(__name__)
settings = get_settings()


@lru_cache(maxsize=1)
def _get_pipeline():
    logger.info("Loading summarisation model: %s", settings.SUMMARIZER_MODEL)
    return pipeline(
        "summarization",
        model=settings.SUMMARIZER_MODEL,
        device=-1,          # CPU; change to 0 for GPU
        truncation=True,
    )


def summarise(text: str) -> str:
    """
    Produce an ~120-word summary of *text*.

    Falls back to a naïve extractive summary when the model
    cannot be loaded (e.g. no internet / low memory).
    """
    text = text.strip()
    if not text:
        return ""

    # Truncate input to 1 024 tokens worth of characters to stay within
    # BART's 1 024 token limit.
    text = text[:3800]

    try:
        result = _get_pipeline()(
            text,
            max_length=settings.SUMMARY_MAX_LENGTH,
            min_length=settings.SUMMARY_MIN_LENGTH,
            do_sample=False,
        )
        return result[0]["summary_text"]
    except Exception as exc:
        logger.warning("Summarisation model failed (%s), using fallback.", exc)
        return _extractive_fallback(text)


def _extractive_fallback(text: str, n_sentences: int = 3) -> str:
    """Return the first *n_sentences* sentences as a rough summary."""
    import re
    sentences = re.split(r"(?<=[.!?])\s+", text)
    return " ".join(sentences[:n_sentences])
