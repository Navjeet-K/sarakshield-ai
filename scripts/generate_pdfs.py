"""Generate Card 01 (Idea Submission PDF) and Card 04 (Pitch Deck PDF) using ReportLab."""

from pathlib import Path
from reportlab.lib import colors
from reportlab.lib.pagesizes import A4, landscape
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.units import mm
from reportlab.platypus import Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle
from reportlab.pdfgen import canvas

OUT_DIR = Path(__file__).resolve().parent.parent / "docs"


def build_card_01_pdf(out_path: Path) -> None:
    doc = SimpleDocTemplate(
        str(out_path),
        pagesize=A4,
        leftMargin=18 * mm,
        rightMargin=18 * mm,
        topMargin=16 * mm,
        bottomMargin=16 * mm,
    )
    styles = getSampleStyleSheet()
    title_style = ParagraphStyle(
        "TitleCustom", parent=styles["Heading1"], fontSize=18, textColor=colors.HexColor("#0f172a"), spaceAfter=4
    )
    sub_style = ParagraphStyle(
        "SubCustom", parent=styles["Normal"], fontSize=10, textColor=colors.HexColor("#475569"), spaceAfter=12
    )
    sec_style = ParagraphStyle(
        "SecCustom", parent=styles["Heading2"], fontSize=12, textColor=colors.HexColor("#0369a1"), spaceBefore=8, spaceAfter=3
    )
    body_style = ParagraphStyle(
        "BodyCustom", parent=styles["Normal"], fontSize=10, leading=14, textColor=colors.HexColor("#1e293b")
    )

    sections = [
        ("1. Theme", "Safer Speeds on Rural Roads and Highways."),
        (
            "2. Problem Definition",
            "Rural highways and National Highways experience disproportionately high fatality rates because drivers sustain excessive speeds across unlit stretches, sharp curves, and village transition zones without continuous feedback or accountability. Point speed cameras fail to stop persistent speeding, unseen potholes cause sudden loss of control, and post-crash emergency response is delayed by missing GPS and pre-crash telemetry.",
        ),
        (
            "3. Road Users and Place",
            "Two-wheeler riders, passenger car drivers, commercial truck/bus drivers, and rural pedestrians crossing or walking along National Highways (e.g., NH-44) and rural district roads—especially during night-time, dawn/dusk, and village-approach transition zones.",
        ),
        (
            "4. Proposed Solution",
            "SarakShield AI is a smart speedometer and AI road co-pilot that: (a) scans the road via camera/LiDAR to display pothole/road-hole alerts directly on the speedometer HUD; (b) monitors speed against active NH/rural zone limits and flashes on-screen AI alerts; (c) enforces the 5 km NH average-speed rule by reporting every 5 km whether average speed increased or decreased; (d) notifies a trusted home contact when the driver crosses the speed limit; and (e) automatically dials 112 on collision with GPS coordinates and a 5-minute pre-crash vehicle summary within seconds.",
        ),
        (
            "5. Novelty",
            "Unlike standalone speed-camera apps or basic crash detectors, SarakShield AI unifies three missing layers: (1) 5 km National Highway segment-average speed tracking (preventing 'brake-for-camera, speed-after' behavior), (2) direct speedometer-integrated pothole hazard warnings, and (3) dual social + emergency accountability (real-time trusted family alerts + sub-second 112 dispatch with a 5-minute blackbox telemetry summary).",
        ),
        (
            "6. Road Safety Impact",
            "Target outcome: reduce over-speeding duration on rural NH corridors by 25–35%, cut pothole-induced sudden-swerve crashes, and compress post-crash 112 dispatch time to under 5 seconds (protecting the Golden Hour). Measured via % time spent above legal limit, 5 km segment compliance rate, hazard reaction distance, and 112 SOS generation latency.",
        ),
        (
            "7. Evidence",
            "2024 road-safety data cited in the challenge shows rural areas accounted for 70.8% of road deaths, over-speeding was linked to ~70% of crashes, and National Highways carried 36.6% of deaths on ~31% of accidents—confirming that high-speed severity and rural visibility/enforcement gaps are the primary drivers of fatalities.",
        ),
        (
            "8. Feasibility",
            "Deployed as a smartphone app or low-cost dashcam/OBD unit (~INR 2,500–4,000 per vehicle) with zero expensive roadside infrastructure. Initial adoption through state transport corporations, rural bus/freight fleets, and individual drivers, scaling via NHAI/MoRTH and ERSS-112 integration.",
        ),
    ]

    story = [
        Paragraph("Card 01: Idea Submission — SarakShield AI", title_style),
        Paragraph("Rural Highway Smart Speedometer · NH 5 km Avg Speed Tracker · Auto-112 SOS", sub_style),
    ]
    for heading, text in sections:
        story.append(Paragraph(heading, sec_style))
        story.append(Paragraph(text, body_style))
    doc.build(story)


def build_card_04_pitch_deck(out_path: Path) -> None:
    page_w, page_h = landscape(A4)
    c = canvas.Canvas(str(out_path), pagesize=(page_w, page_h))

    slides = [
        (
            "SarakShield AI",
            "Smart Speedometer, NH 5 km Average Speed Co-Pilot & Auto-112 SOS",
            [
                "Theme: Safer Speeds on Rural Roads and Highways",
                "70.8% of road deaths occur in rural areas | ~70% linked to over-speeding",
                "NHs carry 36.6% of deaths on ~31% of accidents",
            ],
        ),
        (
            "1. Novelty — What Is New & Why It Matters",
            "Three safety layers unified in one zero-infrastructure co-pilot",
            [
                "• 5 km NH Average-Speed Rule: Tracks every 5 km segment and shows whether avg speed INCREASED or DECREASED—stopping 'brake-for-camera' speeding.",
                "• Speedometer-Native Pothole Alerts: Camera/LiDAR vision puts road-hole distance & severity directly on the speedometer HUD.",
                "• Dual Accountability: Instant Trusted Home Contact alert on overspeed + sub-second 112 Auto-SOS with a 5-minute pre-crash summary.",
            ],
        ),
        (
            "2. The Solution — How It Works & Who Uses It",
            "Built for two-wheelers, cars, rural buses, and highway freight",
            [
                "• Driver HUD: Live speedometer gauge with zone limits (NH 80 / Village 40 km/h) + pothole distance & depth (~cm) + crowdsourced hazard map.",
                "• Smart Family Link: 8s driver grace window on moderate overspeed; notifies Trusted Home Contact if ignored or severe.",
                "• 112 Blackbox Engine: 15s false-alarm cancel countdown on impact; auto-dispatches GPS + 5-min pre-crash summary in < 1 ms.",
            ],
        ),
        (
            "3. Current Stage — Working Software PoC",
            "Reproducible, tested, and ready for live demonstration",
            [
                "• Working Python + Web HUD PoC with real CPU computer-vision pothole detection (day & night road frames + custom photo upload).",
                "• Live NH 5 km corridor simulator, Trusted Contact alert feed, and 112 Auto-SOS 5-minute summary generator.",
                "• Verified with automated unit tests (4/4 passing) and end-to-end HTTP API smoke tests (0.11 ms 112 dispatch).",
            ],
        ),
        (
            "4. Road Safety Impact — Measurable Outcomes",
            "Attacking both crash prevention and post-crash Golden Hour survival",
            [
                "• Target Outcome 1: 25–35% reduction in sustained over-speeding along rural National Highway corridors.",
                "• Target Outcome 2: Early warning (10–40 m) ahead of severe potholes and unlit village transition gates.",
                "• Target Outcome 3: < 5 sec automated 112 emergency dispatch with exact GPS and 5-minute pre-crash context.",
            ],
        ),
        (
            "5. Feasibility, Cost & Business Model",
            "20x cheaper than highway gantries (~INR 300 app / ~INR 3,500 fleet kit)",
            [
                "• Per-Vehicle & Per-State Cost: INR 0–300 (smartphone tier) or INR 3,500/kit (fleet). ~INR 52–55L for a 1,000-bus state pilot; ~INR 6.5 Cr full state.",
                "• Competitive Edge: Combines prevention + survival (Google Maps, fixed cameras, and Apple eCall each solve only one piece).",
                "• Revenue: INR 120/vehicle/month B2B fleet SaaS + B2G pothole heatmaps + safe-driver insurance discounts (core 112/HUD stays free).",
            ],
        ),
        (
            "6. Scalability — Beyond One Road or District",
            "Designed to scale across India's 1.46 lakh km National Highway network",
            [
                "• Hardware-agnostic software: Runs on existing Android devices and standard dashcams.",
                "• Geofenced speed-limit database scales to any NH, State Highway, or District Rural Road.",
                "• Aggregated anonymized pothole & overspeed heatmaps help NHAI/PWD prioritize low-cost road repairs.",
            ],
        ),
        (
            "7. Team",
            "Focused on practical, high-impact rural road safety engineering",
            [
                "• Product & Domain Lead: Problem definition, rural NH safety workflow, field-oriented UX, and demo.",
                "• Core Engineering: Computer-vision pothole detector, NH 5 km average-speed engine, 112 blackbox & HUD.",
            ],
        ),
        (
            "8. Roadmap — Next Steps & Support Needed",
            "From working PoC to highway pilot",
            [
                "• Phase 1 (Months 1–2): Train quantized YOLOv8n pothole model on Indian NH dashcam datasets; build Android client.",
                "• Phase 2 (Months 3–4): Integrate ERSS-112 API & SMS gateway for live trusted-contact and emergency dispatch.",
                "• Support Needed: Access to NH-44 blackspot crash/speed datasets and a 50-vehicle state/fleet pilot partner.",
            ],
        ),
    ]

    for idx, (title, subtitle, bullets) in enumerate(slides, start=1):
        # Dark slate header & clean light body
        c.setFillColor(colors.HexColor("#0b1120"))
        c.rect(0, 0, page_w, page_h, fill=1, stroke=0)

        # Top accent bar
        c.setFillColor(colors.HexColor("#0284c7"))
        c.rect(0, page_h - 10 * mm, page_w, 10 * mm, fill=1, stroke=0)

        c.setFillColor(colors.white)
        c.setFont("Helvetica-Bold", 24)
        c.drawString(22 * mm, page_h - 32 * mm, title)

        c.setFillColor(colors.HexColor("#38bdf8"))
        c.setFont("Helvetica", 13)
        c.drawString(22 * mm, page_h - 43 * mm, subtitle)

        # Card panel for bullets
        c.setFillColor(colors.HexColor("#111827"))
        c.setStrokeColor(colors.HexColor("#1f2937"))
        c.roundRect(20 * mm, 24 * mm, page_w - 40 * mm, page_h - 76 * mm, 8, fill=1, stroke=1)

        y = page_h - 65 * mm
        c.setFillColor(colors.HexColor("#e2e8f0"))
        c.setFont("Helvetica", 13)
        for b in bullets:
            # Simple word wrap at ~88 chars
            words = b.split(" ")
            line = ""
            for w in words:
                if len(line) + len(w) + 1 > 86:
                    c.drawString(28 * mm, y, line)
                    y -= 8 * mm
                    line = "   " + w
                else:
                    line = (line + " " + w).strip() if not line.startswith("   ") else line + " " + w
            if line:
                c.drawString(28 * mm, y, line)
                y -= 13 * mm

        # Footer
        c.setFillColor(colors.HexColor("#94a3b8"))
        c.setFont("Helvetica", 9)
        c.drawString(22 * mm, 12 * mm, "SarakShield AI — Safer Speeds on Rural Roads and Highways")
        c.drawRightString(page_w - 22 * mm, 12 * mm, f"Slide {idx} / {len(slides)}")
        c.showPage()

    c.save()


if __name__ == "__main__":
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    build_card_01_pdf(OUT_DIR / "Card_01_Idea_Submission.pdf")
    build_card_04_pitch_deck(OUT_DIR / "Card_04_Pitch_Deck.pdf")
    print("Generated Card_01_Idea_Submission.pdf and Card_04_Pitch_Deck.pdf")
