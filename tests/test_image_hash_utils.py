"""Tests for perceptual image fingerprinting and duplicate checks."""
import io
import logging
import unittest

from PIL import Image

from image_hash_utils import get_perceptual_image_hash, is_duplicate_perceptual_hash


def make_gradient_image(size=(32, 32)):
    image = Image.new("RGB", size)
    pixels = []
    width, height = size
    for y in range(height):
        for x in range(width):
            value = int((x / max(1, width - 1)) * 255)
            pixels.append((value, value, value))
    image.putdata(pixels)
    buffer = io.BytesIO()
    image.save(buffer, format="PNG")
    return buffer.getvalue()


class ImageHashUtilsTests(unittest.TestCase):
    def test_hash_is_stable_for_same_image(self):
        image_bytes = make_gradient_image()
        self.assertEqual(
            get_perceptual_image_hash(image_bytes),
            get_perceptual_image_hash(image_bytes),
        )

    def test_hash_is_16_hex_characters(self):
        result = get_perceptual_image_hash(make_gradient_image())
        self.assertIsNotNone(result)
        self.assertEqual(len(result), 16)
        int(result, 16)

    def test_invalid_image_returns_none_and_logs(self):
        logger = logging.getLogger("test_image_hash_utils")
        with self.assertLogs(logger, level="DEBUG"):
            result = get_perceptual_image_hash(b"not an image", logger)
        self.assertIsNone(result)

    def test_duplicate_hash_detects_exact_and_near_matches(self):
        original = "0000000000000000"
        near_match = "000000000000001f"  # five changed bits
        self.assertTrue(is_duplicate_perceptual_hash(original, [original]))
        self.assertTrue(is_duplicate_perceptual_hash(original, [near_match]))

    def test_duplicate_hash_rejects_distant_and_invalid_previous_values(self):
        self.assertFalse(
            is_duplicate_perceptual_hash("0000000000000000", ["not-hex", "ffffffffffffffff"])
        )

    def test_empty_hash_is_not_a_duplicate(self):
        self.assertFalse(is_duplicate_perceptual_hash(None, ["0000000000000000"]))
        self.assertFalse(is_duplicate_perceptual_hash("", ["0000000000000000"]))


if __name__ == "__main__":
    unittest.main()
