"""SarakShield AI — Main application server (API + Smart Speedometer HUD)."""

import base64
import io
import json
import mimetypes
import threading
import time
from http import HTTPStatus
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from typing import Optional
from urllib.parse import urlparse

from PIL import Image

from core.alerts import AlertManager
from core.emergency_112 import Emergency112System, TelemetrySample
from core.nh_corridor import NHCorridorTracker
from sample_data.generate_samples import generate_all_samples
from vision.pothole_detector import detect_potholes

BASE_DIR = Path(__file__).resolve().parent
WEB_DIR = BASE_DIR / "web"
SAMPLE_DIR = BASE_DIR / "sample_data"

ROAD_ZONES = {
    "nh_open": {"label": "NH-44 Open Rural Stretch", "limit_kmh": 80.0},
    "nh_village": {"label": "NH-44 Village Transition Gate", "limit_kmh": 40.0},
    "rural_arterial": {"label": "District Rural Road (MDR)", "limit_kmh": 50.0},
}


class VehicleSession:
    """Thread-safe state for the active vehicle & AI co-pilot."""

    def __init__(self) -> None:
        self.lock = threading.Lock()
        self.corridor = NHCorridorTracker(highway_name="NH-44 (Agra–Gwalior Rural Corridor)", legal_limit_kmh=80.0)
        self.alerts = AlertManager(trusted_name="Priya Sharma (Home)", trusted_phone="+91-98XXX-XX412")
        self.emergency = Emergency112System(vehicle_id="DL-01-AB-4821", driver_name="Aarav Sharma")
        self.zone_key = "nh_open"
        self.speed_kmh = 68.0
        self.lat = 27.17670
        self.lon = 78.00810
        self.pothole_memory = []
        self.last_vision = self._scan_sample("nh_clean_road.png")
        self.screen_alert = {
            "level": "SAFE",
            "headline": "SPEED WITHIN LIMIT",
            "detail": "68 km/h (Limit 80 km/h)",
            "flash": False,
        }
        self._seed_initial_history()

    def _seed_initial_history(self) -> None:
        """Seed 3 minutes of realistic baseline telemetry so 112 5-min summary is immediately rich."""
        now = time.time()
        for i in range(36):
            ts = now - (36 - i) * 5.0
            spd = 70.0 + ((i % 5) - 2) * 2.5
            self.emergency.record(
                TelemetrySample(
                    timestamp=ts,
                    speed_kmh=spd,
                    limit_kmh=80.0,
                    lat=self.lat - (36 - i) * 0.0005,
                    lon=self.lon - (36 - i) * 0.0003,
                    location_label=ROAD_ZONES[self.zone_key]["label"],
                    nh_segment_index=1,
                    potholes_detected=0,
                    hard_brake=False,
                )
            )

    def _scan_sample(self, filename: str) -> dict:
        path = SAMPLE_DIR / filename
        if not path.exists():
            generate_all_samples(SAMPLE_DIR)
        with Image.open(path) as img:
            res = detect_potholes(img)
        res["source"] = filename
        return res

    def tick(self, speed_kmh: float, zone_key: Optional[str] = None, dt_sec: float = 1.0, hard_brake: bool = False) -> dict:
        with self.lock:
            if zone_key and zone_key in ROAD_ZONES:
                self.zone_key = zone_key
                self.corridor.legal_limit_kmh = ROAD_ZONES[zone_key]["limit_kmh"]

            self.speed_kmh = max(0.0, min(180.0, float(speed_kmh)))
            zone = ROAD_ZONES[self.zone_key]
            limit = zone["limit_kmh"]

            # Advance GPS slightly along NH-44 south-east vector
            dist_km = self.speed_kmh * (dt_sec / 3600.0)
            self.lat -= dist_km * 0.0062
            self.lon += dist_km * 0.0041

            seg_report = self.corridor.update(self.speed_kmh, dt_sec)
            if seg_report and seg_report.status == "VIOLATION":
                self.alerts.add_custom_alert(
                    alert_type="NH_5KM_VIOLATION",
                    message=(
                        f"NH 5 km Rule Alert: Segment {seg_report.start_km:.0f}–{seg_report.end_km:.0f} km "
                        f"avg speed was {seg_report.avg_speed_kmh} km/h ({seg_report.trend} vs prev, limit {limit:.0f} km/h)."
                    ),
                    speed_kmh=seg_report.avg_speed_kmh,
                    limit_kmh=limit,
                    location_label=zone["label"],
                    lat=self.lat,
                    lon=self.lon,
                )

            alert_eval = self.alerts.evaluate_speed(
                speed_kmh=self.speed_kmh,
                limit_kmh=limit,
                location_label=zone["label"],
                lat=self.lat,
                lon=self.lon,
            )
            self.screen_alert = alert_eval["screen_alert"]

            self.emergency.record(
                TelemetrySample(
                    timestamp=time.time(),
                    speed_kmh=self.speed_kmh,
                    limit_kmh=limit,
                    lat=self.lat,
                    lon=self.lon,
                    location_label=zone["label"],
                    nh_segment_index=self.corridor.current_segment_index,
                    potholes_detected=self.last_vision.get("pothole_count", 0),
                    hard_brake=hard_brake,
                )
            )
            return self.get_state_unlocked()

    def scan_image(self, sample_name: Optional[str] = None, image_b64: Optional[str] = None) -> dict:
        with self.lock:
            if image_b64:
                raw = image_b64.split(",", 1)[-1]
                img_bytes = base64.b64decode(raw)
                with Image.open(io.BytesIO(img_bytes)) as img:
                    self.last_vision = detect_potholes(img)
                self.last_vision["source"] = "uploaded_frame"
            elif sample_name:
                safe_name = Path(sample_name).name
                self.last_vision = self._scan_sample(safe_name)
            if self.last_vision.get("pothole_count", 0) > 0:
                self.pothole_memory.append({
                    "lat": round(self.lat, 5),
                    "lon": round(self.lon, 5),
                    "zone": ROAD_ZONES[self.zone_key]["label"],
                    "max_depth_cm": self.last_vision.get("max_depth_cm", 0.0),
                    "severity": self.last_vision.get("max_severity", "MODERATE"),
                    "timestamp": time.time(),
                })
                self.pothole_memory = self.pothole_memory[-15:]
            return self.get_state_unlocked()

    def trigger_collision(self, impact_g: float = 6.8) -> dict:
        with self.lock:
            zone = ROAD_ZONES[self.zone_key]
            last_seg = self.corridor.history[-1].avg_speed_kmh if self.corridor.history else self.corridor.current_running_avg_kmh()
            dispatch = self.emergency.trigger_collision_112(
                impact_g=impact_g,
                speed_at_impact_kmh=self.speed_kmh,
                lat=self.lat,
                lon=self.lon,
                location_label=zone["label"],
                nh_avg_speed_kmh=last_seg,
            )
            self.alerts.add_custom_alert(
                alert_type="COLLISION_112",
                message=(
                    f"EMERGENCY 112 CALLED: Collision ({impact_g:.1f}G) at {zone['label']}. "
                    f"GPS {self.lat:.4f}, {self.lon:.4f}. 5-min vehicle summary sent to 112."
                ),
                speed_kmh=self.speed_kmh,
                limit_kmh=zone["limit_kmh"],
                location_label=zone["label"],
                lat=self.lat,
                lon=self.lon,
            )
            return {"dispatch": dispatch, "state": self.get_state_unlocked()}

    def reset(self) -> dict:
        with self.lock:
            self.__init__()
            return self.get_state_unlocked()

    def get_state(self) -> dict:
        with self.lock:
            return self.get_state_unlocked()

    def get_state_unlocked(self) -> dict:
        zone = ROAD_ZONES[self.zone_key]
        return {
            "speed_kmh": round(self.speed_kmh, 1),
            "zone_key": self.zone_key,
            "zone_label": zone["label"],
            "legal_limit_kmh": zone["limit_kmh"],
            "lat": round(self.lat, 5),
            "lon": round(self.lon, 5),
            "screen_alert": self.screen_alert,
            "corridor": self.corridor.snapshot(),
            "vision": self.last_vision,
            "crowdsourced_potholes": self.pothole_memory[-5:],
            "trusted_contact": {
                "name": self.alerts.trusted_name,
                "phone": self.alerts.trusted_phone,
                "recent_alerts": self.alerts.recent_alerts(),
            },
            "emergency_112": self.emergency.last_dispatch,
        }


SESSION = VehicleSession()


class SarakShieldHandler(BaseHTTPRequestHandler):
    """HTTP request handler serving static HUD assets and JSON API."""

    def log_message(self, format: str, *args) -> None:
        return  # Keep console clean

    def _send_json(self, payload: dict, status: int = HTTPStatus.OK) -> None:
        body = json.dumps(payload).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def _read_json_body(self) -> dict:
        length = int(self.headers.get("Content-Length", "0"))
        if length <= 0:
            return {}
        raw = self.rfile.read(length)
        return json.loads(raw.decode("utf-8"))

    def do_GET(self) -> None:
        parsed = urlparse(self.path)
        if parsed.path == "/api/state":
            self._send_json(SESSION.get_state())
            return

        rel = "index.html" if parsed.path in ("/", "") else parsed.path.lstrip("/")
        target = (WEB_DIR / rel).resolve()
        if not str(target).startswith(str(WEB_DIR.resolve())) or not target.is_file():
            self.send_error(HTTPStatus.NOT_FOUND, "Not Found")
            return

        ctype, _ = mimetypes.guess_type(str(target))
        data = target.read_bytes()
        self.send_response(HTTPStatus.OK)
        self.send_header("Content-Type", ctype or "application/octet-stream")
        self.send_header("Content-Length", str(len(data)))
        self.end_headers()
        self.wfile.write(data)

    def do_POST(self) -> None:
        parsed = urlparse(self.path)
        try:
            body = self._read_json_body()
            if parsed.path == "/api/tick":
                state = SESSION.tick(
                    speed_kmh=body.get("speed_kmh", 68.0),
                    zone_key=body.get("zone_key"),
                    dt_sec=float(body.get("dt_sec", 1.0)),
                    hard_brake=bool(body.get("hard_brake", False)),
                )
                self._send_json(state)
            elif parsed.path == "/api/vision/scan":
                state = SESSION.scan_image(
                    sample_name=body.get("sample_name"),
                    image_b64=body.get("image_b64"),
                )
                self._send_json(state)
            elif parsed.path == "/api/emergency/collision":
                result = SESSION.trigger_collision(impact_g=float(body.get("impact_g", 6.8)))
                self._send_json(result)
            elif parsed.path == "/api/reset":
                self._send_json(SESSION.reset())
            else:
                self._send_json({"error": "Unknown endpoint"}, status=HTTPStatus.NOT_FOUND)
        except Exception as exc:
            self._send_json({"error": str(exc)}, status=HTTPStatus.BAD_REQUEST)


def main(host: str = "127.0.0.1", port: int = 8080) -> None:
    generate_all_samples(SAMPLE_DIR)
    server = ThreadingHTTPServer((host, port), SarakShieldHandler)
    print(f"SarakShield AI PoC running at http://{host}:{port}")
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print("\nShutting down SarakShield AI.")
        server.server_close()


if __name__ == "__main__":
    main()
