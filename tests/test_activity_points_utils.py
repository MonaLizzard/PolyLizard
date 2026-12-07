"""Tests for community activity point qualification and awards."""
import unittest
from types import SimpleNamespace

from activity_points_utils import (
    award_activity_points,
    catnip_plant_emojis,
    qualifies_for_activity_points,
)


class ActivityPointsTests(unittest.TestCase):
    def test_photo_attachment_qualifies(self):
        attachment = SimpleNamespace(content_type="image/jpeg", filename="photo.jpg")
        self.assertTrue(qualifies_for_activity_points("", [attachment]))

    def test_video_attachment_qualifies_by_mime_type(self):
        attachment = SimpleNamespace(content_type="video/mp4", filename="clip.bin")
        self.assertTrue(qualifies_for_activity_points("", [attachment]))

    def test_video_attachment_qualifies_by_extension(self):
        attachment = SimpleNamespace(content_type=None, filename="clip.webm")
        self.assertTrue(qualifies_for_activity_points("", [attachment]))

    def test_youtube_links_qualify(self):
        for url in (
            "https://youtube.com/watch?v=123",
            "https://www.youtube.com/shorts/123",
            "https://youtu.be/123",
        ):
            with self.subTest(url=url):
                self.assertTrue(qualifies_for_activity_points(url, []))

    def test_facebook_links_qualify(self):
        for url in (
            "https://facebook.com/watch/123",
            "https://www.facebook.com/user/posts/123",
            "https://fb.watch/abc",
        ):
            with self.subTest(url=url):
                self.assertTrue(qualifies_for_activity_points(url, []))

    def test_unrelated_links_and_plain_text_do_not_qualify(self):
        self.assertFalse(qualifies_for_activity_points("Привет!", []))
        self.assertFalse(qualifies_for_activity_points("https://example.com", []))
        self.assertFalse(
            qualifies_for_activity_points("https://youtube.com.evil.example/video", [])
        )

    def test_one_point_is_awarded_only_once_per_message(self):
        data = {}
        self.assertEqual(award_activity_points(data, 10, 20, 30), 1)
        self.assertEqual(award_activity_points(data, 10, 20, 30), 0)
        self.assertEqual(data["points"]["10"]["20"], 1)
        self.assertEqual(len(data["history"]), 1)
        self.assertEqual(data["history"][0]["reason"], "activity")

    def test_award_records_reason_and_channel(self):
        data = {}
        award_activity_points(data, 10, 20, 30, points=5, reason="gecko_hunt", source_channel_id=40)
        entry = data["history"][0]
        self.assertEqual(entry["points"], 5)
        self.assertEqual(entry["reason"], "gecko_hunt")
        self.assertEqual(entry["source_channel_id"], "40")
        self.assertEqual(entry["reference_id"], "30")
        self.assertGreater(entry["timestamp"], 0)

    def test_catnip_plant_indicator_scales_with_balance(self):
        self.assertEqual(catnip_plant_emojis(0), "")
        self.assertEqual(catnip_plant_emojis(1), "🪴")
        self.assertEqual(catnip_plant_emojis(2), "🪴" * 2)
        self.assertEqual(catnip_plant_emojis(10), "🪴" * 10)
        self.assertEqual(catnip_plant_emojis(25), "🪴" * 25)
        self.assertEqual(catnip_plant_emojis(100), "🪴" * 100)

    def test_points_are_separate_per_guild_and_user(self):
        data = {}
        award_activity_points(data, 10, 20, 30)
        award_activity_points(data, 10, 21, 31)
        award_activity_points(data, 11, 20, 32)
        self.assertEqual(data["points"]["10"]["20"], 1)
        self.assertEqual(data["points"]["10"]["21"], 1)
        self.assertEqual(data["points"]["11"]["20"], 1)


if __name__ == "__main__":
    unittest.main()
