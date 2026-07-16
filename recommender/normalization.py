"""Text normalization helpers."""

from __future__ import annotations

import re

from recommender.config import ALLERGEN_ALIASES, FOOD_ALIASES


def normalize_text(value: object) -> str:
    """Normalize free text to a simple matching token."""

    text = "" if value is None else str(value)
    text = text.strip().lower().replace("_", " ")
    text = re.sub(r"\s+", " ", text)
    text = FOOD_ALIASES.get(text, text)
    return text


def normalize_allergen(value: object) -> str:
    """Normalize allergen labels to dataset labels."""

    text = normalize_text(value)
    return ALLERGEN_ALIASES.get(text, text.replace(" ", "_"))


def split_pipe(value: object) -> list[str]:
    """Split a pipe-delimited field into normalized values."""

    if value is None:
        return []
    text = str(value)
    if not text or text.lower() == "nan":
        return []
    return [normalize_text(part) for part in text.split("|") if normalize_text(part)]


def parse_csv_terms(value: str) -> set[str]:
    """Parse comma-separated user terms."""

    if not value:
        return set()
    return {normalize_text(part) for part in value.split(",") if normalize_text(part)}

