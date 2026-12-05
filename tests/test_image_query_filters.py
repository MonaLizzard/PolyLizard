"""Tests for image-query normalization and safety filters."""
import unittest

from image_query_filters import (
    contains_non_target_object,
    is_denied_image_query,
    normalize_place_name,
)


class ImageQueryFilterTests(unittest.TestCase):
    def test_normalize_place_name(self):
        self.assertEqual(normalize_place_name("  Ａｍｓｔｅｒｄａｍ!! "), "amsterdam")
        self.assertEqual(normalize_place_name("King’s  Road"), "king's road")

    def test_denies_known_people_music_and_generic_topics(self):
        for query in ("Miyagi", "Квентин Тарантино", "BANK", "Король и Шут"):
            with self.subTest(query=query):
                self.assertTrue(is_denied_image_query(query))

    def test_allows_unlisted_animal_and_place_queries(self):
        self.assertFalse(is_denied_image_query("Амстердам"))
        self.assertFalse(is_denied_image_query("аксолотль"))

    def test_detects_household_objects(self):
        for query in ("сломался сифон", "kitchen faucet", "водопроводный кран"):
            with self.subTest(query=query):
                self.assertTrue(contains_non_target_object(query))

    def test_does_not_reject_unrelated_words(self):
        self.assertFalse(contains_non_target_object("суп из тыквы"))
        self.assertFalse(contains_non_target_object("Amsterdam"))

if __name__ == "__main__":
    unittest.main()
