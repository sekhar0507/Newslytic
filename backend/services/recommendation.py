"""
Newslytic – content-based personalised recommendation engine.

Algorithm
---------
1. Build a user preference vector by averaging the embeddings of
   articles matching the user's preferred categories.
2. Rank candidate articles by cosine similarity to that vector.
3. Return the top-N article_ids with relevance scores.
"""
from __future__ import annotations

import logging
from typing import Any, Dict, List

import numpy as np
from sklearn.metrics.pairwise import cosine_similarity

from utils.embeddings import embed

logger = logging.getLogger(__name__)


def _user_preference_vector(
    preferred_categories: List[str],
    all_articles: List[Dict[str, Any]],
) -> np.ndarray | None:
    """
    Average the embeddings of articles whose category matches the user's
    preferences.  Returns None when no matching articles are found.
    """
    matching_embeddings = [
        np.array(a["embedding"])
        for a in all_articles
        if a.get("embedding") and a.get("category") in preferred_categories
    ]
    if not matching_embeddings:
        return None
    return np.mean(matching_embeddings, axis=0, keepdims=True)


def recommend(
    user: Dict[str, Any],
    all_articles: List[Dict[str, Any]],
    top_n: int = 20,
) -> List[Dict[str, Any]]:
    """
    Return up to *top_n* articles ranked by relevance for *user*.

    Parameters
    ----------
    user          MongoDB user document (must have preferred_categories)
    all_articles  List of article documents with 'embedding' and 'category'
    top_n         Number of results to return

    Returns
    -------
    List of dicts: {"article": <doc>, "relevance_score": float}
    """
    preferred = user.get("preferred_categories", [])
    if not preferred:
        # No preference – return latest articles
        return [{"article": a, "relevance_score": 1.0} for a in all_articles[:top_n]]

    pref_vector = _user_preference_vector(preferred, all_articles)

    candidates = [a for a in all_articles if a.get("embedding") and not a.get("is_duplicate")]

    if pref_vector is None or not candidates:
        # Fall back to category filter
        filtered = [a for a in all_articles if a.get("category") in preferred]
        return [{"article": a, "relevance_score": 1.0} for a in filtered[:top_n]]

    embeddings_matrix = np.array([a["embedding"] for a in candidates])
    scores = cosine_similarity(pref_vector, embeddings_matrix)[0]

    ranked = sorted(
        zip(candidates, scores.tolist()),
        key=lambda x: x[1],
        reverse=True,
    )

    results = []
    for article, score in ranked[:top_n]:
        results.append({"article": article, "relevance_score": round(score, 4)})

    logger.info("Recommendation: returned %d articles for user %s", len(results), user.get("_id"))
    return results
