"""Pure normalization and filtering helpers for entity image queries."""
import re
import unicodedata


def normalize_place_name(value):
    value = unicodedata.normalize("NFKC", value).casefold()
    value = value.replace("’", "'")
    return re.sub(r"\s+", " ", value).strip(" \t\r\n.,!?;:()[]{}«»'“”")


IMAGE_QUERY_DENYLIST = {
    # People, music groups and generic non-image topics that can collide
    # with place, food or taxonomy search results.
    "тарантино",
    "квентин тарантино",
    "quentin tarantino",
    "баста",
    "basta",
    "miyagi",
    "мияги",
    "kidd",
    "киш",
    "король и шут",
    "king and the jester",
    "банк",
    "банки",
    "bank",
    # Fairy-tale characters are not animals or image-search entities.
    "гном",
    "gnome",
    "белоснежка",
    "snow white",
}


def is_denied_image_query(text):
    normalized = unicodedata.normalize("NFKC", str(text or "")).casefold()
    normalized = re.sub(r"[^\w]+", " ", normalized, flags=re.UNICODE)
    normalized = re.sub(r"\s+", " ", normalized).strip()
    return normalized in IMAGE_QUERY_DENYLIST


NON_TARGET_OBJECT_PATTERNS = (
    r"\bсифон\w*",
    r"\bsiphon\w*",
    r"\bкран\w*",
    r"\btap\b",
    r"\bfaucet\w*",
    r"\bраковин\w*",
    r"\bsink\b",
    r"\bтруб\w*",
    r"\bpipe\w*",
)


def contains_non_target_object(text):
    """Reject messages mentioning household objects, even if another word looks like food."""
    return any(
        re.search(pattern, str(text or ""), flags=re.IGNORECASE | re.UNICODE)
        for pattern in NON_TARGET_OBJECT_PATTERNS
    )
