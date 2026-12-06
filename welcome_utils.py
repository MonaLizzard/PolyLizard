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
