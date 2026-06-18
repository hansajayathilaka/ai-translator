"""Application configuration: paths, defaults, language list, model fallbacks."""

from __future__ import annotations

import os
from pathlib import Path

from dotenv import load_dotenv

load_dotenv()

# --- Paths -------------------------------------------------------------------
ROOT_DIR = Path(__file__).resolve().parent.parent
DATA_DIR = ROOT_DIR / "data"
UPLOAD_DIR = DATA_DIR / "uploads"
DB_PATH = DATA_DIR / "translator.db"

DATA_DIR.mkdir(parents=True, exist_ok=True)
UPLOAD_DIR.mkdir(parents=True, exist_ok=True)


# --- Gemini ------------------------------------------------------------------
def get_api_key() -> str | None:
    """API key from environment (.env). UI may override per-session."""
    return os.getenv("GEMINI_API_KEY")


# Best-effort defaults. The UI fetches the live model list at runtime; these are
# only used as a fallback when listing fails or for first render.
DEFAULT_MODEL = os.getenv("GEMINI_DEFAULT_MODEL", "gemini-2.5-flash")
FALLBACK_MODELS = [
    "gemini-2.5-flash",
    "gemini-2.5-pro",
    "gemini-2.5-flash-lite",
]


# --- Languages ---------------------------------------------------------------
# Common languages; the pair the user works in defaults to Sinhala <-> English.
LANGUAGES = [
    "Sinhala",
    "English",
    "Tamil",
    "Hindi",
    "Japanese",
    "Chinese (Simplified)",
    "Korean",
    "French",
    "German",
    "Spanish",
    "Portuguese",
    "Arabic",
    "Russian",
    "Italian",
]

DEFAULT_SOURCE_LANG = "Sinhala"
DEFAULT_TARGET_LANG = "English"


# --- Translation tuning ------------------------------------------------------
# How many paragraphs to send to Gemini in one batched call.
SEGMENT_BATCH_SIZE = int(os.getenv("TRANSLATE_BATCH_SIZE", "6"))
# Characters of source per chapter sampled when building the book profile.
BOOK_SAMPLE_CHARS = 800
