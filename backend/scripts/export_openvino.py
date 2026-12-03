#!/usr/bin/env python3
"""
Export the verified ground/aerial YOLO checkpoints to OpenVINO for faster Intel CPU inference.

Run from backend/ after scripts/download_models.py, then set DETECTION_RUNTIME=openvino in .env
and restart the backend. Re-run whenever a checkpoint changes; stale copies are ignored by the loader.
"""

import argparse
import hashlib
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from app.services.inference.openvino_cache import OpenVinoModelCache  # noqa: E402
from app.services.inference.profiles import MODELS_DIR, load_inference_profiles  # noqa: E402


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--view", choices=("ground", "aerial"), help="Export only this view")
    parser.add_argument("--force", action="store_true", help="Re-export even if a current copy exists")
    args = parser.parse_args()

    if not OpenVinoModelCache.runtime_available():
        print("[ERROR] openvino is not installed. Run: python -m pip install -r requirements-openvino.txt")
        return 1

    exported = set()
    for view, profile in load_inference_profiles().items():
        if args.view and view != args.view:
            continue
        checkpoint = MODELS_DIR / profile["filename"]
        if not checkpoint.is_file():
            print(f"[ERROR] Missing {view} checkpoint {checkpoint.name}. Run scripts/download_models.py first.")
            return 1
        with checkpoint.open("rb") as handle:
            digest = hashlib.file_digest(handle, "sha256").hexdigest()
        if "sha256" in profile and digest != profile["sha256"]:
            print(f"[ERROR] Checksum mismatch for {checkpoint.name}; refusing to export it.")
            return 1
        if checkpoint in exported:
            continue  # Both views may share one checkpoint (AERIAL_DETECTION_PROFILE=general).
        if not args.force and OpenVinoModelCache.current_copy(checkpoint, digest):
            print(f"[OK] {view}: {OpenVinoModelCache.export_dir(checkpoint).name} is current")
        else:
            print(f"[INFO] {view}: exporting {checkpoint.name} to OpenVINO (about 30 s)...")
            directory = OpenVinoModelCache.export(checkpoint, digest)
            print(f"[OK] {view}: {directory.name}")
        exported.add(checkpoint)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
