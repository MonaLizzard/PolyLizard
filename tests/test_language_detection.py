"""Regression tests for PolyLizard's source-language fallbacks."""
import logging
import unittest
from unittest.mock import patch

from language_detection import detect_source_language


class LanguageDetectionTests(unittest.TestCase):
    def setUp(self):
        self.logger = logging.getLogger("test_language_detection")
        self.supported = {"de", "en", "it", "ru", "fr", "nl", "es", "pt"}

    @patch("language_detection.detect_langs", return_value=[])
    def test_exact_italian_short_word(self, _detect_langs):
        source, candidates = detect_source_language("Nipote!!!", self.supported, self.logger)
        self.assertEqual(source, "it")
        self.assertEqual(candidates, [])

    @patch("language_detection.detect_langs", return_value=[])
    def test_exact_german_short_word(self, _detect_langs):
        source, _ = detect_source_language("Danke ❤️", self.supported, self.logger)
        self.assertEqual(source, "de")

    @patch("language_detection.detect_langs", return_value=[])
    def test_cyrillic_text_defaults_to_russian(self, _detect_langs):
        source, _ = detect_source_language("Привет, мир!", self.supported, self.logger)
        self.assertEqual(source, "ru")

    @patch("language_detection.detect_langs", return_value=[])
    def test_short_known_english_phrase(self, _detect_langs):
        source, _ = detect_source_language("Mad cat", self.supported, self.logger)
        self.assertEqual(source, "en")

    @patch("language_detection.detect_langs", return_value=[])
    def test_custom_discord_emoji_is_removed_from_detection_copy(self, detect_mock):
        source, _ = detect_source_language(
            "Привет <:wave:234567890123456789>",
            self.supported,
            self.logger,
        )
        self.assertEqual(source, "ru")
        self.assertEqual(detect_mock.call_args.args[0], "Привет")


if __name__ == "__main__":
    unittest.main()
