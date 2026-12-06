"""Tests for multilingual welcome message translation."""
import unittest

from welcome_utils import (
    WELCOME_LANGUAGE_ORDER,
    add_subtext_markers,
    build_welcome_message_chunks,
    build_welcome_translations,
)


class WelcomeTranslationsTests(unittest.IsolatedAsyncioTestCase):
    async def test_translates_into_all_eight_languages_in_stable_order(self):
        calls = []

        async def fake_translate(text, target, source, guild_id):
            calls.append((text, target, source, guild_id))
            return f"{target}:{text}", source

        results = await build_welcome_translations(
            "Welcome <@123456789012345678>!", "en", fake_translate, guild_id=42
        )

        self.assertEqual([language for language, _ in results], list(WELCOME_LANGUAGE_ORDER))
        self.assertEqual(len(results), 8)
        self.assertEqual(results[-1], ("en", "Welcome <@123456789012345678>!"))
        self.assertEqual(len(calls), 7)
        self.assertTrue(all(call[2:] == ("en", 42) for call in calls))

    async def test_failed_language_does_not_block_other_translations(self):
        async def fake_translate(text, target, source, guild_id):
            if target == "de":
                raise RuntimeError("provider unavailable")
            return f"{target}:{text}", source

        results = await build_welcome_translations("Hello", "en", fake_translate)
        translated = dict(results)

        self.assertIsNone(translated["de"])
        self.assertEqual(translated["en"], "Hello")
        self.assertEqual(translated["fr"], "fr:Hello")


    def test_subtext_markers_are_not_added_to_blank_lines(self):
        formatted = add_subtext_markers("Заголовок\n\nТекст\n   \nСсылка")
        self.assertEqual(formatted, "-# Заголовок\n\n-# Текст\n\n-# Ссылка")

    def test_long_welcome_translations_are_split_into_discord_safe_messages(self):
        original = "Привет мир! " * 900
        chunks = build_welcome_message_chunks(
            [("🇷🇺 Русский", original), ("🇬🇧 English", "Hello!")],
            max_chars=1800,
        )

        self.assertGreater(len(chunks), 1)
        self.assertTrue(all(len(chunk) <= 1800 for chunk in chunks))
        combined = "\n".join(chunks)
        self.assertIn("🇷🇺 Русский:", combined)
        self.assertIn("🇬🇧 English:", combined)
        self.assertIn("Привет мир!", combined)
        self.assertIn("Hello!", combined)


if __name__ == "__main__":
    unittest.main()
