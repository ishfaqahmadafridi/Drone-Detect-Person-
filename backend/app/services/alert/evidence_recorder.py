"""
Evidence Recorder: Cooldown-governed Snapshot Recording and CSV/JSON Audit Logging.
"""

import logging
import os
import time
import json
import csv
from datetime import datetime
from app.core.config import OUTPUT_DIR, SNAPSHOTS_DIR, LOGS_DIR
from app.core.constants import DEFAULT_SNAPSHOT_COOLDOWN_SECONDS

from typing import List, Dict, Optional, Any
try:
    import cv2
except ImportError:
    cv2 = None
from app.core.constants import AlertLevel
from app.schemas.evidence import EvidenceRecordCreate
from app.db import evidence_repository

logger = logging.getLogger(__name__)


class EvidenceRecorder:
    def __init__(
        self,
        output_dir: str = OUTPUT_DIR,
        snapshots_dir: str = SNAPSHOTS_DIR,
        logs_dir: str = LOGS_DIR,
        snapshot_cooldown: float = DEFAULT_SNAPSHOT_COOLDOWN_SECONDS,
        auto_record_clips: bool = False,
        save_on_alert: bool = True,
    ):
        self.output_dir = output_dir
        self.snapshots_dir = snapshots_dir
        self.logs_dir = logs_dir
        self.snapshot_cooldown = snapshot_cooldown
        self.auto_record_clips = auto_record_clips
        self.save_on_alert = save_on_alert
        
        self.last_snapshot_time = 0.0
        self.alert_history: List[Dict] = []
        
        self.log_file_csv = os.path.join(self.logs_dir, "person_events.csv")
        self.log_file_json = os.path.join(self.logs_dir, "person_events.json")
        self.init_csv()

    def init_csv(self):
        os.makedirs(self.logs_dir, exist_ok=True)
        os.makedirs(self.snapshots_dir, exist_ok=True)
        if not os.path.exists(self.log_file_csv):
            with open(self.log_file_csv, mode='w', newline='', encoding='utf-8') as f:
                writer = csv.writer(f)
                writer.writerow([
                    "timestamp",
                    "threat_level",
                    "total_persons",
                    "intruders_count",
                    "person_ids",
                    "snapshot_path"
                ])

    def save_evidence(
        self,
        frame: Any,
        threat_level: str,
        details: Dict
    ) -> Optional[str]:
        now = time.time()
        is_active_alert = threat_level == AlertLevel.INTRUSION
        
        snapshot_saved_path = None
        if is_active_alert and self.save_on_alert and (now - self.last_snapshot_time >= self.snapshot_cooldown):
            self.last_snapshot_time = now
            timestamp_str = datetime.now().strftime("%Y%m%d_%H%M%S_%f")
            view_mode = str(details.get("view_mode", "aerial")).lower()
            filename = f"alert_{threat_level.lower()}_{view_mode}_{timestamp_str}.jpg"
            filepath = os.path.join(self.snapshots_dir, filename)
            
            if cv2 is not None and frame is not None:
                cv2.imwrite(filepath, frame)
            snapshot_saved_path = filepath
            file_size_kb = round(os.path.getsize(filepath) / 1024, 1) if os.path.exists(filepath) else 0.0

            # Commit to SQLite persistent database
            try:
                db_dto = EvidenceRecordCreate(
                    media_type="image",
                    filename=filename,
                    file_path=filepath,
                    url=f"/snapshots/{filename}",
                    thumbnail_url=f"/snapshots/{filename}",
                    view_mode=view_mode,
                    threat_level=threat_level,
                    threat_type="ZONE INTRUSION",
                    duration_seconds=0.0,
                    file_size_kb=file_size_kb,
                    created_at=datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
                    metadata_json=details,
                )
                evidence_repository.insert(db_dto)
            except Exception as db_err:
                print(f"[WARN] Failed to insert snapshot into database: {db_err}")
            
            details_copy = dict(details)
            details_copy['snapshot_path'] = filepath
            self.alert_history.append(details_copy)

            # Auto-record an evidentiary video clip on threat alert
            if self.auto_record_clips:
                try:
                    from app.services.recording import video_recorder
                    if not video_recorder.is_recording:
                        video_recorder.record_clip(
                            view_mode=view_mode,
                            threat_level=threat_level,
                            duration_seconds=5.0,
                        )
                except Exception as clip_err:
                    print(f"[WARN] Failed to trigger auto-clip: {clip_err}")
            
            with open(self.log_file_csv, mode='a', newline='', encoding='utf-8') as f:
                writer = csv.writer(f)
                writer.writerow([
                    details_copy['timestamp'],
                    details_copy['threat_level'],
                    details_copy['total_persons'],
                    details_copy['intruders_count'],
                    str(details_copy['person_ids']),
                    filepath
                ])
                
            try:
                with open(self.log_file_json, mode='w', encoding='utf-8') as jf:
                    json.dump(self.alert_history[-100:], jf, indent=2)
            except Exception:
                logger.warning("Could not write the alert history JSON", exc_info=True)

        return snapshot_saved_path

    def capture_manual_snapshot(self, frame: Any = None, view_mode: str = "aerial", *, jpeg: Optional[bytes] = None) -> str:
        """
        Instantly saves unthrottled manual evidence snapshot requested by operator,
        and indexes it into the SQLite database.
        """
        timestamp_str = datetime.now().strftime("%Y%m%d_%H%M%S_%f")
        clean_view = str(view_mode).lower().strip()
        filename = f"manual_{clean_view}_{timestamp_str}.jpg"
        filepath = os.path.join(self.snapshots_dir, filename)
        if jpeg is not None:
            with open(filepath, "wb") as output:
                output.write(jpeg)
        elif cv2 is None or frame is None or not cv2.imwrite(filepath, frame):
            raise OSError("Failed to save manual snapshot")

        file_size_kb = round(os.path.getsize(filepath) / 1024, 1) if os.path.exists(filepath) else 0.0

        try:
            db_dto = EvidenceRecordCreate(
                media_type="image",
                filename=filename,
                file_path=filepath,
                url=f"/snapshots/{filename}",
                thumbnail_url=f"/snapshots/{filename}",
                view_mode=clean_view,
                threat_level="CLEAR",
                threat_type="MANUAL SNAPSHOT",
                duration_seconds=0.0,
                file_size_kb=file_size_kb,
                created_at=datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
                metadata_json={"manual": True},
            )
            evidence_repository.insert(db_dto)
        except Exception as db_err:
            raise OSError("Failed to index manual snapshot") from db_err

        return filename
