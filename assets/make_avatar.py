"""Generate a sleek futuristic cyberpunk avatar for Shubham Singh.

Prompt reference: "A sleek futuristic avatar of a tech agent, glowing neon blue
and purple accents, abstract digital code patterns in the background,
minimalist cyberpunk style, sharp geometric shapes, professional yet creative."

Outputs:  assets/avatar.png  (1024x1024, brand-matched to OptiSQL)

Style: dark gradient, angular hexagonal visor/mask motif with neon cyan +
violet glow, faint code/scanline texture. Built purely with PIL (procedural),
so no external image model is needed.
Run:  python assets/make_avatar.py
"""

import math
import os
import random

from PIL import Image, ImageDraw, ImageFont

HERE = os.path.dirname(os.path.abspath(__file__))
ASSETS = HERE
OUT = os.path.join(ASSETS, "avatar.png")

SIZE = 1024
SEED = 7

# Neon cyberpunk palette
BG_TOP = (14, 16, 26)       # #0e101a
BG_MID = (20, 18, 38)       # #141226
BG_BOTTOM = (6, 7, 12)      # #06070c
VIOLET = (124, 92, 255)     # #7c5cff
VIOLET_HOT = (168, 85, 247) # #a855f7
CYAN = (34, 211, 238)       # #22d3ee
CYAN_BRIGHT = (147, 245, 255)  # #93f5ff
PURPLE_DEEP = (58, 34, 122)  # #3a227a
TEXT = (229, 231, 235)      # #e5e7eb
MUTED = (148, 163, 184)     # #94a3b8


def font(size, bold=False):
    for p in [
        "C:/Windows/Fonts/segoeuib.ttf" if bold else "C:/Windows/Fonts/segoeui.ttf",
        "C:/Windows/Fonts/arialbd.ttf" if bold else "C:/Windows/Fonts/arial.ttf",
        "C:/Windows/Fonts/DejaVuSans-Bold.ttf" if bold else "C:/Windows/Fonts/DejaVuSans.ttf",
    ]:
        if os.path.exists(p):
            return ImageFont.truetype(p, size)
    return ImageFont.load_default()


def lerp(c1, c2, t):
    return tuple(int(a + (b - a) * t) for a, b in zip(c1, c2))


def vertical_gradient(size, top, mid, bottom):
    img = Image.new("RGB", (size, size))
    d = ImageDraw.Draw(img)
    h = size - 1
    for y in range(size):
        t = y / h
        if t < 0.5:
            c = lerp(top, mid, t * 2)
        else:
            c = lerp(mid, bottom, (t - 0.5) * 2)
        d.line([(0, y), (size, y)], fill=c)
    return img


def glow_layer(size, cx, cy, r, strength):
    """Return a soft radial alpha 'L' image centered at (cx,cy)."""
    glow = Image.new("L", (size, size), 0)
    ImageDraw.Draw(glow).ellipse([cx - r, cy - r, cx + r, cy + r], fill=strength)
    glow = glow.resize((size // 4, size // 4), Image.Resampling.BILINEAR)
    return glow.resize((size, size), Image.Resampling.BILINEAR)


def poly(d, pts, fill=None, outline=None, width=1):
    if fill:
        d.polygon(pts, fill=fill)
    if outline:
        d.line(pts + [pts[0]], fill=outline, width=width)


def translate(pts, dx, dy):
    return [(x + dx, y + dy) for x, y in pts]


def scale_about(pts, cx, cy, s):
    return [(cx + (x - cx) * s, cy + (y - cy) * s) for x, y in pts]


def add_code_texture(img, d, rng):
    """Faint binary / angle-bracket code lines sprinkled in the background."""
    symbols = ["01", "10", "110", "001", "{", "}", "&&", "||", "</>", "0101", "1010"]
    f_small = font(22, bold=False)
    f_tiny = font(16, bold=False)
    for _ in range(90):
        x = rng.randint(0, SIZE)
        y = rng.randint(0, SIZE)
        sym = rng.choice(symbols)
        # keep away from the central face area
        if 330 < x < 700 and 300 < y < 760:
            continue
        alpha = rng.randint(28, 70)
        color = lerp((0, 0, 0), CYAN, rng.random()) if rng.random() < 0.5 else lerp((0, 0, 0), VIOLET, rng.random())
        col = tuple(int(c * alpha / 255) + 8 for c in color)
        d.text((x, y), sym, font=f_small if rng.random() < 0.5 else f_tiny, fill=col)


def draw_circuit_lines(d, rng):
    """Minimal geometric circuit traces near the edges."""
    for _ in range(26):
        x = rng.randint(0, SIZE)
        y = rng.randint(0, SIZE)
        horizontal = rng.random() < 0.5
        length = rng.randint(60, 220)
        color = CYAN if rng.random() < 0.5 else VIOLET
        alpha = rng.randint(60, 140)
        col = tuple(int(c * alpha / 255) for c in color)
        if horizontal:
            d.line([(x, y), (x + length, y)], fill=col, width=3)
            if rng.random() < 0.7:
                d.line([(x + length, y), (x + length, y + rng.choice([18, -18]))], fill=col, width=3)
        else:
            d.line([(x, y), (x, y + length)], fill=col, width=3)
            if rng.random() < 0.7:
                d.line([(x, y + length), (x + rng.choice([18, -18]), y + length)], fill=col, width=3)


def draw_hex_visor(d):
    """Angular cyberpunk visor: layered hexagon outline with neon glow."""
    cx, cy = SIZE // 2, SIZE // 2
    R = 300  # outer radius of the visor hexagon

    def hex_pts(radius):
        pts = []
        for i in range(6):
            a = math.radians(90 + i * 60)  # point up
            pts.append((cx + radius * math.cos(a), cy + radius * math.sin(a)))
        return pts

    outer = hex_pts(R)
    mid = hex_pts(int(R * 0.88))
    inner = hex_pts(int(R * 0.62))

    # soft glow behind visor
    glow = glow_layer(SIZE, cx, cy, int(R * 1.25), 90)
    violet_layer = Image.new("RGB", (SIZE, SIZE), VIOLET)
    d.draw = None  # no-op
    # We'll composite the glow via the caller by returning layers. Simpler: draw on a layer.

    # Draw the visor on its own RGBA layer so we can blur-glow it
    visor = Image.new("RGBA", (SIZE, SIZE), (0, 0, 0, 0))
    vd = ImageDraw.Draw(visor)

    # filled inner hexagon (dark glass)
    poly(vd, inner, fill=(10, 12, 24, 235), outline=CYAN_BRIGHT, width=6)
    # mid hexagon outline
    poly(vd, mid, outline=VIOLET, width=4)
    # corner accents (short strokes at hexagon vertices)
    for p in hex_pts(R):
        s = 26
        vd.line([(p[0] - s, p[1] - s), (p[0] + s, p[1] + s)], fill=CYAN, width=8)

    # 'eye' core: two angled slits (minimalist, robotic)
    slit_color = CYAN_BRIGHT
    # left slit
    vd.polygon([(cx - 130, cy - 40), (cx - 60, cy - 40), (cx - 60, cy - 12), (cx - 130, cy - 12)],
               fill=(147, 245, 255, 255))
    vd.polygon([(cx - 130, cy - 40), (cx - 100, cy - 72), (cx - 60, cy - 40)],
               fill=(147, 245, 255, 255))
    # right slit mirrored
    vd.polygon([(cx + 60, cy - 40), (cx + 130, cy - 40), (cx + 130, cy - 12), (cx + 60, cy - 12)],
               fill=(147, 245, 255, 255))
    vd.polygon([(cx + 60, cy - 40), (cx + 100, cy - 72), (cx + 130, cy - 40)],
               fill=(147, 245, 255, 255))

    # under-visor scan line
    vd.line([(cx - R + 30, cy + 150), (cx + R - 30, cy + 150)], fill=VIOLET_HOT, width=5)
    # small status dots
    for dx in (-70, 0, 70):
        vd.ellipse([cx + dx - 6, cy + 190 - 6, cx + dx + 6, cy + 190 + 6], fill=CYAN)

    return visor, glow


def add_glow_composite(base, layer_rgb, alpha_layer):
    """alpha_composite a colored glow onto base using an L alpha layer."""
    rgba = Image.new("RGBA", base.size, layer_rgb + (255,))
    glow = Image.new("RGBA", base.size, (0, 0, 0, 0))
    glow.putalpha(alpha_layer)
    return Image.alpha_composite(base, Image.composite(rgba, base, alpha_layer))


def main():
    rng = random.Random(SEED)
    img = vertical_gradient(SIZE, BG_TOP, BG_MID, BG_BOTTOM).convert("RGBA")
    d = ImageDraw.Draw(img)

    # 1. ambient glows (two, offset)
    img = add_glow_composite(img, VIOLET, glow_layer(SIZE, int(SIZE * 0.32), int(SIZE * 0.35), 260, 55))
    img = add_glow_composite(img, CYAN, glow_layer(SIZE, int(SIZE * 0.7), int(SIZE * 0.68), 240, 50))

    d = ImageDraw.Draw(img)

    # 2. code texture + circuit lines (before the visor so it stays background)
    add_code_texture(img, d, rng)
    draw_circuit_lines(d, rng)

    # 3. the visor on its own layer with a cyan glow
    visor, glow = draw_hex_visor(d)
    img = add_glow_composite(img, CYAN, glow)
    img = Image.alpha_composite(img, visor)

    # 4. subtle vignette: darken corners
    vignette = glow_layer(SIZE, SIZE // 2, SIZE // 2, int(SIZE * 0.85), 120)
    dark = Image.new("RGBA", (SIZE, SIZE), (0, 0, 0, 255))
    img = Image.alpha_composite(img, Image.composite(dark, img, vignette))

    final = img.convert("RGB")
    final.save(OUT, optimize=True)
    print("avatar.png written to", OUT)


if __name__ == "__main__":
    main()
