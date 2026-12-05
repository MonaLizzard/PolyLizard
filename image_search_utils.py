"""HTML parsers for extracting image URLs from supported image-search providers."""
import html
import json
import re
from html.parser import HTMLParser

class YandexImagesStateParser(HTMLParser):
    """Extract the embedded image-search state from Yandex's public HTML page."""

    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.data_state = None

    def handle_starttag(self, tag, attrs):
        if tag != "div" or self.data_state:
            return
        attributes = dict(attrs)
        if attributes.get("id", "").startswith("ImagesApp-"):
            self.data_state = attributes.get("data-state")


def extract_image_urls_from_html(page_html, provider):
    """Extract direct image URLs from a search engine's public HTML results."""
    urls = []

    if provider == "Yandex":
        parser = YandexImagesStateParser()
        parser.feed(page_html)
        if not parser.data_state:
            return urls
        try:
            state = json.loads(parser.data_state)
            items = state["initialState"]["serpList"]["items"]
            keys = items["keys"]
            entities = items["entities"]
        except (json.JSONDecodeError, KeyError, TypeError):
            return urls

        for image_id in keys:
            item = entities.get(image_id)
            if not isinstance(item, dict):
                continue
            viewer_data = item.get("viewerData")
            if not isinstance(viewer_data, dict):
                viewer_data = {}
            candidates = (
                item.get("origUrl"),
                viewer_data.get("img_href"),
                item.get("image"),
            )
            for candidate in candidates:
                if isinstance(candidate, str):
                    candidate = candidate.strip()
                    if candidate.startswith("//"):
                        candidate = "https:" + candidate
                    if candidate.startswith("https://") and candidate not in urls:
                        urls.append(candidate)
            if len(urls) >= 8:
                break

    elif provider == "Bing":
        # Bing's public image results commonly embed the original URL as murl.
        patterns = (
            r'"murl"\s*:\s*"(https?://[^"]+)"',
            r'&quot;murl&quot;\s*:\s*&quot;(https?://[^&]+?)&quot;',
        )
        for pattern in patterns:
            for match in re.findall(pattern, page_html, flags=re.IGNORECASE):
                candidate = html.unescape(match).replace("\\/", "/")
                if candidate.startswith("https://") and candidate not in urls:
                    urls.append(candidate)
                if len(urls) >= 8:
                    break
            if urls:
                break

    elif provider == "Google":
        # Google Images pages may expose original image URLs in "ou" fields.
        patterns = (
            r'"ou"\s*:\s*"(https?://[^"]+)"',
            r'"imgurl"\s*:\s*"(https?://[^"]+)"',
        )
        for pattern in patterns:
            for match in re.findall(pattern, page_html, flags=re.IGNORECASE):
                candidate = html.unescape(match).replace("\\/", "/")
                if candidate.startswith("https://") and candidate not in urls:
                    urls.append(candidate)
                if len(urls) >= 8:
                    break
            if urls:
                break

    return urls[:8]
