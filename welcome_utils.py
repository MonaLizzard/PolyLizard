"""Helpers for translating customizable member welcome messages."""
import asyncio


WELCOME_LANGUAGE_ORDER = ("de", "fr", "it", "nl", "ru", "es", "pt", "en")


async def build_welcome_translations(text, source, translator, guild_id=None):
    """Translate a welcome template into every supported language in stable order.

    The translator callback receives (text, target, source, guild_id).
    A failed target is returned with None so other languages can still be sent.
    """
    async def translate_target(target):
        if target == source:
            return target, text
        try:
            translated, _ = await translator(text, target, source, guild_id)
            return target, translated
        except Exception:
            return target, None

    return await asyncio.gather(
        *(translate_target(target) for target in WELCOME_LANGUAGE_ORDER)
    )

def add_subtext_markers(text):
    """Prefix non-empty lines with Discord subtext syntax, leaving blank lines untouched."""
    return "\n".join(
        f"-# {line}" if line.strip() else ""
        for line in str(text).splitlines()
    )


def build_welcome_message_chunks(translations, max_chars=1800):
    """Format long multilingual welcome translations into Discord-safe messages."""
    if max_chars < 100:
        raise ValueError("max_chars must be at least 100")

    blocks = []
    for label, translated in translations:
        remaining = str(translated or "").strip()
        if not remaining:
            continue

        heading = f"{label}:\n"
        continuation_heading = f"{label} (продолжение):\n"
        while remaining:
            current_heading = heading if heading else continuation_heading
            available = max_chars - len(current_heading)
            if available <= 0:
                raise ValueError("max_chars is too small for the language heading")

            if len(remaining) <= available:
                piece = remaining
                remaining = ""
            else:
                split_at = remaining.rfind(" ", 0, available + 1)
                if split_at <= 0:
                    split_at = available
                piece = remaining[:split_at].rstrip()
                remaining = remaining[split_at:].lstrip()

            blocks.append(current_heading + piece)
            heading = ""

    messages = []
    current = ""
    for block in blocks:
        candidate = f"{current}\n\n{block}" if current else block
        if len(candidate) <= max_chars:
            current = candidate
        else:
            if current:
                messages.append(current)
            current = block

    if current:
        messages.append(current)
    return messages

