"""
OpenVINO acceleration must never change which checkpoint runs: a copy is used only when it
was exported from the verified .pt bytes, and every other case falls back to PyTorch.
"""

import hashlib
import tempfile
import unittest
from pathlib import Path
from unittest.mock import Mock, patch

from app.core.constants import (
    DETECTION_RUNTIME_OPENVINO,
    DETECTION_RUNTIME_PYTORCH,
    OPENVINO_SOURCE_DIGEST_FILE,
)
from app.services.inference.model_loader import ModelWeightLoader
from app.services.inference.openvino_cache import OpenVinoModelCache

PROFILE = {"filename": "aerial.pt", "person_classes": [0], "person_labels": ["person"]}


class TestOpenVinoRuntime(unittest.TestCase):
    def setUp(self):
        storage = tempfile.TemporaryDirectory()
        self.addCleanup(storage.cleanup)
        self.models_dir = Path(storage.name)
        self.checkpoint = self.models_dir / "aerial.pt"
        self.checkpoint.write_bytes(b"verified weights")
        self.digest = hashlib.sha256(b"verified weights").hexdigest()
        self.model = Mock(names={0: "person"})
        self.yolo = self.enterContext(patch("ultralytics.YOLO", return_value=self.model))
        self.enterContext(patch.object(OpenVinoModelCache, "runtime_available", return_value=True))

    def _write_copy(self, digest):
        directory = OpenVinoModelCache.export_dir(self.checkpoint)
        directory.mkdir()
        (directory / "aerial.xml").write_text("<net/>")
        (directory / OPENVINO_SOURCE_DIGEST_FILE).write_text(digest + "\n")
        return directory

    def _load(self, runtime, profile=PROFILE):
        return ModelWeightLoader.verify_and_load("aerial", dict(profile), self.models_dir, runtime=runtime)

    def test_export_dir_is_sibling_of_checkpoint(self):
        self.assertEqual(OpenVinoModelCache.export_dir(self.checkpoint), self.models_dir / "aerial_openvino_model")

    def test_current_copy_requires_matching_digest_and_network(self):
        self.assertIsNone(OpenVinoModelCache.current_copy(self.checkpoint, self.digest))
        directory = self._write_copy("0" * 64)
        self.assertIsNone(OpenVinoModelCache.current_copy(self.checkpoint, self.digest))
        (directory / OPENVINO_SOURCE_DIGEST_FILE).write_text(self.digest)
        self.assertEqual(OpenVinoModelCache.current_copy(self.checkpoint, self.digest), directory)
        (directory / "aerial.xml").unlink()
        self.assertIsNone(OpenVinoModelCache.current_copy(self.checkpoint, self.digest))

    def test_openvino_runtime_loads_current_copy(self):
        directory = self._write_copy(self.digest)
        self.assertIs(self._load(DETECTION_RUNTIME_OPENVINO), self.model)
        self.yolo.assert_called_once_with(str(directory), task="detect")

    def test_stale_copy_falls_back_to_verified_checkpoint(self):
        self._write_copy(hashlib.sha256(b"old weights").hexdigest())
        self._load(DETECTION_RUNTIME_OPENVINO)
        self.yolo.assert_called_once_with(str(self.checkpoint))

    def test_missing_openvino_package_falls_back(self):
        self._write_copy(self.digest)
        with patch.object(OpenVinoModelCache, "runtime_available", return_value=False):
            self._load(DETECTION_RUNTIME_OPENVINO)
        self.yolo.assert_called_once_with(str(self.checkpoint))

    def test_pytorch_runtime_ignores_copy(self):
        self._write_copy(self.digest)
        self._load(DETECTION_RUNTIME_PYTORCH)
        self.yolo.assert_called_once_with(str(self.checkpoint))

    def test_checksum_mismatch_still_rejected_before_any_runtime(self):
        self._write_copy(self.digest)
        with self.assertRaises(ValueError):
            self._load(DETECTION_RUNTIME_OPENVINO, {**PROFILE, "sha256": "f" * 64})
        self.yolo.assert_not_called()

    def test_class_mapping_checked_for_openvino_copy(self):
        self._write_copy(self.digest)
        self.model.names = {0: "car"}
        with self.assertRaises(ValueError):
            self._load(DETECTION_RUNTIME_OPENVINO)

    def test_interrupted_export_is_not_current(self):
        directory = self._write_copy(self.digest)
        with patch("ultralytics.YOLO") as yolo:
            yolo.return_value.export.side_effect = RuntimeError("interrupted")
            with self.assertRaises(RuntimeError):
                OpenVinoModelCache.export(self.checkpoint, self.digest)
        self.assertFalse((directory / OPENVINO_SOURCE_DIGEST_FILE).exists())
        self.assertIsNone(OpenVinoModelCache.current_copy(self.checkpoint, self.digest))


if __name__ == "__main__":
    unittest.main()
