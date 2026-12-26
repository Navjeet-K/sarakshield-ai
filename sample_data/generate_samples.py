"""Generate realistic synthetic rural-highway road frames for the PoC."""

from pathlib import Path
import random
from PIL import Image, ImageDraw, ImageFilter


def _draw_highway_base(width: int = 640, height: int = 360, night: bool = False) -> Image.Image:
    img = Image.new("RGB", (width, height), (14, 22, 38) if night else (115, 165, 215))
    draw = ImageDraw.Draw(img)

    horizon_y = int(height * 0.40)
    # Distant rural trees / terrain
    terrain_color = (18, 28, 22) if night else (68, 102, 54)
    draw.rectangle([0, horizon_y - 18, width, horizon_y], fill=terrain_color)

    # Rural shoulder / verge
    verge_color = (34, 30, 24) if night else (128, 108, 78)
    draw.rectangle([0, horizon_y, width, height], fill=verge_color)

    # Asphalt road polygon (perspective)
    road_color = (42, 46, 52) if night else (76, 80, 86)
    draw.polygon(
        [
            (int(width * 0.38), horizon_y),
            (int(width * 0.62), horizon_y),
            (int(width * 0.96), height),
            (int(width * 0.04), height),
        ],
        fill=road_color,
    )

    # Subtle asphalt texture
    rng = random.Random(42 if not night else 99)
    px = img.load()
    for y in range(horizon_y + 2, height, 2):
        for x in range(0, width, 3):
            r, g, b = px[x, y]
            delta = rng.randint(-5, 5)
            px[x, y] = (max(0, min(255, r + delta)), max(0, min(255, g + delta)), max(0, min(255, b + delta)))

    # Dashed center line & edge lines
    line_color = (220, 220, 200) if not night else (180, 180, 150)
    for i in range(6):
        t1 = i / 6.0
        t2 = (i + 0.45) / 6.0
        y1 = int(horizon_y + (height - horizon_y) * (t1 ** 1.35))
        y2 = int(horizon_y + (height - horizon_y) * (t2 ** 1.35))
        w_line = max(2, int(2 + 6 * t1))
        draw.line([(width // 2, y1), (width // 2, y2)], fill=line_color, width=w_line)

    # Left/right white edge markings
    draw.line([(int(width * 0.39), horizon_y), (int(width * 0.08), height)], fill=line_color, width=3)
    draw.line([(int(width * 0.61), horizon_y), (int(width * 0.92), height)], fill=line_color, width=3)

    if night:
        # Headlight cone brightening near bottom center
        overlay = Image.new("RGB", (width, height), (0, 0, 0))
        odraw = ImageDraw.Draw(overlay)
        odraw.polygon(
            [(width // 2 - 40, horizon_y + 30), (width // 2 + 40, horizon_y + 30), (width - 60, height), (60, height)],
            fill=(32, 34, 24),
        )
        overlay = overlay.filter(ImageFilter.GaussianBlur(18))
        img = Image.blend(img, Image.eval(img, lambda c: min(255, int(c * 1.15))), 0.25)

    return img


def _add_pothole(img: Image.Image, cx: int, cy: int, rx: int, ry: int) -> None:
    draw = ImageDraw.Draw(img)
    # Outer cracked rim
    draw.ellipse([cx - rx - 4, cy - ry - 3, cx + rx + 4, cy + ry + 3], fill=(48, 48, 50))
    # Deep dark hole interior
    draw.ellipse([cx - rx, cy - ry, cx + rx, cy + ry], fill=(16, 17, 20))
    # Inner shadow & water/gravel specular
    draw.ellipse([cx - int(rx * 0.6), cy - int(ry * 0.5), cx + int(rx * 0.5), cy + int(ry * 0.6)], fill=(10, 11, 14))


def generate_all_samples(out_dir: Path) -> None:
    out_dir.mkdir(parents=True, exist_ok=True)

    # 1. Clean NH-44 tarmac
    clean = _draw_highway_base(night=False)
    clean.save(out_dir / "nh_clean_road.png")

    # 2. Single severe pothole ahead
    single = _draw_highway_base(night=False)
    _add_pothole(single, cx=335, cy=255, rx=42, ry=18)
    single.save(out_dir / "nh_single_pothole.png")

    # 3. Damaged rural stretch with multiple potholes
    multi = _draw_highway_base(night=False)
    _add_pothole(multi, cx=260, cy=230, rx=28, ry=13)
    _add_pothole(multi, cx=390, cy=285, rx=48, ry=20)
    multi.save(out_dir / "nh_multi_pothole.png")

    # 4. Night-time low-visibility pothole
    night = _draw_highway_base(night=True)
    _add_pothole(night, cx=315, cy=265, rx=44, ry=19)
    night.save(out_dir / "nh_night_pothole.png")


if __name__ == "__main__":
    generate_all_samples(Path(__file__).parent)
    print("Sample rural highway images generated.")
