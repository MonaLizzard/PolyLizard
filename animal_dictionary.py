"""Local multilingual animal-name dictionary for PolyLizard.

The data lives in animal_dictionary.json so it can grow independently of bot.py.
Matching is exact after Unicode and whitespace normalization.
"""
import json
import re
import unicodedata
from pathlib import Path

_DICTIONARY_PATH = Path(__file__).resolve().with_name("animal_dictionary.json")
_ANIMALS = None


def _normalize(value):
    value = unicodedata.normalize("NFKC", str(value or "")).casefold()
    value = value.replace("ё", "е")
    value = re.sub(r"[_’']", " ", value)
    value = re.sub(r"[^\\w -]+", " ", value, flags=re.UNICODE)
    return re.sub(r"\\s+", " ", value).strip()


def _load_animals():
    global _ANIMALS
    if _ANIMALS is not None:
        return _ANIMALS
    try:
        with _DICTIONARY_PATH.open("r", encoding="utf-8") as file:
            data = json.load(file)
        _ANIMALS = data if isinstance(data, list) else []
    except (OSError, json.JSONDecodeError):
        _ANIMALS = []
    return _ANIMALS


def find_animal(name):
    """Return a dictionary record only when the complete name matches."""
    normalized = _normalize(name)
    if not normalized:
        return None

    for animal in _load_animals():
        names = animal.get("names", {})
        if not isinstance(names, dict):
            continue
        for language_names in names.values():
            if not isinstance(language_names, list):
                continue
            if any(_normalize(alias) == normalized for alias in language_names):
                return animal
        scientific_name = animal.get("scientific_name")
        if scientific_name and _normalize(scientific_name) == normalized:
            return animal
    return None


def animal_dictionary_stats():
    """Return a small status summary for diagnostics and future admin commands."""
    animals = _load_animals()
    groups = sorted({
        item.get("group", "other")
        for item in animals
        if isinstance(item, dict)
    })
    return {"animals": len(animals), "groups": groups}
