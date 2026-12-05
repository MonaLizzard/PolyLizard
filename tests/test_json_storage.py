"""Unit tests for the shared JSON storage helpers."""
import json
import logging
import tempfile
import unittest
from pathlib import Path

from json_storage import read_json_dict, write_json_atomic


class JsonStorageTests(unittest.TestCase):
    def setUp(self):
        self.temp_dir = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp_dir.cleanup)
        self.directory = Path(self.temp_dir.name)
        self.logger = logging.getLogger("test_json_storage")

    def test_read_json_dict_preserves_unicode(self):
        path = self.directory / "settings.json"
        path.write_text('{"язык": "русский"}', encoding="utf-8")

        self.assertEqual(
            read_json_dict(path, self.logger, "read failed"),
            {"язык": "русский"},
        )

    def test_read_json_dict_returns_empty_dict_for_missing_file(self):
        path = self.directory / "missing.json"

        self.assertEqual(
            read_json_dict(path, self.logger, "read failed"),
            {},
        )

    def test_read_json_dict_returns_empty_dict_for_invalid_json(self):
        path = self.directory / "invalid.json"
        path.write_text("{invalid", encoding="utf-8")

        with self.assertLogs(self.logger, level="ERROR"):
            result = read_json_dict(path, self.logger, "read failed")

        self.assertEqual(result, {})

    def test_read_json_dict_rejects_non_object_json(self):
        path = self.directory / "list.json"
        path.write_text('["one", "two"]', encoding="utf-8")

        self.assertEqual(
            read_json_dict(path, self.logger, "read failed"),
            {},
        )

    def test_write_json_atomic_preserves_unicode_and_creates_parent(self):
        path = self.directory / "nested" / "settings.json"
        data = {"животное": "ящерица", "language": "русский"}

        write_json_atomic(path, data, self.logger, "write failed", indent=2)

        self.assertEqual(json.loads(path.read_text(encoding="utf-8")), data)
        self.assertFalse(path.with_suffix(".tmp").exists())


if __name__ == "__main__":
    unittest.main()
