"""Pure text chunking and Unicode token helpers used by translation."""
import re
import unicodedata


def split_for_mymemory(text, max_bytes=450):
    """Split text into pieces below MyMemory's 500-byte request limit."""
    words = text.split()
    chunks = []
    current = ""

    for word in words:
        candidate = f"{current} {word}".strip()
        if len(candidate.encode("utf-8")) <= max_bytes:
            current = candidate
            continue

        if current:
            chunks.append(current)
            current = ""

        # Handle a single unusually long word.
        while len(word.encode("utf-8")) > max_bytes:
            piece = ""
            for character in word:
                if len((piece + character).encode("utf-8")) > max_bytes:
                    break
                piece += character
            if not piece:
                break
            chunks.append(piece)
            word = word[len(piece):]

        current = word

    if current:
        chunks.append(current)

    return chunks


def split_for_yandex(text, max_units=5000):
    """Split text into chunks of at most 5000 UTF-16 code units."""
    chunks = []
    current = ""
    units = 0
    for character in text:
        character_units = len(character.encode("utf-16-le")) // 2
        if current and units + character_units > max_units:
            chunks.append(current)
            current = ""
            units = 0
        current += character
        units += character_units
    if current:
        chunks.append(current)
    return chunks


def is_suspicious_translation(original, translated, source, target):
    """Reject a known incorrect provider result without blocking normal translations."""
    if source == "en" and target == "de":
        source_text = re.sub(r"[.!?\s]+$", "", original).strip().casefold()
        translated_text = re.sub(r"[.!?\s]+$", "", translated).strip().casefold()
        return source_text == "pretty" and translated_text == "achtung"
    return False


def emoji_token_end(text, start):
    """Return the end of one Unicode emoji cluster, or None if no emoji starts here."""
    char = text[start]
    code = ord(char)

    # Keycap sequences: 1️⃣, #️⃣, and *️⃣.
    if char in "0123456789#*":
        pos = start + 1
        if pos < len(text) and text[pos] == "\ufe0f":
            pos += 1
        if pos < len(text) and text[pos] == "\u20e3":
            return pos + 1
        return None

    # Regional-indicator flags are made from pairs of code points.
    if 0x1F1E6 <= code <= 0x1F1FF:
        if start + 1 < len(text) and 0x1F1E6 <= ord(text[start + 1]) <= 0x1F1FF:
            return start + 2
        return start + 1

    if unicodedata.category(char) != "So":
        return None

    pos = start + 1

    def consume_extensions(index):
        while index < len(text):
            value = ord(text[index])
            category = unicodedata.category(text[index])
            if value in (0xFE0E, 0xFE0F, 0x20E3) or category in {"Mn", "Me"}:
                index += 1
            elif 0x1F3FB <= value <= 0x1F3FF:
                index += 1
            elif 0xE0020 <= value <= 0xE007F:
                index += 1
            else:
                break
        return index

    pos = consume_extensions(pos)

    # Keep compound emoji (family, professions, rainbow flag, etc.) as one token.
    while pos < len(text) and ord(text[pos]) == 0x200D:
        if pos + 1 >= len(text):
            break
        next_char = text[pos + 1]
        if unicodedata.category(next_char) != "So":
            break
        pos = consume_extensions(pos + 2)

    return pos



def _split_embed_description(text, max_chars):
    """Split text into pieces that fit in a Discord embed description."""
    remaining = str(text).strip()
    if not remaining:
        return []
    chunks = []
    while len(remaining) > max_chars:
        split_at = remaining.rfind("\n", 0, max_chars + 1)
        if split_at < max_chars // 2:
            split_at = remaining.rfind(" ", 0, max_chars + 1)
        if split_at <= 0:
            split_at = max_chars
        chunk = remaining[:split_at].rstrip()
        if not chunk:
            split_at = max_chars
            chunk = remaining[:split_at]
        chunks.append(chunk)
        remaining = remaining[split_at:].lstrip()
    if remaining:
        chunks.append(remaining)
    return chunks


def build_translation_embed_pages(
    results,
    language_names,
    language_flags,
    language_colors,
    *,
    max_description=3500,
    max_embeds=10,
    max_total_chars=5500,
):
    """Build color-coded translation embed pages within Discord's message limits."""
    entries = []
    for language, translated in results:
        if not translated:
            continue
        pieces = _split_embed_description(translated, max_description)
        for index, piece in enumerate(pieces):
            title = (
                f"{language_flags.get(language, '🌐')} "
                f"{language_names.get(language, language)}"
            )
            if index:
                title += " (продолжение)"
            entries.append({
                "title": title[:256],
                "description": piece,
                "color": int(language_colors.get(language, 0x5865F2)),
            })

    pages = []
    current_page = []
    current_chars = 0
    for entry in entries:
        entry_chars = len(entry["title"]) + len(entry["description"])
        if current_page and (
            len(current_page) >= max_embeds
            or current_chars + entry_chars > max_total_chars
        ):
            pages.append(current_page)
            current_page = []
            current_chars = 0
        current_page.append(entry)
        current_chars += entry_chars
    if current_page:
        pages.append(current_page)
    return pages
