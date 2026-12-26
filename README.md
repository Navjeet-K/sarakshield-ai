# SarakShield AI — Rural Highway Smart Speedometer & 112 Co-Pilot

> **Card 02 Proof of Concept (PoC)** for the Online Road Safety Hackathon.

---

## 1. Theme and Problem
**Theme:** Safer Speeds on Rural Roads and Highways.

In 2024, rural areas accounted for **70.8% of road deaths**, over-speeding was linked to **~70% of crashes**, and National Highways carried **36.6% of deaths** on ~31% of accidents. Drivers on high-speed rural highways frequently miss unlit potholes/road holes, exceed speed limits without immediate accountability, brake only briefly for point speed cameras instead of maintaining safe average speeds, and lose critical "Golden Hour" minutes after a crash because emergency services lack instant GPS and pre-crash telemetry.

## 2. Solution Overview
**SarakShield AI** is a low-cost, software-first smart speedometer and AI co-pilot for drivers, two-wheeler riders, and commercial/rural fleets:
- **Pothole / Road-Hole HUD Alerts + Depth & Crowdsourced Map:** Uses camera/LiDAR-ready computer vision to detect road holes ahead, estimate distance (m) and relative depth (cm), flash warnings directly on the speedometer, and log hazards to a crowdsourced map for upcoming vehicles.
- **AI Speed Monitor & Screen Alert:** Continuously checks instantaneous speed against the active road zone (NH Open `80 km/h`, Village Gate `40 km/h`, Rural MDR `50 km/h`) and shows tiered on-screen warnings.
- **NH 5 km Average Speed Rule Tracker:** Computes the vehicle's average speed across every **5 km National Highway segment**, reporting at each 5 km milestone whether average speed **increased or decreased** and whether it complied with the legal NH limit.
- **Trusted Home Contact Smart Escalation:** Gives the driver an 8-second on-screen grace window on moderate overspeeding, and notifies a trusted family member / home contact if they ignore the warning, severely overspeed, or violate the 5 km NH rule.
- **Auto-112 Emergency SOS + 15s False-Alarm Cancel + 5-Minute Summary:** On collision impact, starts a 15-second "I AM SAFE — CANCEL 112" countdown to prevent false alarms; if uncancelled, automatically dials **112**, shares exact GPS coordinates, and transmits a **5-minute pre-crash vehicle summary** within milliseconds.

## 3. How It Works
1. **Vision Pipeline (`vision/pothole_detector.py`):** Processes road frames (480×270 ROI), normalizes local asphalt illumination, detects dark depressions with rim gradients, estimates distance in meters, and pushes bounding boxes + HUD alerts to the speedometer.
2. **NH 5 km Corridor Engine (`core/nh_corridor.py`):** Accumulates distance and elapsed time per 5.0 km NH segment, emits a `SegmentReport` with delta vs. the previous 5 km segment (`INCREASED`, `DECREASED`, `STEADY`), and flags `VIOLATION` vs. `COMPLIANT`.
3. **Speed & Trusted Contact Manager (`core/alerts.py`):** Evaluates instantaneous speed, updates the HUD banner (`SAFE`, `CAUTION`, `OVERSPEED`), and dispatches cooldown-guarded SMS-style alerts to the trusted home contact.
4. **112 Blackbox & SOS Engine (`core/emergency_112.py`):** Maintains a rolling 300-second (5-minute) telemetry ring buffer (`TelemetrySample`) and generates a structured 112 dispatch packet (GPS + peak/avg speed, overspeed %, hard brakes, potholes) in `< 1 ms`.
5. **Web HUD (`web/`):** Serves a real-time automotive dashboard over Python's `ThreadingHTTPServer` (`app.py`).

## 4. Setup and Run
**Prerequisites:** Python 3.10+ (tested on Python 3.14.3).

```bash
# 1. Install lightweight dependencies
pip install -r requirements.txt

# 2. Run unit tests (4 tests covering 5km tracker, alerts, 112 summary, and CV pothole detector)
python -m unittest discover -s tests -v

# 3. Start the SarakShield AI server
python app.py
```
Open **http://127.0.0.1:8080** in your browser.
- Use the **Speed Slider** and **Active Road Zone** dropdown to test speed alerts and Trusted Home Contact notifications.
- Click **+2.5 km Jump** twice to cross the **5 km NH milestone** and view the average-speed increase/decrease report.
- Switch between **Clean NH**, **Single Pothole**, **Damaged Stretch**, **Night Pothole**, or **Upload Photo** to test live pothole detection on the speedometer HUD.
- Click **Simulate Collision (112)** to trigger the automatic 112 SOS and inspect the 5-minute pre-crash summary.

## 5. Data or Components
- **Software Stack:** Python 3, `numpy`, `pillow`, `reportlab` (for generating Card 01 & Card 04 PDFs), HTML5/CSS3/Vanilla JS.
- **Sample Road Dataset (`sample_data/`):** Programmatically generated daytime, multi-pothole, and night-time rural highway frames (`nh_clean_road.png`, `nh_single_pothole.png`, `nh_multi_pothole.png`, `nh_night_pothole.png`), plus support for any user-uploaded road image.
- **Target Hardware (Deployment):** Existing Android smartphone / dashcam (~₹2,500–₹4,000) or fleet OBD-II + GPS unit; zero roadside infrastructure required.

## 6. Results
- **Unit Tests:** All 4 automated tests in `tests/test_core.py` pass (`python -m unittest discover -s tests -v` in `0.64s`).
- **Live API Smoke Test:** Verified `/api/state`, `/api/tick` (5 km segment completion), and `/api/emergency/collision` (`112: DISPATCHED` in `0.11 ms`).
- **Where It Fails / Known Limitations:**
  - *Vision:* Classical contrast/gradient pothole detection can produce false positives on sharp tree shadows or wet/tar-patched roads and false negatives in heavy fog or glare; production deployment should swap in a quantized YOLOv8n/MobileNet-SSD model trained on Indian highway pothole datasets.
  - *Notifications & 112:* SMS to trusted contacts and 112 dialing are simulated locally in the PoC and require carrier/ERSS-112 API integration for field deployment.

## 7. Demo and Pitch Links
- **Demo Video (Card 03, ≤ 2 min):** `<ADD_GOOGLE_DRIVE_DEMO_VIDEO_LINK>`
- **Pitch Deck (Card 04, PDF ≤ 50 MB):** `docs/Card_04_Pitch_Deck.pdf` (`<ADD_GOOGLE_DRIVE_PITCH_LINK>`)
- **Idea Submission (Card 01):** `docs/Card_01_Idea_Submission.pdf`

## 8. Team
- **Team Member 1:** `<Navjeet Kumar>` — Product Concept, Road Safety Domain Design, Testing & Demo
- **AI Engineering Support:** SarakShield AI PoC Implementation (Vision, 5 km NH Corridor Engine, 112 Blackbox & HUD)
