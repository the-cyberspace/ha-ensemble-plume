#!/usr/bin/env python3
"""Draw the brand icon and logo (a temperature fan chart).

Usage: python3 scripts/make_brand.py  (needs Pillow)
"""

import math
import pathlib

from PIL import Image, ImageDraw, ImageFont

OUT = (
    pathlib.Path(__file__).resolve().parent.parent
    / "custom_components"
    / "ensemble_plume"
    / "brand"
)
S = 4  # supersampling


def fan(draw, x0, y0, w, h, dark):
    n = 60
    xs = [x0 + w * i / (n - 1) for i in range(n)]
    mid = [
        y0 + h * (0.55 - 0.18 * math.sin(i / (n - 1) * math.pi * 1.6)) for i in range(n)
    ]
    spread = [h * (0.04 + 0.30 * (i / (n - 1)) ** 1.4) for i in range(n)]
    outer = (120, 170, 235, 255) if not dark else (90, 140, 210, 255)
    inner = (40, 110, 210, 255) if not dark else (110, 165, 240, 255)
    line = (230, 90, 30, 255)
    draw.polygon(
        [(x, m - s) for x, m, s in zip(xs, mid, spread, strict=True)]
        + [(x, m + s) for x, m, s in reversed(list(zip(xs, mid, spread, strict=True)))],
        fill=outer,
    )
    draw.polygon(
        [(x, m - s * 0.45) for x, m, s in zip(xs, mid, spread, strict=True)]
        + [
            (x, m + s * 0.45)
            for x, m, s in reversed(list(zip(xs, mid, spread, strict=True)))
        ],
        fill=inner,
    )
    draw.line(
        list(zip(xs, mid, strict=True)),
        fill=line,
        width=max(int(h * 0.045), 2),
        joint="curve",
    )


def icon(size, dark):
    img = Image.new("RGBA", (size * S, size * S), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    p = size * S * 0.06
    fan(d, p, p, size * S - 2 * p, size * S - 2 * p, dark)
    return img.resize((size, size), Image.LANCZOS)


def logo(height, dark):
    w = height * 4
    img = Image.new("RGBA", (w * S, height * S), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    fan(
        d,
        height * S * 0.05,
        height * S * 0.05,
        height * S * 0.9,
        height * S * 0.9,
        dark,
    )
    try:
        font = ImageFont.truetype("DejaVuSans-Bold.ttf", int(height * S * 0.36))
    except OSError:
        font = ImageFont.load_default(size=int(height * S * 0.36))
    color = (40, 40, 40, 255) if not dark else (235, 235, 235, 255)
    d.text(
        (height * S * 1.1, height * S * 0.5),
        "Ensemble plume",
        font=font,
        fill=color,
        anchor="lm",
    )
    img = img.resize((w, height), Image.LANCZOS)
    # trim the empty width; the height must stay (hassfest checks it)
    box = img.getbbox()
    return img.crop((box[0], 0, box[2], height))


OUT.mkdir(parents=True, exist_ok=True)
for dark in (False, True):
    pre = "dark_" if dark else ""
    icon(256, dark).save(OUT / f"{pre}icon.png", optimize=True)
    icon(512, dark).save(OUT / f"{pre}icon@2x.png", optimize=True)
    logo(128, dark).save(OUT / f"{pre}logo.png", optimize=True)
    logo(256, dark).save(OUT / f"{pre}logo@2x.png", optimize=True)
print("brand images written to", OUT)
