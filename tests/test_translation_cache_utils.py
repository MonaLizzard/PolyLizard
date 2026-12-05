"""Tests for translation cache key and expiry helpers."""
import unittest

from translation_cache_utils import get_cached_translation, make_translation_cache_key


class TranslationCacheUtilsTests(unittest.TestCase):
    def test_cache_key_is_stable_and_depends_on_all_inputs(self):
        first = make_translation_cache_key("Привет", "ru", "en")
        self.assertEqual(first, make_translation_cache_key("Привет", "ru", "en"))
        self.assertNotEqual(first, make_translation_cache_key("Привет!", "ru", "en"))
        self.assertNotEqual(first, make_translation_cache_key("Привет", "ru", "de"))
        self.assertEqual(len(first), 64)

    def test_fresh_entry_is_returned(self):
        cache = {"key": {"translation": "Hello", "created_at": 100}}
        self.assertEqual(get_cached_translation(cache, "key", 110, 30), "Hello")
        self.assertIn("key", cache)

    def test_expired_entry_is_removed(self):
        cache = {"key": {"translation": "Hello", "created_at": 100}}
        self.assertIsNone(get_cached_translation(cache, "key", 130, 30))
        self.assertNotIn("key", cache)

    def test_future_dated_entry_is_removed(self):
        cache = {"key": {"translation": "Hello", "created_at": 120}}
        self.assertIsNone(get_cached_translation(cache, "key", 110, 30))
        self.assertNotIn("key", cache)

    def test_missing_entry_returns_none(self):
        cache = {}
        self.assertIsNone(get_cached_translation(cache, "missing", 110, 30))


if __name__ == "__main__":
    unittest.main()
