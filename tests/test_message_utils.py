"""Tests for Discord message utility helpers."""
import unittest

from message_utils import (
    is_emoji_only,
    is_single_link,
    protect_discord_markup,
    restore_discord_markup,
)


class MessageUtilsTests(unittest.TestCase):
    def test_protect_and_restore_mentions_and_custom_emoji(self):
        original = "Привет <@123456789012345678> <:wave:234567890123456789>"
        protected, tokens = protect_discord_markup(original)

        self.assertNotIn("<@123456789012345678>", protected)
        self.assertNotIn("<:wave:234567890123456789>", protected)
        self.assertEqual(restore_discord_markup(protected, tokens), original)
        self.assertEqual(len(tokens), 2)

    def test_emoji_only_accepts_unicode_and_custom_emoji(self):
        self.assertTrue(is_emoji_only("😀 ❤️"))
        self.assertTrue(is_emoji_only("<:wave:234567890123456789>"))
        self.assertTrue(is_emoji_only(""))

    def test_emoji_only_rejects_regular_text(self):
        self.assertFalse(is_emoji_only("hello 😀"))
        self.assertFalse(is_emoji_only("123"))

    def test_single_link_accepts_url_and_markdown_link(self):
        self.assertTrue(is_single_link("https://example.com/path"))
        self.assertTrue(is_single_link("<https://example.com>"))
        self.assertTrue(is_single_link("[site](https://example.com)"))
        self.assertTrue(is_single_link("example.com"))

    def test_single_link_rejects_extra_text_and_empty_input(self):
        self.assertFalse(is_single_link("Visit https://example.com"))
        self.assertFalse(is_single_link(""))
        self.assertFalse(is_single_link("not a link"))


if __name__ == "__main__":
    unittest.main()
