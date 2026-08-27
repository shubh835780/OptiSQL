"""Generate a professional GitHub profile picture for Shubham Singh.

Outputs:  avatar.png  (1024x1024, PNG, brand-matched to OptiSQL)

Style: clean dark gradient, subtle accent ring, bold "SS" monogram.
Run:  python assets/make_avatar.py
"""

import os

from PIL import Image, ImageDraw, ImageFont

HERE = os.path.dirname(os.path.abspath(__file__))
ASSETS = HERE

# Brand palette (matches OptiSQL)
BG_TOP = (23, 25, 34)      # #171922
BG_BOTTOM = (11, 12, 16)   # #0b0c10
ACCENT = (124, 92, 255)    # #7c5cff
ACCENT2 = (34, 211, 238)   # #22d3ee
TEXT = (229, 231, 235)     # #e5e7eb
MUTED = (156, 163, 175)    # #9ca3af

SIZE = 1024
RADIUS = SIZE // 6         # ring radius


def font(size, bold=False):
    for p in [
        "C:/Windows/Fonts/segoeuib.ttf" if bold else "C:/Windows/Fonts/segoeui.ttf",
        "C:/Windows/Fonts/calibrib.ttf" if bold else "C:/Windows/Fonts/calibri.ttf",
        "C:/Windows/Fonts/arialbd.ttf" if bold else "C:/Windows/Fonts/arial.ttf",
        "C:/Windows/Fonts/DejaVuSans-Bold.ttf" if bold else "C:/Windows/Fonts/DejaVuSans.ttf",
    ]:
        if os.path.exists(p):
            return ImageFont.truetype(p, size)
    return ImageFont.load_default()


def lerp(c1, c2, t):
    return tuple(int(a + (b - a) * t) for a, b in zip(c1, c2))


def main():
    img = Image.new("RGB", (SIZE, SIZE))
    d = ImageDraw.Draw(img)

    # Vertical dark gradient background
    for y in range(SIZE):
        t = y / (SIZE - 1)
        d.line([(0, y), (SIZE, y)], fill=lerp(BG_TOP, BG_BOTTOM, t))

    # Soft glow behind the ring
    glow = Image.new("L", (SIZE, SIZE), 0)
    gd = ImageDraw.Draw(glow)
    gd.ellipse([SIZE / 2 - RADIUS - 60, SIZE / 2 - RADIUS - 60,
                SIZE / 2 + RADIUS + 60, SIZE / 2 + RADIUS + 60],
               fill=70)
    glow = glow.resize((SIZE // 2, SIZE // 2), Image.Resampling.BILINEAR).resize((SIZE, SIZE))
    img = Image.composite(Image.new("RGB", (SIZE, SIZE), ACCENT), img, glow)

    d = ImageDraw.Draw(img)

    # Accent ring
    ring_w = 22
    d.ellipse([SIZE / 2 - RADIUS, SIZE / 2 - RADIUS,
               SIZE / 2 + RADIUS, SIZE / 2 + RADIUS],
              outline=ACCENT, width=ring_w)

    # Outer subtle ring
    d.ellipse([SIZE / 2 - RADIUS - 34, SIZE / 2 - RADIUS - 34,
               SIZE / 2 + RADIUS + 34, SIZE / 2 + RADIUS + 34],
              outline=ACCENT2, width=6)

    # Monogram
    f = font(SIZE // 3, bold=True)
    label = "SS"
    bbox = d.textbbox((0, 0), label, font=f)
    tw, th = bbox[2] - bbox[0], bbox[3] - bbox[1]
    d.text((SIZE / 2 - tw / 2 - bbox[0], SIZE / 2 - th / 2 - bbox[1]),
           label, font=f, fill=TEXT)

    img.save(os.path.join(ASSETS, "avatar.png"), optimize=True)
    print("avatar.png written to", os.path.join(ASSETS, "avatar.png"))


if __name__ == "__main__":
    main()
