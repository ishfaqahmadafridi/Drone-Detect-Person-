"""
OpenVINO Model Cache: locates (and, from scripts only, exports) OpenVINO copies of
verified YOLO checkpoints. A copy is used only when it was exported from the exact
checkpoint bytes currently on disk, so a replaced .pt can never run a stale model.
"""

from pathlib import Path
from typing import Optional

from app.core.constants import (
    OPENVINO_EXPORT_IMAGE_SIZE,
    OPENVINO_MODEL_SUFFIX,
    OPENVINO_SOURCE_DIGEST_FILE,
)


class OpenVinoModelCache:
    """Maps a .pt checkpoint to its sibling `<stem>_openvino_model/` directory."""

    @staticmethod
    def export_dir(checkpoint: Path) -> Path:
        return checkpoint.with_name(checkpoint.stem + OPENVINO_MODEL_SUFFIX)

    @staticmethod
    def runtime_available() -> bool:
        try:
            import openvino  # noqa: F401
        except ImportError:
            return False
        return True

    @classmethod
    def current_copy(cls, checkpoint: Path, digest: str) -> Optional[Path]:
        """Return the export directory if it matches `digest`, otherwise None."""
        directory = cls.export_dir(checkpoint)
        marker = directory / OPENVINO_SOURCE_DIGEST_FILE
        network = directory / f"{checkpoint.stem}.xml"
        if not (marker.is_file() and network.is_file()):
            return None
        if marker.read_text(encoding="utf-8").strip() != digest:
            return None
        return directory

    @classmethod
    def export(cls, checkpoint: Path, digest: str) -> Path:
        """Export with dynamic shapes. Run from a script under `if __name__ == "__main__"`:
        the exporter may start worker processes, which is unsafe inside the API server."""
        from ultralytics import YOLO

        directory = cls.export_dir(checkpoint)
        marker = directory / OPENVINO_SOURCE_DIGEST_FILE
        # Invalidate first so an interrupted export is never mistaken for a current one.
        marker.unlink(missing_ok=True)
        output = Path(YOLO(str(checkpoint)).export(
            format="openvino",
            imgsz=OPENVINO_EXPORT_IMAGE_SIZE,
            dynamic=True,
            half=False,
            verbose=False,
        ))
        if output.resolve() != directory.resolve():
            raise RuntimeError(f"Unexpected OpenVINO export location: {output}")
        marker.write_text(digest + "\n", encoding="utf-8")
        return directory
