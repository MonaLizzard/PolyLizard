"""Tests for Discord-safe translation pipeline."""
import unittest

from translation_pipeline import translate_message
from translation_text_utils import build_translation_embed_pages


class TranslationPipelineTests(unittest.IsolatedAsyncioTestCase):
    async def asyncSetUp(self):
        self.calls = []

        async def fake_translate(text, target, source, guild_id):
            self.calls.append((text, target, source, guild_id))
            return text.upper(), source

        self.translate = fake_translate

    async def test_translations_are_grouped_into_language_color_embeds(self):
        pages = build_translation_embed_pages(
            [("de", "Hallo"), ("fr", "Bonjour")],
            {"de": "Deutsch", "fr": "Français"},
            {"de": "🇩🇪", "fr": "🇫🇷"},
            {"de": 0x123456, "fr": 0x654321},
        )
        self.assertEqual(len(pages), 1)
        self.assertEqual(len(pages[0]), 1)
        self.assertIsNone(pages[0][0]["title"])
        self.assertEqual(pages[0][0]["description"], "🇩🇪 Hallo  │  🇫🇷 Bonjour")
        self.assertFalse(any(name in pages[0][0]["description"] for name in ("Deutsch", "Français")))
        self.assertEqual(pages[0][0]["color"], 0x5865F2)

    async def test_long_translations_split_and_respect_embed_page_limits(self):
        pages = build_translation_embed_pages(
            [("en", "word " * 2200), ("ru", "Привет")],
            {"en": "English", "ru": "Русский"},
            {"en": "🇬🇧", "ru": "🇷🇺"},
            {"en": 1, "ru": 2},
            max_description=500,
            max_embeds=2,
            max_total_chars=1100,
        )
        self.assertGreater(len(pages), 1)
        for page in pages:
            self.assertEqual(len(page), 1)
            self.assertLessEqual(len(page[0]["description"]), 500)

    async def test_translations_are_paired_with_a_compact_separator(self):
        pages = build_translation_embed_pages(
            [("de", "Hallo"), ("fr", "Bonjour"), ("it", "Ciao")],
            {"de": "Deutsch", "fr": "Français", "it": "Italiano"},
            {"de": "🇩🇪", "fr": "🇫🇷", "it": "🇮🇹"},
            {"de": 1, "fr": 2, "it": 3},
        )
        self.assertEqual(
            pages[0][0]["description"],
            "🇩🇪 Hallo  │  🇫🇷 Bonjour\n🇮🇹 Ciao",
        )

    async def test_plain_text_is_translated_and_source_preserved(self):
        translated, source = await translate_message("hello world", "ru", "en", self.translate, 42)
        self.assertEqual(translated, "HELLO WORLD")
        self.assertEqual(source, "en")
        self.assertEqual(self.calls, [("hello world", "ru", "en", 42)])

    async def test_mentions_and_custom_emoji_are_preserved_exactly(self):
        text = "hello <@123456789012345678> <a:dance:123456789012345678> world"
        translated, _ = await translate_message(text, "de", "en", self.translate)
        self.assertEqual(
            translated,
            "HELLO <@123456789012345678> <a:dance:123456789012345678> WORLD",
        )

    async def test_unicode_emoji_clusters_are_preserved(self):
        text = "hello 👨‍👩‍👧‍👦 🇳🇱 world"
        translated, _ = await translate_message(text, "ru", "en", self.translate)
        self.assertEqual(translated, "HELLO 👨‍👩‍👧‍👦 🇳🇱 WORLD")

    async def test_role_and_channel_mentions_are_preserved(self):
        text = "ask <@&123456789012345678> in <#123456789012345678>"
        translated, _ = await translate_message(text, "fr", "en", self.translate)
        self.assertEqual(translated, "ASK <@&123456789012345678> IN <#123456789012345678>")

    async def test_non_alphabetic_content_is_not_sent_to_translator(self):
        text = "12345 😀 !!!"
        translated, _ = await translate_message(text, "ru", "en", self.translate)
        self.assertEqual(translated, text)
        self.assertEqual(self.calls, [])


if __name__ == "__main__":
    unittest.main()
