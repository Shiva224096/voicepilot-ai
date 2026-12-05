"""Generate PWA PNG icons (192, 512, apple-touch 180) into frontend/public. Requires Pillow."""
from pathlib import Path

from PIL import Image, ImageDraw

OUT = Path(__file__).resolve().parents[2] / "frontend" / "public"


def icon(size: int) -> Image.Image:
    s = size / 512
    img = Image.new("RGBA", (size, size), (40, 53, 147, 255))
    d = ImageDraw.Draw(img)
    d.rounded_rectangle([196 * s, 96 * s, 316 * s, 296 * s], radius=60 * s, fill="white")
    d.arc([146 * s, 140 * s, 366 * s, 360 * s], start=0, end=180, fill="white", width=max(2, int(30 * s)))
    d.line([256 * s, 360 * s, 256 * s, 416 * s], fill="white", width=max(2, int(30 * s)))
    d.line([200 * s, 416 * s, 312 * s, 416 * s], fill="white", width=max(2, int(30 * s)))
    d.ellipse([354 * s, 84 * s, 426 * s, 156 * s], fill=(16, 185, 129, 255))
    return img


for name, size in [("icon-192.png", 192), ("icon-512.png", 512), ("apple-touch-icon.png", 180)]:
    icon(size).save(OUT / name)
    print("wrote", OUT / name)
