#!/usr/bin/env python3
"""One-off live smoke test for CVRON image -> WAN 2.2 video flow.

This script is intentionally not part of the regular unit-test suite.
It makes real requests to a third-party service and downloads the returned MP4.
"""
from __future__ import annotations

import json
import sys
import time
from urllib.error import HTTPError, URLError
from urllib.parse import urlencode
from urllib.request import Request, urlopen

BASE = "https://cvron.alwaysdata.net"
PROMPT = "A small orange cat sitting on a toy rocket, gently waving, colorful cartoon animation"
VIDEO_PROMPT = "The orange cat smiles and waves while the rocket gently lifts off, smooth playful cartoon motion"
MAX_IMAGE_BYTES = 20 * 1024 * 1024
MAX_VIDEO_BYTES = 24 * 1024 * 1024


def request(url: str, timeout: int = 180) -> tuple[bytes, str]:
    req = Request(url, headers={"User-Agent": "PolyLizard-CVRON-smoke-test/1.0"})
    with urlopen(req, timeout=timeout) as response:
        content_type = response.headers.get("Content-Type", "")
        body = response.read(MAX_VIDEO_BYTES + 1)
        if len(body) > MAX_VIDEO_BYTES:
            raise RuntimeError("Response exceeds configured size safety limit")
        return body, content_type


def json_response(url: str, label: str) -> dict:
    try:
        body, content_type = request(url, timeout=240)
    except (HTTPError, URLError, TimeoutError, OSError) as exc:
        raise RuntimeError(f"{label} request failed: {exc}") from exc
    try:
        data = json.loads(body.decode("utf-8"))
    except (UnicodeDecodeError, json.JSONDecodeError) as exc:
        sample = body[:500].decode("utf-8", "replace")
        raise RuntimeError(f"{label} did not return JSON (Content-Type: {content_type}): {sample}") from exc
    if not isinstance(data, dict):
        raise RuntimeError(f"{label} returned a non-object JSON response")
    if data.get("success") is False:
        raise RuntimeError(f"{label} reported failure: {str(data)[:700]}")
    return data


def main() -> int:
    print("1/4 Requesting a generated test image from CVRON...")
    image_url = BASE + "/cvronai/flux-dev.php?" + urlencode({"prompt": PROMPT})
    image_data = json_response(image_url, "Image generation")
    image = image_data.get("image_url") or image_data.get("imageUrl") or image_data.get("url")
    if not isinstance(image, str) or not image.startswith(("https://", "http://")):
        raise RuntimeError(f"Image endpoint did not return a public image URL: {str(image_data)[:700]}")
    print("Image endpoint returned a URL.")

    print("2/4 Verifying the generated image is reachable...")
    image_req = Request(image, headers={"User-Agent": "PolyLizard-CVRON-smoke-test/1.0"})
    with urlopen(image_req, timeout=90) as response:
        image_type = response.headers.get("Content-Type", "").lower()
        image_bytes = response.read(MAX_IMAGE_BYTES + 1)
    if len(image_bytes) > MAX_IMAGE_BYTES:
        raise RuntimeError("Generated image exceeds 20 MiB")
    if not image_type.startswith("image/") or len(image_bytes) < 1000:
        raise RuntimeError(f"Generated image is invalid (Content-Type: {image_type}, bytes: {len(image_bytes)})")
    print(f"Image verified: {image_type}, {len(image_bytes)} bytes.")

    print("3/4 Sending the image to WAN 2.2...")
    video_url = BASE + "/cvronai/wan22.php?" + urlencode({
        "prompt": VIDEO_PROMPT,
        "image": image,
    })
    video_data = json_response(video_url, "WAN 2.2")
    result_url = video_data.get("videoUrl") or video_data.get("video_url") or video_data.get("url")
    if not isinstance(result_url, str) or not result_url.startswith(("https://", "http://")):
        raise RuntimeError(f"WAN 2.2 did not return a public video URL: {str(video_data)[:700]}")
    print("WAN 2.2 returned a video URL.")

    print("4/4 Downloading and validating the video...")
    video_req = Request(result_url, headers={"User-Agent": "PolyLizard-CVRON-smoke-test/1.0"})
    with urlopen(video_req, timeout=300) as response:
        video_type = response.headers.get("Content-Type", "").lower()
        video_bytes = response.read(MAX_VIDEO_BYTES + 1)
    if len(video_bytes) > MAX_VIDEO_BYTES:
        raise RuntimeError("Generated video exceeds 24 MiB Discord test limit")
    if len(video_bytes) < 1024 or not (video_bytes[4:8] == b"ftyp" or "video/" in video_type or result_url.lower().endswith(".mp4")):
        raise RuntimeError(f"Returned file does not look like a video (Content-Type: {video_type}, bytes: {len(video_bytes)})")
    print(f"SUCCESS: video validated ({video_type or 'unknown video MIME'}, {len(video_bytes)} bytes).")
    print("CVRON image -> WAN 2.2 -> downloadable video flow is reachable.")
    return 0


if __name__ == "__main__":
    try:
        sys.exit(main())
    except Exception as exc:
        print(f"FAILED: {exc}", file=sys.stderr)
        sys.exit(1)
