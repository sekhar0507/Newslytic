"""
Newslytic – zero-shot news category classifier.

Uses facebook/bart-large-mnli for zero-shot classification so no
fine-tuning dataset is required. Swap for a fine-tuned
distilbert-base-uncased checkpoint when available.
"""
from __future__ import annotations

import logging
from functools import lru_cache

from transformers import pipeline

logger = logging.getLogger(__name__)

CATEGORIES = [
    "technology", "business", "politics", "sports",
    "health", "science", "entertainment", "world",
]


@lru_cache(maxsize=1)
def _get_pipeline():
    logger.info("Loading classification pipeline (zero-shot).")
    return pipeline(
        "zero-shot-classification",
        model="facebook/bart-large-mnli",
        device=-1,
    )


def classify(title: str, content: str = "") -> str:
    """
    Return the most likely category label from CATEGORIES.
    Falls back to 'world' on error.
    """
    text = f"{title}. {content[:300]}"
    try:
        result = _get_pipeline()(text, CATEGORIES, multi_label=False)
        return result["labels"][0]
    except Exception as exc:
        logger.warning("Classification failed (%s). Defaulting to 'world'.", exc)
        return _keyword_fallback(title + " " + content)


def _keyword_fallback(text: str) -> str:
    """Naïve keyword-based classifier used when the model is unavailable."""
    text_lower = text.lower()
    rules = {
        "technology": ["ai", "tech", "software", "hardware", "robot", "cyber", "app", "startup"],
        "business": ["market", "stock", "economy", "trade", "bank", "finance", "company"],
        "sports": ["football", "cricket", "tennis", "nba", "fifa", "olympic", "match", "goal"],
        "health": ["health", "disease", "vaccine", "hospital", "pandemic", "medicine", "doctor"],
        "science": ["science", "research", "space", "nasa", "climate", "study", "physics"],
        "politics": ["president", "election", "government", "policy", "minister", "senate", "vote"],
        "entertainment": ["movie", "music", "celebrity", "award", "film", "actor", "singer"],
    }
    for category, keywords in rules.items():
        if any(kw in text_lower for kw in keywords):
            return category
    return "world"
