"""Deterministic source code normalization."""

from __future__ import annotations

from src.vocabulary import SUPPORTED_LANGUAGES

__all__ = ["normalize_source"]


def normalize_source(source_code: str, language: str) -> str:
    """Normalize the byte order mark, non-breaking spaces and line endings (nothing else is changed)."""
    lang = language.strip().lower()
    if lang not in SUPPORTED_LANGUAGES:
        raise ValueError(
            f"Unsupported language: {language!r}. Expected one of {sorted(SUPPORTED_LANGUAGES)}."
        )

    text = source_code.lstrip("\ufeff")
    text = text.replace("\xa0", " ")
    return text.replace("\r\n", "\n").replace("\r", "\n")
