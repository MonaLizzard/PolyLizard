#!/usr/bin/env python3
"""One-off live smoke test for CVRON image -> WAN 2.2 video flow."""
from __future__ import annotations

import json
import sys
from urllib.error import HTTPError, URLError
from urllib.parse import urlencode
from urllib.request import Request, urlopen

BASE = "https://cvron.alwaysdata.net"
PROMPT = "A small orange cat sitting on a toy rocket, gently waving, colorful cartoon animation"
VIDEO_PROMPT = "The orange cat smiles and waves while the rocket gently lifts off, smooth playful cartoon motion"
MAX_IMAGE_BYTES = 20 * 1024 * 1024
MAX_VIDEO_BYTES = 24 * 1024 * 1024
FALLBACK_IMAGE = "https://upload.wikimedia.org/wikipedia/commons/3/3a/Cat03.jpg"


def request(url: str, timeout: int = 180, limit: int = MAX_VIDEO_BYTES) -> tuple[bytes, str]:
    req = Request(url, headers={"User-Agent": "PolyLizard-CVRON-smoke-test/1.0"})
    with urlopen(req, timeout=timeout) as response:
        content_type = response.headers.get("Content-Type", "")
        body = response.read(limit + 1)
        if len(body) > limit:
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
    print("1/4 Trying CVRON image-generation endpoints...")
    candidates = [
        ("Flux Dev", BASE + "/cvronai/flux-dev.php?" + urlencode({"prompt": PROMPT})),
        ("ChatGPT Imager", BASE + "/cvronai/chatgpt-imager.php?" + urlencode({"prompt": PROMPT})),
        ("Nano Banana", BASE + "/cvronai/multi-gen.php?" + urlencode({"model": "nano-banana", "prompt": PROMPT})),
    ]
    image = None
    image_errors = []
    for label, endpoint in candidates:
        try:
            data = json_response(endpoint, label)
            candidate = data.get("image_url") or data.get("imageUrl") or data.get("url")
            if isinstance(candidate, str) and candidate.startswith(("https://", "http://")):
                image = candidate
                print(f"{label} returned an image URL.")
                break
            image_errors.append(f"{label}: no image URL in response {str(data)[:250]}")
        except Exception as exc:
            image_errors.append(f"{label}: {exc}")
            print(f"{label} unavailable: {exc}")

    generated_image = image is not None
    if image is None:
        print("No CVRON image endpoint returned an image. Testing WAN 2.2 independently with a public sample image.")
        image = FALLBACK_IMAGE

    print("2/4 Verifying the source image is reachable...")
    image_bytes, image_type = request(image, timeout=90, limit=MAX_IMAGE_BYTES)
    if not image_type.lower().startswith("image/") or len(image_bytes) < 1000:
        raise RuntimeError(f"Source image is invalid (Content-Type: {image_type}, bytes: {len(image_bytes)})")
    print(f"Source image verified: {image_type}, {len(image_bytes)} bytes.")

    print("3/4 Sending the image to WAN 2.2...")
    video_url = BASE + "/cvronai/wan22.php?" + urlencode({"prompt": VIDEO_PROMPT, "image": image})
    video_data = json_response(video_url, "WAN 2.2")
    result_url = video_data.get("videoUrl") or video_data.get("video_url") or video_data.get("url")
    if not isinstance(result_url, str) or not result_url.startswith(("https://", "http://")):
        raise RuntimeError(f"WAN 2.2 did not return a public video URL: {str(video_data)[:700]}")
    print("WAN 2.2 returned a video URL.")

    print("4/4 Downloading and validating the video...")
    video_bytes, video_type = request(result_url, timeout=300, limit=MAX_VIDEO_BYTES)
    if len(video_bytes) < 1024 or not (video_bytes[4:8] == b"ftyp" or "video/" in video_type.lower() or result_url.lower().endswith(".mp4")):
        raise RuntimeError(f"Returned file does not look like a video (Content-Type: {video_type}, bytes: {len(video_bytes)})")
    print(f"Video validated: {video_type or 'unknown video MIME'}, {len(video_bytes)} bytes.")

    if not generated_image:
        print("PARTIAL: WAN 2.2 works, but CVRON's text-to-image stage failed.")
        print("Image endpoint errors: " + " | ".join(image_errors))
        return 2
    print("SUCCESS: CVRON text-to-image -> WAN 2.2 -> downloadable video flow works.")
    return 0


if __name__ == "__main__":
    try:
        sys.exit(main())
    except Exception as exc:
        print(f"FAILED: {exc}", file=sys.stderr)
        sys.exit(1)
