"""Tests for HTML parsing of image-search results."""
import json
import unittest
from html import escape

from image_search_utils import extract_image_urls_from_html


class ImageSearchUtilsTests(unittest.TestCase):
    def test_yandex_extracts_and_normalizes_image_urls(self):
        state = {
            "initialState": {
                "serpList": {
                    "items": {
                        "keys": ["one", "two"],
                        "entities": {
                            "one": {
                                "origUrl": "https://images.example/one.jpg",
                                "viewerData": {"img_href": "//images.example/two.jpg"},
                            },
                            "two": {"image": "https://images.example/three.jpg"},
                        },
                    }
                }
            }
        }
        page = (
            '<div id="ImagesApp-test" data-state="'
            + escape(json.dumps(state), quote=True)
            + '"></div>'
        )

        self.assertEqual(
            extract_image_urls_from_html(page, "Yandex"),
            [
                "https://images.example/one.jpg",
                "https://images.example/two.jpg",
                "https://images.example/three.jpg",
            ],
        )

    def test_yandex_returns_empty_for_missing_or_invalid_state(self):
        self.assertEqual(extract_image_urls_from_html("<html></html>", "Yandex"), [])
        page = '<div id="ImagesApp-test" data-state="not-json"></div>'
        self.assertEqual(extract_image_urls_from_html(page, "Yandex"), [])

    def test_bing_extracts_original_image_url(self):
        page = (
            '{"murl":"https://images.example/bing.jpg"} '
            '&quot;murl&quot;:&quot;https://images.example/encoded.jpg&quot;'
        )
        self.assertEqual(
            extract_image_urls_from_html(page, "Bing"),
            ["https://images.example/bing.jpg"],
        )

    def test_google_extracts_original_image_url(self):
        page = (
            '{"ou":"https://images.example/google.jpg",'
            '"imgurl":"https://images.example/second.jpg"}'
        )
        self.assertEqual(
            extract_image_urls_from_html(page, "Google"),
            ["https://images.example/google.jpg"],
        )

    def test_unknown_provider_returns_empty_list(self):
        self.assertEqual(extract_image_urls_from_html("some html", "Other"), [])


if __name__ == "__main__":
    unittest.main()
