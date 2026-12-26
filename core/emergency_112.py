"""Automatic 112 Emergency SOS and 5-minute pre-crash vehicle blackbox summary."""

from collections import deque
from dataclasses import dataclass, asdict
from typing import Deque, List, Optional
import time


@dataclass
class TelemetrySample:
    timestamp: float
    speed_kmh: float
    limit_kmh: float
    lat: float
    lon: float
    location_label: str
    nh_segment_index: int
    potholes_detected: int
    hard_brake: bool = False


class Emergency112System:
    """Maintains a rolling 5-minute (300s) telemetry buffer and dispatches 112 SOS on crash."""

    WINDOW_SECONDS = 300.0

    def __init__(self, vehicle_id: str = "DL-01-AB-4821", driver_name: str = "Aarav Sharma"):
        self.vehicle_id = vehicle_id
        self.driver_name = driver_name
        self.buffer: Deque[TelemetrySample] = deque(maxlen=600)
        self.last_dispatch: Optional[dict] = None

    def record(self, sample: TelemetrySample) -> None:
        self.buffer.append(sample)
        cutoff = sample.timestamp - self.WINDOW_SECONDS
        while self.buffer and self.buffer[0].timestamp < cutoff:
            self.buffer.popleft()

    def trigger_collision_112(
        self,
        impact_g: float = 6.8,
        speed_at_impact_kmh: Optional[float] = None,
        lat: Optional[float] = None,
        lon: Optional[float] = None,
        location_label: Optional[str] = None,
        nh_avg_speed_kmh: Optional[float] = None,
    ) -> dict:
        """Generate 112 SOS dispatch with GPS and 5-minute pre-crash summary within milliseconds."""
        t0 = time.perf_counter()
        now = time.time()
        samples: List[TelemetrySample] = list(self.buffer)

        if samples:
            speeds = [s.speed_kmh for s in samples]
            peak_speed = round(max(speeds), 1)
            avg_5min_speed = round(sum(speeds) / len(speeds), 1)
            overspeed_samples = sum(1 for s in samples if s.speed_kmh > s.limit_kmh)
            overspeed_pct = round((overspeed_samples / len(samples)) * 100.0, 1)
            hard_brakes = sum(1 for s in samples if s.hard_brake)
            potholes_seen = sum(s.potholes_detected for s in samples)
            last = samples[-1]
            crash_lat = lat if lat is not None else last.lat
            crash_lon = lon if lon is not None else last.lon
            crash_loc = location_label or last.location_label
            impact_speed = round(speed_at_impact_kmh if speed_at_impact_kmh is not None else last.speed_kmh, 1)
            window_covered_sec = round(max(1.0, samples[-1].timestamp - samples[0].timestamp), 1)
        else:
            peak_speed = round(speed_at_impact_kmh or 0.0, 1)
            avg_5min_speed = peak_speed
            overspeed_pct = 0.0
            hard_brakes = 0
            potholes_seen = 0
            crash_lat = lat or 27.1767
            crash_lon = lon or 78.0081
            crash_loc = location_label or "NH-44 Rural Stretch"
            impact_speed = peak_speed
            window_covered_sec = 0.0

        generation_ms = round((time.perf_counter() - t0) * 1000.0, 2)
        maps_url = f"https://maps.google.com/?q={crash_lat:.5f},{crash_lon:.5f}"

        summary_text = (
            f"112 AUTO-SOS | Vehicle {self.vehicle_id} ({self.driver_name}) | "
            f"Impact {impact_g:.1f}G at {impact_speed} km/h near {crash_loc} "
            f"({crash_lat:.5f}, {crash_lon:.5f}). "
            f"5-Min Summary ({window_covered_sec:.0f}s): Avg {avg_5min_speed} km/h, "
            f"Peak {peak_speed} km/h, Overspeed {overspeed_pct}%, "
            f"Hard Brakes: {hard_brakes}, Road Potholes Logged: {potholes_seen}."
        )

        dispatch = {
            "dispatch_id": f"SOS-112-{int(now)}",
            "emergency_number": "112",
            "status": "DISPATCHED",
            "generation_time_ms": generation_ms,
            "timestamp": now,
            "vehicle_id": self.vehicle_id,
            "driver_name": self.driver_name,
            "impact_g_force": round(impact_g, 2),
            "impact_speed_kmh": impact_speed,
            "location": {
                "label": crash_loc,
                "lat": round(crash_lat, 5),
                "lon": round(crash_lon, 5),
                "maps_url": maps_url,
            },
            "five_min_summary": {
                "window_seconds": window_covered_sec,
                "samples_analyzed": len(samples),
                "avg_speed_kmh": avg_5min_speed,
                "peak_speed_kmh": peak_speed,
                "nh_5km_avg_speed_kmh": nh_avg_speed_kmh,
                "overspeed_time_pct": overspeed_pct,
                "hard_braking_events": hard_brakes,
                "potholes_encountered": potholes_seen,
            },
            "summary_text": summary_text,
        }
        self.last_dispatch = dispatch
        return dispatch
