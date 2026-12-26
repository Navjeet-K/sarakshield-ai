"""Speed monitoring and Trusted Home Contact notification dispatcher."""

from dataclasses import dataclass, asdict
from typing import List, Optional
import time


@dataclass
class TrustedContactAlert:
    """Notification sent to a trusted family member / home contact."""

    alert_id: str
    recipient_name: str
    recipient_phone: str
    alert_type: str  # "OVERSPEED", "NH_5KM_VIOLATION", "COLLISION_112"
    message: str
    speed_kmh: float
    limit_kmh: float
    location_label: str
    lat: float
    lon: float
    timestamp: float

    def to_dict(self) -> dict:
        return asdict(self)


class AlertManager:
    """Evaluates speed thresholds and dispatches cooldown-guarded trusted-contact alerts."""

    def __init__(
        self,
        trusted_name: str = "Home (Priya Sharma)",
        trusted_phone: str = "+91-98XXX-XX412",
        overspeed_cooldown_sec: float = 12.0,
        overspeed_grace_sec: float = 8.0,
    ):
        self.trusted_name = trusted_name
        self.trusted_phone = trusted_phone
        self.overspeed_cooldown_sec = overspeed_cooldown_sec
        self.overspeed_grace_sec = overspeed_grace_sec
        self._overspeed_started_ts: Optional[float] = None
        self._last_overspeed_alert_ts: float = 0.0
        self._counter: int = 0
        self.alerts: List[TrustedContactAlert] = []

    def evaluate_speed(
        self,
        speed_kmh: float,
        limit_kmh: float,
        location_label: str,
        lat: float,
        lon: float,
        now_ts: Optional[float] = None,
    ) -> dict:
        """Return screen alert state and optionally emit a trusted-contact notification."""
        now = now_ts if now_ts is not None else time.time()
        excess = speed_kmh - limit_kmh

        if excess <= 0:
            self._overspeed_started_ts = None
            screen_state = {
                "level": "SAFE",
                "headline": "SPEED WITHIN LIMIT",
                "detail": f"{speed_kmh:.0f} km/h (Limit {limit_kmh:.0f} km/h)",
                "flash": False,
            }
        elif excess <= max(5.0, limit_kmh * 0.10):
            if self._overspeed_started_ts is None:
                self._overspeed_started_ts = now
            screen_state = {
                "level": "CAUTION",
                "headline": "APPROACHING OVER-SPEED",
                "detail": f"Slow down: +{excess:.0f} km/h above {limit_kmh:.0f} km/h limit",
                "flash": False,
            }
        else:
            if self._overspeed_started_ts is None:
                self._overspeed_started_ts = now
            elapsed_over = now - self._overspeed_started_ts
            remaining_grace = max(0, int(round(self.overspeed_grace_sec - elapsed_over)))
            grace_note = (
                f" | Home alert in {remaining_grace}s"
                if (excess <= 20.0 and remaining_grace > 0)
                else " | Home Contact Notified"
            )
            screen_state = {
                "level": "OVERSPEED",
                "headline": "OVER-SPEEDING ALERT!",
                "detail": f"AI Speed Control: {speed_kmh:.0f} km/h in {limit_kmh:.0f} km/h zone{grace_note}",
                "flash": True,
            }

        dispatched: Optional[TrustedContactAlert] = None
        grace_elapsed = self._overspeed_started_ts is not None and (now - self._overspeed_started_ts) >= self.overspeed_grace_sec
        severe_overspeed = excess > 20.0
        if excess > 2.0 and (severe_overspeed or grace_elapsed) and (now - self._last_overspeed_alert_ts) >= self.overspeed_cooldown_sec:
            self._last_overspeed_alert_ts = now
            self._counter += 1
            dispatched = TrustedContactAlert(
                alert_id=f"ALT-{self._counter:04d}",
                recipient_name=self.trusted_name,
                recipient_phone=self.trusted_phone,
                alert_type="OVERSPEED",
                message=(
                    f"SarakShield Alert: Vehicle crossed {limit_kmh:.0f} km/h limit "
                    f"(driving at {speed_kmh:.0f} km/h) near {location_label}. "
                    f"GPS: {lat:.4f}, {lon:.4f}"
                ),
                speed_kmh=round(speed_kmh, 1),
                limit_kmh=round(limit_kmh, 1),
                location_label=location_label,
                lat=lat,
                lon=lon,
                timestamp=now,
            )
            self.alerts.append(dispatched)

        return {
            "screen_alert": screen_state,
            "trusted_alert_sent": dispatched.to_dict() if dispatched else None,
        }

    def add_custom_alert(
        self,
        alert_type: str,
        message: str,
        speed_kmh: float,
        limit_kmh: float,
        location_label: str,
        lat: float,
        lon: float,
    ) -> TrustedContactAlert:
        self._counter += 1
        alert = TrustedContactAlert(
            alert_id=f"ALT-{self._counter:04d}",
            recipient_name=self.trusted_name,
            recipient_phone=self.trusted_phone,
            alert_type=alert_type,
            message=message,
            speed_kmh=round(speed_kmh, 1),
            limit_kmh=round(limit_kmh, 1),
            location_label=location_label,
            lat=lat,
            lon=lon,
            timestamp=time.time(),
        )
        self.alerts.append(alert)
        return alert

    def recent_alerts(self, limit: int = 8) -> List[dict]:
        return [a.to_dict() for a in reversed(self.alerts[-limit:])]
