"""Tests for the ComfyUI video-generation adapter."""
import json
import os
import tempfile
import unittest
from unittest.mock import patch

import video_generator


class WorkflowTests(unittest.TestCase):
    def test_prompt_is_inserted_into_configured_node(self):
        with tempfile.TemporaryDirectory() as directory:
            path = os.path.join(directory, "workflow.json")
            with open(path, "w", encoding="utf-8") as file:
                json.dump({"prompt": {"7": {"inputs": {"text": "old"}}}}, file)
            with (
                patch.object(video_generator, "VIDEO_WORKFLOW_FILE", video_generator.Path(path)),
                patch.object(video_generator, "VIDEO_PROMPT_NODE_ID", "7"),
                patch.object(video_generator, "VIDEO_PROMPT_INPUT", "text"),
            ):
                result = video_generator._load_workflow("new prompt")
            self.assertEqual(result["7"]["inputs"]["text"], "new prompt")

    def test_original_workflow_is_not_mutated(self):
        with tempfile.TemporaryDirectory() as directory:
            path = os.path.join(directory, "workflow.json")
            original = {"prompt": {"7": {"inputs": {"text": "old"}}}}
            with open(path, "w", encoding="utf-8") as file:
                json.dump(original, file)
            with (
                patch.object(video_generator, "VIDEO_WORKFLOW_FILE", video_generator.Path(path)),
                patch.object(video_generator, "VIDEO_PROMPT_NODE_ID", "7"),
                patch.object(video_generator, "VIDEO_PROMPT_INPUT", "text"),
            ):
                video_generator._load_workflow("new prompt")
            self.assertEqual(original["prompt"]["7"]["inputs"]["text"], "old")

    def test_missing_node_is_reported(self):
        with tempfile.TemporaryDirectory() as directory:
            path = os.path.join(directory, "workflow.json")
            with open(path, "w", encoding="utf-8") as file:
                json.dump({"prompt": {}}, file)
            with (
                patch.object(video_generator, "VIDEO_WORKFLOW_FILE", video_generator.Path(path)),
                patch.object(video_generator, "VIDEO_PROMPT_NODE_ID", "404"),
            ):
                with self.assertRaises(video_generator.VideoGenerationError):
                    video_generator._load_workflow("test")

    def test_video_output_is_found(self):
        item = {"outputs": {"9": {"videos": [
            {"filename": "result.mp4", "type": "output"}
        ]}}}
        self.assertEqual(
            video_generator._find_video_file(item)["filename"],
            "result.mp4",
        )

    def test_non_video_output_is_ignored(self):
        item = {"outputs": {"9": {"images": [
            {"filename": "preview.png", "type": "output"}
        ]}}}
        self.assertIsNone(video_generator._find_video_file(item))


if __name__ == "__main__":
    unittest.main()
