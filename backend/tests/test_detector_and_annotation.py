import unittest
import numpy as np
from types import SimpleNamespace
from unittest.mock import Mock
from app.core.config import DetectionConfig
from app.services.annotation_service import TacticalAnnotationTheme, TacticalFrameAnnotator
from app.services.detector_service import DronePersonDetectorService, FPSProfiler


class TestDetectorAndAnnotation(unittest.TestCase):
    def test_pending_detections_are_visible_without_fabricated_track_ids(self):
        detector = DronePersonDetectorService.__new__(DronePersonDetectorService)
        detector.config = DetectionConfig(confidence_threshold=.25, iou_threshold=.45, img_size=1280)
        detector.active_view = "aerial"
        detector._profiler = Mock()
        detector.inference = Mock()
        detector.inference.get_profile.return_value = {"person_classes": [0]}
        detector.tracks = Mock()
        detector.tracks.update_tracks.side_effect = lambda persons: persons
        coords, score = Mock(), Mock()
        coords.cpu.return_value.numpy.return_value = np.array([5, 5, 40, 70])
        score.cpu.return_value.numpy.return_value = np.array(.8)
        box = SimpleNamespace(xyxy=[coords], conf=[score], id=None)
        detector.model = Mock()
        detector.model.track.return_value = [SimpleNamespace(boxes=[box])]
        frame = np.zeros((80, 80, 3), dtype=np.uint8)
        self.assertEqual(detector.process_frame(frame), [])
        self.assertIsNone(detector.untracked_detections[0]["id"])
        rendered = TacticalFrameAnnotator(DetectionConfig()).draw_annotations(
            frame, detector.untracked_detections, [], None, "CLEAR", "")
        self.assertGreater(np.count_nonzero(rendered), 0)
        detector.model.track.return_value = []
        detector.process_frame(frame)
        self.assertEqual(detector.untracked_detections, [])

    def test_trails_render_from_tracking_service_trajectory(self):
        """Trails use the TTL-pruned trajectory attached by TargetTrackerService (single source)."""
        frame = np.zeros((120, 160, 3), dtype=np.uint8)
        person = {"id": 3, "bbox": [60, 40, 80, 100], "conf": 0.9, "center": (70, 70),
                  "trajectory": [(10, 110), (40, 105), (70, 100)]}
        trails_on = DetectionConfig(show_track_trails=True, show_boxes=False)
        trails_off = DetectionConfig(show_track_trails=False, show_boxes=False)
        drawn = TacticalFrameAnnotator(trails_on).draw_annotations(frame, [person], [], None, "CLEAR", "")
        hidden = TacticalFrameAnnotator(trails_off).draw_annotations(frame, [person], [], None, "CLEAR", "")
        self.assertGreater(np.count_nonzero(drawn[100:112, 5:75]), np.count_nonzero(hidden[100:112, 5:75]))

    def test_fps_profiler(self):
        profiler = FPSProfiler(window_seconds=0.01)
        self.assertEqual(profiler.current_fps, 0.0)
        # Advance ticks
        for _ in range(5):
            profiler.tick()
        self.assertGreaterEqual(profiler.current_fps, 0.0)

    def test_annotation_theme_tokens(self):
        theme = TacticalAnnotationTheme(
            COLOR_INTRUDER=(255, 0, 0),
            HUD_HEIGHT_PX=75
        )
        self.assertEqual(theme.COLOR_INTRUDER, (255, 0, 0))
        self.assertEqual(theme.HUD_HEIGHT_PX, 75)
        self.assertEqual(theme.COLOR_SAFE, (85, 175, 85))

    def test_frame_annotator_rendering(self):
        cfg = DetectionConfig()
        annotator = TacticalFrameAnnotator(config=cfg)

        frame = np.zeros((720, 1280, 3), dtype=np.uint8)
        persons = [
            {"id": 1, "bbox": [100, 100, 200, 300], "conf": 0.88, "center": (150, 200), "foot": (150, 300)},
            {"id": 2, "bbox": [220, 100, 320, 300], "conf": 0.92, "center": (270, 200), "foot": (270, 300)},
        ]
        intruders = [persons[0]]
        zone_polygon = np.array([[50, 50], [400, 50], [400, 400], [50, 400]])

        annotated = annotator.draw_annotations(
            frame=frame,
            detected_persons=persons,
            intruders=intruders,
            zone_polygon=zone_polygon,
            threat_level="INTRUSION",
            alert_msg="CRITICAL: 1 INTRUDERS IN RESTRICTED ZONE!",
            fps=28.5
        )
        self.assertEqual(annotated.shape, frame.shape)
        # Frame should have non-zero pixels from drawn boxes/HUD/zone
        self.assertGreater(np.count_nonzero(annotated), 0)

    def test_detector_service_annotation_delegation(self):
        cfg = DetectionConfig()
        detector = DronePersonDetectorService(config=cfg)

        frame = np.zeros((720, 1280, 3), dtype=np.uint8)
        persons = [{"id": 1, "bbox": [50, 50, 100, 150], "conf": 0.75, "center": (75, 100), "foot": (75, 150)}]
        
        annotated = detector.draw_annotations(
            frame=frame,
            detected_persons=persons,
            intruders=[],
            zone_polygon=None,
            threat_level="CLEAR",
            alert_msg="AIRSPACE & ZONE SECURE"
        )
        self.assertEqual(annotated.shape, frame.shape)
        self.assertGreater(np.count_nonzero(annotated), 0)


if __name__ == "__main__":
    unittest.main()
