"""Tests for translation chunking and Unicode token helpers."""
import unittest

from translation_text_utils import (
    emoji_token_end,
    is_suspicious_translation,
    split_for_mymemory,
    split_for_yandex,
)


class TranslationTextUtilsTests(unittest.TestCase):
    def test_mymemory_chunks_respect_utf8_byte_limit(self):
        text = "Привет мир! " * 20
        chunks = split_for_mymemory(text, max_bytes=24)

        self.assertTrue(chunks)
        self.assertTrue(all(len(chunk.encode("utf-8")) <= 24 for chunk in chunks))
        self.assertEqual(" ".join(chunks), " ".join(text.split()))

    def test_mymemory_splits_a_single_long_unicode_word(self):
        chunks = split_for_mymemory("ёжик", max_bytes=4)

        self.assertEqual("".join(chunks), "ёжик")
        self.assertTrue(all(len(chunk.encode("utf-8")) <= 4 for chunk in chunks))

    def test_yandex_chunks_respect_utf16_units_without_splitting_surrogates(self):
        chunks = split_for_yandex("A😀B", max_units=2)

        self.assertEqual(chunks, ["A", "😀", "B"])
        self.assertEqual("".join(chunks), "A😀B")
        self.assertTrue(
            all(sum(len(char.encode("utf-16-le")) // 2 for char in chunk) <= 2
                for chunk in chunks)
        )

    def test_emoji_token_end_handles_common_emoji_clusters(self):
        self.assertEqual(emoji_token_end("😀hello", 0), 1)
        self.assertEqual(emoji_token_end("❤️hello", 0), 2)
        self.assertEqual(emoji_token_end("🇳🇱!", 0), 2)
        self.assertEqual(emoji_token_end("1️⃣!", 0), 3)
        self.assertEqual(emoji_token_end("👨‍👩‍👧‍👦!", 0), 7)

    def test_emoji_token_end_rejects_non_emoji(self):
        self.assertIsNone(emoji_token_end("hello", 0))
        self.assertIsNone(emoji_token_end("a😀", 0))

    def test_suspicious_translation_only_blocks_known_bad_pair(self):
        self.assertTrue(is_suspicious_translation("pretty!", "achtung.", "en", "de"))
        self.assertFalse(is_suspicious_translation("pretty", "schön", "en", "de"))
        self.assertFalse(is_suspicious_translation("pretty", "achtung", "en", "fr"))


if __name__ == "__main__":
    unittest.main()
