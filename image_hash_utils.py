"""Helpers for exact and perceptual image duplicate detection."""
import io

from PIL import Image


def get_perceptual_image_hash(image_bytes, logger=None):
    """Build a 64-bit visual fingerprint that survives resizing/re-encoding."""
    try:
        with Image.open(io.BytesIO(image_bytes)) as image:
            image.seek(0)
            pixels = list(image.convert("L").resize((8, 8)).getdata())
        average = sum(pixels) / len(pixels)
        value = 0
        for pixel in pixels:
            value = (value << 1) | int(pixel >= average)
        return f"{value:016x}"
    except Exception as error:
        if logger is not None:\n            logger.debug("Could not calculate perceptual image hash: %s", error)
        return None


def is_duplicate_perceptual_hash(image_hash, previous_hashes):
    """Treat visually near-identical images as duplicates."""
    if not image_hash:
        return False
    current = int(image_hash, 16)
    for previous_hash in previous_hashes:
        try:
            if bin(current ^ int(previous_hash, 16)).count("1") <= 5:
                return True
        except ValueError:
            continue
    return False
