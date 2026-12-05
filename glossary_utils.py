"""Per-server terminology glossary helpers."""
import re


def apply_glossary(text, guild_id, source, target, glossary):
    """Replace known terms with stable placeholders before machine translation."""
    replacements = {}
    entries = glossary.get(str(guild_id), [])
    matching_entries = [
        item for item in entries
        if item["source_language"] == source
        and item["target_language"] == target
    ]
    matching_entries.sort(key=lambda item: len(item["term"]), reverse=True)

    for entry in matching_entries:
        pattern = re.compile(
            rf"(?<!\w){re.escape(entry['term'])}(?!\w)",
            re.IGNORECASE,
        )
        if not pattern.search(text):
            continue
        token = f"ZXQPLGLOSSARY{len(replacements):04d}QXZ"
        text, count = pattern.subn(lambda _match: token, text)
        if count:
            replacements[token] = entry["translation"]
    return text, replacements


def restore_glossary(text, replacements):
    for token, translated_term in replacements.items():
        text = re.sub(
            re.escape(token),
            lambda _match: translated_term,
            text,
            flags=re.IGNORECASE,
        )
    return text
