"""Generate the OptiSQL Tuner extension icon — a lightning bolt (speed)
breaking out of a database cylinder (SQL), on a dark rounded background.

Outputs:  vscode-extension/assets/icon.png  (256x256 PNG, supersampled from 1024)

Brand palette matches assets/make_avatar.py and make_images.py.
Run:  python assets/make_icon.py
"""

import os

from PIL import Image, ImageDraw, ImageFont

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.normpath(os.path.join(HERE, os.pardir, "vscode-extension", "assets", "icon.png"))

# Brand palette
BG_TOP = (23, 25, 34)      # #171922
BG_BOTTOM = (11, 12, 16)   # #0b0c10
ACCENT = (124, 92, 255)    # #7c5cff  (violet)
ACCENT_DARK = (91, 63, 214)  # deeper violet
CYAN = (34, 211, 238)      # #22d3ee
CYAN_SOFT = (56, 189, 248)  # glow
PANEL = (26, 29, 36)       # #1a1d24

SUPERSAMPLE = 1024
SIZE = 256


def lerp(c1, c2, t):
    return tuple(int(a + (b - a) * t) for a, b in zip(c1, c2))


def rounded_bg(size):
    """Vertical dark gradient + rounded-rect mask, sized `size`."""
    img = Image.new("RGBA", (size, size))
    d = ImageDraw.Draw(img)
    for y in range(size):
        t = y / (size - 1)
        d.line([(0, y), (size, y)], fill=lerp(BG_TOP, BG_BOTTOM, t) + (255,))
    radius = size // 6
    mask = Image.new("L", (size, size), 0)
    ImageDraw.Draw(mask).rounded_rectangle([0, 0, size - 1, size - 1],
                                           radius=radius, fill=255)
    img.putalpha(mask)
    return img


def add_glow(base, cx, cy, r, color, alpha):
    """Draw a soft radial glow centered at (cx, cy) in the same image space."""
    glow = Image.new("L", (base.width, base.height), 0)
    ImageDraw.Draw(glow).ellipse([cx - r, cy - r, cx + r, cy + r], fill=alpha)
    glow = glow.resize((glow.width // 3, glow.height // 3), Image.Resampling.BILINEAR)
    glow = glow.resize((base.width, base.height), Image.Resampling.BILINEAR)
    color_layer = Image.new("RGBA", base.size, color + (255,))
    base.alpha_composite(Image.composite(color_layer, base, glow))


def draw_cylinder(d, cx, top_y, rx, ry, body_h):
    """Database cylinder: top ellipse + body + bottom arc, with a highlight."""
    x0, x1 = cx - rx, cx + rx
    # Body (vertical, slightly darker toward the bottom)
    for y in range(top_y, top_y + body_h):
        t = (y - top_y) / body_h
        d.line([(x0, y), (x1, y)], fill=lerp(ACCENT, ACCENT_DARK, t) + (255,))
    # Bottom arc (lower half of an ellipse)
    d.pieslice([x0, top_y + body_h - ry, x1, top_y + body_h + ry],
               0, 180, fill=ACCENT_DARK + (255,))
    # Top ellipse
    d.ellipse([x0, top_y - ry, x1, top_y + ry], fill=ACCENT + (255,))
    # Curved highlight on the left of the body
    hl = Image.new("L", (base_w, base_h))
    ImageDraw.Draw(hl).pieslice([x0 - 10, top_y - ry, cx, top_y + body_h + ry],
                                90, 270, fill=120)
    return hl


def draw_bolt(d, pts, fill=CYAN, core=None):
    d.polygon(pts, fill=fill + (255,))
    if core:
        d.polygon(pts, outline=core + (255,), width=max(3, SUPERSAMPLE // 170))


def main():
    S = SUPERSAMPLE
    img = rounded_bg(S)

    # Soft violet glow behind the glyph
    add_glow(img, S // 2, int(S * 0.56), int(S * 0.42), ACCENT, 60)

    # ---- Database cylinder (behind the bolt) -------------------------------
    cx = S // 2
    rx = int(S * 0.27)
    ry = int(S * 0.085)
    top_y = int(S * 0.62)
    body_h = int(S * 0.22)
    cyl = Image.new("RGBA", (S, S), (0, 0, 0, 0))
    d = ImageDraw.Draw(cyl)
    hl = draw_cylinder(d, cx, top_y, rx, ry, body_h)
    # apply the highlight subtly
    hl = hl.resize((S // 2, S // 2), Image.Resampling.BILINEAR).resize((S, S))
    white = Image.new("RGBA", (S, S), (255, 255, 255, 255))
    hl_layer = Image.new("RGBA", (S, S), (255, 255, 255, 255))
    hl_layer.putalpha(hl.point(lambda v: v // 6))
    img = Image.alpha_composite(img, cyl)
    img = Image.alpha_composite(img, hl_layer)

    # ---- Lightning bolt (foreground) --------------------------------------
    d = ImageDraw.Draw(img)
    bolt = [
        (int(S * 0.60), int(S * 0.36)),
        (int(S * 0.43), int(S * 0.63)),
        (int(S * 0.54), int(S * 0.63)),
        (int(S * 0.48), int(S * 0.81)),
        (int(S * 0.67), int(S * 0.53)),
        (int(S * 0.55), int(S * 0.53)),
        (int(S * 0.62), int(S * 0.36)),
    ]
    # Cyan glow behind the bolt
    add_glow(img, S // 2 + int(S * 0.02), int(S * 0.56), int(S * 0.30), CYAN, 55)
    d = ImageDraw.Draw(img)
    draw_bolt(d, bolt, fill=(34, 211, 238), core=(147, 245, 255))

    # Downscale with high-quality resampling
    img = img.resize((SIZE, SIZE), Image.Resampling.LANCZOS)

    # Flatten to RGB PNG (no alpha surprises on marketplaces)
    bg = Image.new("RGB", (SIZE, SIZE), BG_BOTTOM)
    bg.paste(img, mask=img.split()[3])
    bg.save(OUT, optimize=True)
    print("icon.png written to", OUT)


if __name__ == "__main__":
    base_w = base_h = SUPERSAMPLE  # used by draw_cylinder
    main()
