"""
preprocessor.py
----------------
Responsible for text normalization, tokenization, and cleaning.

Goals:
- Prepare both resume and job texts for feature extraction
- Lowercase, strip punctuation, remove stopwords
- Keep numeric and technical tokens (e.g., "C++", "AWS", "Node.js")

This module must stay lightweight, deterministic, and language-agnostic.
"""

import re
import string
from typing import List
from nltk.corpus import stopwords
import nltk
from .config import MIN_TOKEN_LENGTH, REMOVE_STOPWORDS, ALLOWED_CHARACTERS

# Ensure NLTK stopwords are downloaded
nltk.download("stopwords", quiet=True)
STOPWORDS = set(stopwords.words("english"))


# ───────────────────────────────────────────────────────────────
# 🧹 BASIC CLEANING
# ───────────────────────────────────────────────────────────────

def clean_text(text: str) -> str:
    """
    Removes HTML tags, excessive whitespace, and lowercases text.
    """
    if not text:
        return ""
    # Remove HTML tags
    text = re.sub(r"<.*?>", " ", text)
    # Normalize spaces
    text = re.sub(r"\s+", " ", text)
    return text.strip().lower()


# ───────────────────────────────────────────────────────────────
# ✂️ TOKENIZATION
# ───────────────────────────────────────────────────────────────

def tokenize(text: str) -> List[str]:
    """
    Tokenizes text into words.
    - Keeps alphanumeric + technical tokens (C++, AWS, etc.)
    - Removes punctuation unless part of a known pattern
    """
    if not text:
        return []

    # Remove punctuation except technical symbols
    allowed_chars = ALLOWED_CHARACTERS
    text = "".join(ch if ch.lower() in allowed_chars else " " for ch in text.lower())

    tokens = text.split()
    return tokens


# ───────────────────────────────────────────────────────────────
# 🧠 ADVANCED CLEANING + STOPWORDS
# ───────────────────────────────────────────────────────────────

def preprocess(text: str) -> List[str]:
    """
    Full preprocessing pipeline:
    - Clean HTML & spaces
    - Tokenize
    - Remove stopwords
    - Filter short tokens
    """
    text = clean_text(text)
    tokens = tokenize(text)

    processed = []
    for token in tokens:
        if len(token) < MIN_TOKEN_LENGTH:
            continue
        if REMOVE_STOPWORDS and token in STOPWORDS:
            continue
        processed.append(token)

    return processed


# ───────────────────────────────────────────────────────────────
# 🧩 HELPER FUNCTIONS
# ───────────────────────────────────────────────────────────────

def join_tokens(tokens: List[str]) -> str:
    """
    Joins tokens back into a space-separated string (for debugging or keyword counting).
    """
    return " ".join(tokens)
