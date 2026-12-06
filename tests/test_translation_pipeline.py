"""Tests for Discord-safe translation pipeline."""
import unittest

from translation_pipeline import translate_message
from translation_text_utils import format_discord_subtext_line


class TranslationPipelineTests(unittest.IsolatedAsyncioTestCase):
    async def asyncSetUp(self):
        self.calls = []

        async def fake_translate(text, target, source, guild_id):
            self.calls.append((text, target, source, guild_id))
            return text.upper(), source

        self.translate = fake_translate

    async def test_translation_lines_use_small_text_but_blank_lines_stay_blank(self):
        self.assertEqual(format_discord_subtext_line("🇩🇪 Hallo"), "-# 🇩🇪 Hallo")
        self.assertEqual(format_discord_subtext_line(""), "")
        self.assertEqual(format_discord_subtext_line("   "), "")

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
