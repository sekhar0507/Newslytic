"""
Newslytic – sentence embedding helpers.

Uses sentence-transformers/all-MiniLM-L6-v2 to produce
384-dimensional dense vectors for duplicate detection and
content-based recommendation.
"""
from __future__ import annotations

import logging
from functools import lru_cache
from typing import List

import numpy as np
from sentence_transformers import SentenceTransformer
from sklearn.metrics.pairwise import cosine_similarity

from config import get_settings

logger = logging.getLogger(__name__)
settings = get_settings()


@lru_cache(maxsize=1)
def _get_model() -> SentenceTransformer:
    logger.info("Loading embedding model: %s", settings.EMBEDDING_MODEL)
    return SentenceTransformer(settings.EMBEDDING_MODEL)


def embed(texts: List[str]) -> np.ndarray:
    """Return L2-normalised embeddings for *texts*."""
    model = _get_model()
    vectors = model.encode(texts, normalize_embeddings=True, show_progress_bar=False)
    return vectors  # shape (N, 384)


def embed_single(text: str) -> List[float]:
    """Convenience wrapper – returns a plain Python list."""
    return embed([text])[0].tolist()


def similarity_matrix(vecs: np.ndarray) -> np.ndarray:
    """Cosine similarity matrix for a batch of vectors."""
    return cosine_similarity(vecs)


def is_duplicate(
    new_embedding: List[float],
    existing_embeddings: List[List[float]],
    threshold: float | None = None,
) -> bool:
    """
    Return True when *new_embedding* is too similar to any of
    *existing_embeddings* (cosine ≥ threshold).
    """
    if not existing_embeddings:
        return False
    thr = threshold or settings.DUPLICATE_THRESHOLD
    new_vec = np.array(new_embedding).reshape(1, -1)
    existing_matrix = np.array(existing_embeddings)
    scores = cosine_similarity(new_vec, existing_matrix)[0]
    return bool(scores.max() >= thr)
