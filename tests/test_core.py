"""Unit tests for SarakShield AI core modules and pothole vision detector."""

from pathlib import Path
import time
import unittest
from PIL import Image

from core.alerts import AlertManager
from core.emergency_112 import Emergency112System, TelemetrySample
from core.nh_corridor import NHCorridorTracker
from sample_data.generate_samples import generate_all_samples
from vision.pothole_detector import detect_potholes


class TestSarakShieldCore(unittest.TestCase):
    def test_nh_5km_corridor_increase_and_decrease(self) -> None:
        tracker = NHCorridorTracker(legal_limit_kmh=80.0)
        # Segment 1: 5 km at 72 km/h -> 250 seconds
        seg1 = tracker.update(speed_kmh=72.0, dt_sec=250.0)
        self.assertIsNotNone(seg1)
        self.assertEqual(seg1.avg_speed_kmh, 72.0)
        self.assertEqual(seg1.trend, "BASELINE")
        self.assertEqual(seg1.status, "COMPLIANT")

        # Segment 2: 5 km at 90 km/h -> 200 seconds -> INCREASED + VIOLATION
        seg2 = tracker.update(speed_kmh=90.0, dt_sec=200.0)
        self.assertIsNotNone(seg2)
        self.assertEqual(seg2.avg_speed_kmh, 90.0)
        self.assertEqual(seg2.trend, "INCREASED")
        self.assertEqual(seg2.delta_kmh, 18.0)
        self.assertEqual(seg2.status, "VIOLATION")

        # Segment 3: 5 km at 60 km/h -> 300 seconds -> DECREASED + COMPLIANT
        seg3 = tracker.update(speed_kmh=60.0, dt_sec=300.0)
        self.assertIsNotNone(seg3)
        self.assertEqual(seg3.avg_speed_kmh, 60.0)
        self.assertEqual(seg3.trend, "DECREASED")
        self.assertEqual(seg3.delta_kmh, -30.0)
        self.assertEqual(seg3.status, "COMPLIANT")

    def test_trusted_contact_alert_and_cooldown(self) -> None:
        mgr = AlertManager(overspeed_cooldown_sec=10.0, overspeed_grace_sec=8.0)
        res_safe = mgr.evaluate_speed(70.0, 80.0, "NH-44", 27.1, 78.0, now_ts=100.0)
        self.assertEqual(res_safe["screen_alert"]["level"], "SAFE")
        self.assertIsNone(res_safe["trusted_alert_sent"])

        # Moderate overspeed (+12 km/h) starts grace window without immediate SMS
        res_grace = mgr.evaluate_speed(92.0, 80.0, "NH-44", 27.1, 78.0, now_ts=102.0)
        self.assertEqual(res_grace["screen_alert"]["level"], "OVERSPEED")
        self.assertIsNone(res_grace["trusted_alert_sent"])

        # Severe overspeed (+25 km/h) dispatches immediately
        res_over1 = mgr.evaluate_speed(105.0, 80.0, "NH-44", 27.1, 78.0, now_ts=105.0)
        self.assertEqual(res_over1["screen_alert"]["level"], "OVERSPEED")
        self.assertIsNotNone(res_over1["trusted_alert_sent"])

        # Within cooldown -> no duplicate SMS
        res_over2 = mgr.evaluate_speed(106.0, 80.0, "NH-44", 27.1, 78.0, now_ts=110.0)
        self.assertIsNone(res_over2["trusted_alert_sent"])

    def test_112_collision_dispatch_5min_summary(self) -> None:
        sys112 = Emergency112System()
        now = time.time()
        for i in range(10):
            sys112.record(
                TelemetrySample(
                    timestamp=now - (10 - i) * 10,
                    speed_kmh=95.0 if i >= 5 else 75.0,
                    limit_kmh=80.0,
                    lat=27.18 + i * 0.001,
                    lon=78.01 + i * 0.001,
                    location_label="NH-44 Rural",
                    nh_segment_index=1,
                    potholes_detected=1 if i == 7 else 0,
                    hard_brake=(i == 9),
                )
            )
        dispatch = sys112.trigger_collision_112(impact_g=7.2)
        self.assertEqual(dispatch["emergency_number"], "112")
        self.assertEqual(dispatch["status"], "DISPATCHED")
        self.assertLess(dispatch["generation_time_ms"], 1000.0)
        self.assertEqual(dispatch["five_min_summary"]["peak_speed_kmh"], 95.0)
        self.assertEqual(dispatch["five_min_summary"]["hard_braking_events"], 1)
        self.assertEqual(dispatch["five_min_summary"]["potholes_encountered"], 1)

    def test_pothole_vision_detector(self) -> None:
        sample_dir = Path(__file__).resolve().parent.parent / "sample_data"
        generate_all_samples(sample_dir)

        with Image.open(sample_dir / "nh_clean_road.png") as clean_img:
            clean_res = detect_potholes(clean_img)
        self.assertEqual(clean_res["pothole_count"], 0)

        with Image.open(sample_dir / "nh_single_pothole.png") as hole_img:
            hole_res = detect_potholes(hole_img)
        self.assertGreaterEqual(hole_res["pothole_count"], 1)
        self.assertIsNotNone(hole_res["nearest_distance_m"])
        self.assertGreater(hole_res["max_depth_cm"], 0.0)

        with Image.open(sample_dir / "nh_night_pothole.png") as night_img:
            night_res = detect_potholes(night_img)
        self.assertGreaterEqual(night_res["pothole_count"], 1)


if __name__ == "__main__":
    unittest.main()
