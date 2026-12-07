"""Helpers for awarding activity points for community media posts."""
import re
import time

MEDIA_EXTENSIONS = {
    ".apng", ".avif", ".gif", ".jpeg", ".jpg", ".mov", ".mp4",
    ".m4v", ".mkv", ".png", ".webm", ".webp",
}
SOCIAL_VIDEO_URL_RE = re.compile(
    r"https?://(?:www\.)?(?:"
    r"youtube\.com|youtu\.be|m\.youtube\.com|"
    r"facebook\.com|m\.facebook\.com|fb\.watch"
    r")(?:[/:?#]|$)",
    re.IGNORECASE,
)


def is_media_attachment(attachment):
    """Return True for image/video attachments, using MIME type or filename."""
    content_type = getattr(attachment, "content_type", None) or ""
    if content_type.startswith(("image/", "video/")):
        return True

    filename = getattr(attachment, "filename", "") or ""
    suffix = "." + filename.rsplit(".", 1)[-1].lower() if "." in filename else ""
    return suffix in MEDIA_EXTENSIONS


def qualifies_for_activity_points(content, attachments):
    """A message qualifies once if it contains media or a supported social link."""
    if any(is_media_attachment(item) for item in attachments or ()):
        return True
    return bool(SOCIAL_VIDEO_URL_RE.search(content or ""))


def award_activity_points(data, guild_id, user_id, message_id, points=1, max_history=10000, reason="activity", source_channel_id=None):
    """Award points once, recording a bounded audit entry and duplicate-prevention history."""
    processed = data.setdefault("processed_messages", [])
    message_key = str(message_id)
    if message_key in processed:
        return 0

    guild_points = data.setdefault("points", {}).setdefault(str(guild_id), {})
    user_key = str(user_id)
    guild_points[user_key] = max(0, int(guild_points.get(user_key, 0))) + int(points)

    processed.append(message_key)
    if len(processed) > max_history:
        del processed[:-max_history]

    history = data.setdefault("history", [])
    history.append({
        "guild_id": str(guild_id),
        "user_id": user_key,
        "points": int(points),
        "reason": str(reason),
        "source_channel_id": str(source_channel_id) if source_channel_id is not None else None,
        "reference_id": message_key,
        "timestamp": time.time(),
    })
    if len(history) > 5000:
        del history[:-5000]
    return int(points)


def catnip_plant_emojis(balance):
    """Return one potted-plant emoji for every Catnip in the balance."""
    return "🪴" * max(0, int(balance))
