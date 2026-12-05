"""Helpers for translation cache keys and expiry handling."""
import hashlib
import json


def make_translation_cache_key(text, source, target):
    """Hash the input so original Discord messages are not stored in the cache key."""
    value = json.dumps(
        [source, target, text],
        ensure_ascii=False,
        separators=(",", ":"),
    )
    return hashlib.sha256(value.encode("utf-8")).hexdigest()


def get_cached_translation(cache, key, now, ttl):
    """Return a fresh cached value, deleting it when expired or future-dated."""
    item = cache.get(key)
    if not item:
        return None

    age = now - item["created_at"]
    if age < 0 or age >= ttl:
        cache.pop(key, None)
        return None

    return item["translation"]
