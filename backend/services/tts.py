"""
Newslytic – text-to-speech service (optional feature).

Uses gTTS (Google Text-to-Speech) to produce MP3 audio summaries.
Falls back gracefully when offline or when gTTS is unavailable.
"""
from __future__ import annotations

import logging
import os
import uuid
from pathlib import Path

logger = logging.getLogger(__name__)

_LANG_MAP = {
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


def generate_audio(text: str, language: str = "en", output_dir: str = "audio_files") -> str:
    """
    Convert *text* to speech and save it as an MP3 file.

    Parameters
    ----------
    text       : Text to convert (ideally the article summary)
    language   : ISO 639-1 language code
    output_dir : Directory where the MP3 is saved

    Returns
    -------
    Path to the generated MP3 file.

    Raises
    ------
    RuntimeError if audio generation fails.
    """
    Path(output_dir).mkdir(parents=True, exist_ok=True)
    lang_code = _LANG_MAP.get(language, "en")
    filename = f"{uuid.uuid4().hex}.mp3"
    file_path = os.path.join(output_dir, filename)

    try:
        from gtts import gTTS
        tts = gTTS(text=text, lang=lang_code, slow=False)
        tts.save(file_path)
        logger.info("Audio saved to %s", file_path)
        return file_path
    except Exception as exc:
        logger.error("gTTS failed: %s", exc)
        raise RuntimeError(f"Audio generation failed: {exc}") from exc
