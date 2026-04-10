"""
Newslytic – text preprocessing pipeline.

Covers: HTML removal → tokenisation → stopword removal →
        sentence segmentation → normalisation.
"""
import re
import logging
from typing import List

import nltk
from bs4 import BeautifulSoup

logger = logging.getLogger(__name__)

# Download NLTK assets once
for pkg in ("punkt", "stopwords", "punkt_tab"):
    try:
        nltk.download(pkg, quiet=True)
    except Exception:
        pass

from nltk.corpus import stopwords
from nltk.tokenize import sent_tokenize, word_tokenize

ENGLISH_STOPS = set(stopwords.words("english"))


def strip_html(text: str) -> str:
    """Remove HTML tags and decode entities."""
    return BeautifulSoup(text, "html.parser").get_text(separator=" ")


def normalise(text: str) -> str:
    """Lower-case, collapse whitespace, drop non-ASCII punctuation."""
    text = text.lower()
    text = re.sub(r"[^a-z0-9\s.,!?'-]", " ", text)
    text = re.sub(r"\s+", " ", text)
    return text.strip()


def remove_stopwords(tokens: List[str]) -> List[str]:
    return [t for t in tokens if t not in ENGLISH_STOPS and len(t) > 1]


def preprocess(raw_text: str) -> dict:
    """
    Full pipeline.

    Returns
    -------
    dict with keys:
        clean_text   – cleaned string suitable for model input
        sentences    – list of sentences
        tokens       – filtered word tokens
    """
    text = strip_html(raw_text)
    sentences: List[str] = sent_tokenize(text)
    clean_text = " ".join(sentences)

    normalised = normalise(clean_text)
    tokens = word_tokenize(normalised)
    tokens = remove_stopwords(tokens)

    return {
        "clean_text": clean_text,
        "sentences": sentences,
        "tokens": tokens,
    }
