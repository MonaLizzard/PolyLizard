"""Tests for community activity point qualification and awards."""
import unittest
from types import SimpleNamespace

from activity_points_utils import (
    award_activity_points,
    catnip_plant_emojis,
    qualifies_for_activity_points,
    qualifies_for_video_channel,
    get_daily_task_matches,
    claim_daily_task,
)


class ActivityPointsTests(unittest.TestCase):
    def test_viral_video_channel_accepts_video_attachment(self):
        attachment = SimpleNamespace(content_type="video/mp4", filename="clip.mp4")
        self.assertTrue(qualifies_for_video_channel("", [attachment]))

    def test_viral_video_channel_accepts_youtube_link(self):
        self.assertTrue(qualifies_for_video_channel("https://youtu.be/example", []))

    def test_viral_video_channel_rejects_photo_only(self):
        attachment = SimpleNamespace(content_type="image/png", filename="photo.png")
        self.assertFalse(qualifies_for_video_channel("", [attachment]))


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

    def test_daily_tasks_detect_photo_video_and_social_link(self):
        photo = SimpleNamespace(content_type="image/jpeg", filename="photo.jpg")
        video = SimpleNamespace(content_type="video/mp4", filename="clip.mp4")
        self.assertEqual(get_daily_task_matches("", [photo]), {"photo"})
        self.assertEqual(get_daily_task_matches("", [video]), {"video"})
        self.assertEqual(get_daily_task_matches("https://youtu.be/abc", []), {"social_link"})
        self.assertEqual(get_daily_task_matches("https://facebook.com/post", [photo, video]), {"photo", "video", "social_link"})

    def test_daily_task_reward_is_once_per_day_and_task(self):
        data = {}
        self.assertEqual(claim_daily_task(data, 10, 20, "photo", "2026-12-07", 30), 2)
        self.assertEqual(claim_daily_task(data, 10, 20, "photo", "2026-12-07", 30), 0)
        self.assertEqual(claim_daily_task(data, 10, 20, "photo", "2026-12-08", 30), 2)
        self.assertEqual(data["points"]["10"]["20"], 4)
        self.assertEqual(len(data["history"]), 2)

    def test_daily_tasks_are_separate_for_each_user(self):
        data = {}
        self.assertEqual(claim_daily_task(data, 10, 20, "video", "2026-12-07"), 3)
        self.assertEqual(claim_daily_task(data, 10, 21, "video", "2026-12-07"), 3)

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
