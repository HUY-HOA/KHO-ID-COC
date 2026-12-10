#!/usr/bin/env python3
"""Build deterministic raster icons for the installable community PWA."""
from __future__ import annotations

from pathlib import Path
from PIL import Image, ImageDraw

ROOT = Path(__file__).resolve().parents[1]
OUTPUTS = {
    192: ROOT / "docs" / "community" / "icon-192.png",
    512: ROOT / "docs" / "community" / "icon-512.png",
}


def render_icon(size: int) -> Image.Image:
    image = Image.new("RGBA", (size, size), (11, 16, 32, 255))
    draw = ImageDraw.Draw(image)

    margin = round(size * 0.08)
    draw.rounded_rectangle(
        (margin, margin, size - margin, size - margin),
        radius=round(size * 0.18),
        fill=(241, 184, 75, 255),
    )

    center = size // 2
    radius = round(size * 0.25)
    thickness = round(size * 0.085)

    draw.ellipse(
        (center - radius, center - radius, center + radius, center + radius),
        fill=(23, 36, 58, 255),
    )
    inner = radius - thickness
    draw.ellipse(
        (center - inner, center - inner, center + inner, center + inner),
        fill=(241, 184, 75, 255),
    )

    # Open the ring on the right to form a C and add three archive/index bars.
    draw.rectangle(
        (center, center - round(size * 0.13), center + radius + 2, center + round(size * 0.13)),
        fill=(241, 184, 75, 255),
    )
    for y0, y1, end in (
        (-0.09, -0.04, 0.11),
        (-0.025, 0.025, 0.15),
        (0.04, 0.09, 0.11),
    ):
        draw.rounded_rectangle(
            (
                center - round(size * 0.01),
                center + round(size * y0),
                center + round(size * end),
                center + round(size * y1),
            ),
            radius=max(1, round(size * 0.02)),
            fill=(23, 36, 58, 255),
        )

    return image


def main() -> None:
    for size, path in OUTPUTS.items():
        path.parent.mkdir(parents=True, exist_ok=True)
        with render_icon(size) as image:
            image.save(path, format="PNG", optimize=True)
        with Image.open(path) as saved:
            if saved.format != "PNG" or saved.size != (size, size):
                raise SystemExit(f"Invalid PWA icon output: {path}")
            saved.verify()
        print(f"{path.relative_to(ROOT)}: {size}x{size}, {path.stat().st_size} bytes")


if __name__ == "__main__":
    main()
