"""Tests for glossary replacement and restoration."""
import unittest

from glossary_utils import apply_glossary, restore_glossary


class GlossaryUtilsTests(unittest.TestCase):
    def setUp(self):
        self.glossary = {
            "123": [
                {"source_language": "en", "target_language": "ru", "term": "New York", "translation": "Нью-Йорк"},
                {"source_language": "en", "target_language": "ru", "term": "York", "translation": "Йорк"},
                {"source_language": "en", "target_language": "de", "term": "New York", "translation": "New York"},
            ]
        }

    def test_longest_matching_term_is_replaced_first(self):
        result, replacements = apply_glossary("I visited New York", 123, "en", "ru", self.glossary)
        self.assertEqual(result, "I visited ZXQPLGLOSSARY0000QXZ")
        self.assertEqual(replacements, {"ZXQPLGLOSSARY0000QXZ": "Нью-Йорк"})

    def test_matching_is_case_insensitive(self):
        result, replacements = apply_glossary("new york is great", "123", "en", "ru", self.glossary)
        self.assertIn("ZXQPLGLOSSARY0000QXZ", result)
        self.assertEqual(replacements["ZXQPLGLOSSARY0000QXZ"], "Нью-Йорк")

    def test_word_boundaries_prevent_partial_matches(self):
        result, replacements = apply_glossary("Yorkshire is not York", "123", "en", "ru", self.glossary)
        self.assertEqual(result, "Yorkshire is not ZXQPLGLOSSARY0000QXZ")
        self.assertEqual(replacements["ZXQPLGLOSSARY0000QXZ"], "Йорк")

    def test_other_language_pair_is_ignored(self):
        result, replacements = apply_glossary("New York", "123", "en", "fr", self.glossary)
        self.assertEqual(result, "New York")
        self.assertEqual(replacements, {})

    def test_restore_replaces_tokens_case_insensitively(self):
        restored = restore_glossary("Visit zxqplglossary0000qxz!", {"ZXQPLGLOSSARY0000QXZ": "Нью-Йорк"})
        self.assertEqual(restored, "Visit Нью-Йорк!")


if __name__ == "__main__":
    unittest.main()
