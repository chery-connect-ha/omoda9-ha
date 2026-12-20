"""Translate free-text entity states that do not use Home Assistant state translations."""
from __future__ import annotations

import json
from functools import lru_cache
from pathlib import Path


@lru_cache(maxsize=8)
def _messages(language: str) -> dict[str, str]:
    path = Path(__file__).with_name("status_messages") / f"{language}.json"
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except FileNotFoundError:
        return {}


def translate_status(value, language: str | None):
    """Translate known Italian phrases, using English unless Italian or Polish."""
    if not isinstance(value, str) or not language:
        return value
    lang = language.split("-", 1)[0].split("_", 1)[0].lower()
    if lang == "it":
        return value
    messages = _messages("pl" if lang == "pl" else "en")
    for source in sorted(messages, key=len, reverse=True):
        if len(source) <= 3:
            if value == source:
                value = messages[source]
        else:
            value = value.replace(source, messages[source])
    return value
