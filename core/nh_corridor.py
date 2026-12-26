"""National Highway 5 km average-speed corridor tracker."""

from dataclasses import dataclass, asdict
from typing import List, Optional
import time


@dataclass
class SegmentReport:
    """Summary emitted every time the vehicle crosses a 5.0 km NH segment."""

    segment_index: int
    start_km: float
    end_km: float
    highway_name: str
    legal_limit_kmh: float
    avg_speed_kmh: float
    previous_avg_kmh: Optional[float]
    delta_kmh: Optional[float]
    trend: str  # "INCREASED", "DECREASED", "STEADY", or "BASELINE"
    status: str  # "COMPLIANT" or "VIOLATION"
    duration_sec: float
    timestamp: float

    def to_dict(self) -> dict:
        return asdict(self)


class NHCorridorTracker:
    """Tracks distance and time across 5 km National Highway segments."""

    SEGMENT_LENGTH_KM = 5.0

    def __init__(self, highway_name: str = "NH-44 (Rural Corridor)", legal_limit_kmh: float = 80.0):
        self.highway_name = highway_name
        self.legal_limit_kmh = legal_limit_kmh
        self.total_distance_km: float = 0.0
        self.segment_distance_km: float = 0.0
        self.segment_elapsed_sec: float = 0.0
        self.current_segment_index: int = 1
        self.last_segment_avg_kmh: Optional[float] = None
        self.history: List[SegmentReport] = []

    def reset(self, highway_name: Optional[str] = None, legal_limit_kmh: Optional[float] = None) -> None:
        if highway_name:
            self.highway_name = highway_name
        if legal_limit_kmh is not None:
            self.legal_limit_kmh = legal_limit_kmh
        self.total_distance_km = 0.0
        self.segment_distance_km = 0.0
        self.segment_elapsed_sec = 0.0
        self.current_segment_index = 1
        self.last_segment_avg_kmh = None
        self.history.clear()

    def update(self, speed_kmh: float, dt_sec: float) -> Optional[SegmentReport]:
        """Advance telemetry by dt_sec at speed_kmh; returns SegmentReport when 5 km is crossed."""
        if dt_sec <= 0:
            return None

        dist_step_km = max(0.0, speed_kmh) * (dt_sec / 3600.0)
        self.total_distance_km += dist_step_km
        self.segment_distance_km += dist_step_km
        self.segment_elapsed_sec += dt_sec

        if self.segment_distance_km < self.SEGMENT_LENGTH_KM:
            return None

        # Compute exact average speed for the completed 5 km segment
        hours = max(self.segment_elapsed_sec / 3600.0, 1e-6)
        avg_speed = round(self.segment_distance_km / hours, 1)

        if self.last_segment_avg_kmh is None:
            delta = None
            trend = "BASELINE"
        else:
            delta = round(avg_speed - self.last_segment_avg_kmh, 1)
            if delta > 0.5:
                trend = "INCREASED"
            elif delta < -0.5:
                trend = "DECREASED"
            else:
                trend = "STEADY"

        status = "VIOLATION" if avg_speed > self.legal_limit_kmh else "COMPLIANT"
        start_km = round((self.current_segment_index - 1) * self.SEGMENT_LENGTH_KM, 1)
        end_km = round(self.current_segment_index * self.SEGMENT_LENGTH_KM, 1)

        report = SegmentReport(
            segment_index=self.current_segment_index,
            start_km=start_km,
            end_km=end_km,
            highway_name=self.highway_name,
            legal_limit_kmh=self.legal_limit_kmh,
            avg_speed_kmh=avg_speed,
            previous_avg_kmh=self.last_segment_avg_kmh,
            delta_kmh=delta,
            trend=trend,
            status=status,
            duration_sec=round(self.segment_elapsed_sec, 1),
            timestamp=time.time(),
        )

        self.history.append(report)
        self.last_segment_avg_kmh = avg_speed
        self.current_segment_index += 1
        # Carry over any slight distance overshoot cleanly
        overshoot_km = max(0.0, self.segment_distance_km - self.SEGMENT_LENGTH_KM)
        self.segment_distance_km = overshoot_km
        self.segment_elapsed_sec = (overshoot_km / max(speed_kmh, 1.0)) * 3600.0 if speed_kmh > 0 else 0.0
        return report

    def current_running_avg_kmh(self) -> float:
        if self.segment_elapsed_sec <= 0.1:
            return 0.0
        return round(self.segment_distance_km / (self.segment_elapsed_sec / 3600.0), 1)

    def snapshot(self) -> dict:
        return {
            "highway_name": self.highway_name,
            "legal_limit_kmh": self.legal_limit_kmh,
            "total_distance_km": round(self.total_distance_km, 2),
            "current_segment_index": self.current_segment_index,
            "segment_distance_km": round(self.segment_distance_km, 2),
            "segment_target_km": self.SEGMENT_LENGTH_KM,
            "segment_progress_pct": round(min(100.0, (self.segment_distance_km / self.SEGMENT_LENGTH_KM) * 100.0), 1),
            "running_avg_kmh": self.current_running_avg_kmh(),
            "last_segment": self.history[-1].to_dict() if self.history else None,
            "history": [r.to_dict() for r in self.history[-6:]],
        }
