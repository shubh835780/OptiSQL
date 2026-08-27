"""Generate marketing images for OptiSQL — README + LinkedIn post.

Run:  python assets/make_images.py

Outputs into assets/:
  - hero.png          (1536x1024 OG card / LinkedIn hero)
  - architecture.png  (flow diagram of the agent loop)
  - benchmark.png     (before/after performance chart)
  - explain.png       (the "explained simply" feature card)

Style: dark professional with a violet accent, consistent across all four.
"""

import os

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import FancyBboxPatch, FancyArrowPatch
from PIL import Image, ImageDraw, ImageFont

HERE = os.path.dirname(os.path.abspath(__file__))
ASSETS = HERE

# Brand palette
BG = "#0f1115"
PANEL = "#1a1d24"
ACCENT = "#7c5cff"
ACCENT2 = "#22d3ee"
GREEN = "#34d399"
RED = "#f87171"
TEXT = "#e5e7eb"
MUTED = "#9ca3af"

# Try to get a good font; fall back to default
def font(size, bold=False):
    for p in [
        "C:/Windows/Fonts/segoeuib.ttf" if bold else "C:/Windows/Fonts/segoeui.ttf",
        "C:/Windows/Fonts/arialbd.ttf" if bold else "C:/Windows/Fonts/arial.ttf",
        "C:/Windows/Fonts/DejaVuSans-Bold.ttf" if bold else "C:/Windows/Fonts/DejaVuSans.ttf",
    ]:
        if os.path.exists(p):
            return ImageFont.truetype(p, size)
    return ImageFont.load_default(size)


def text(draw, xy, s, size, fill=TEXT, bold=False, anchor="la"):
    draw.text(xy, s, font=font(size, bold), fill=fill, anchor=anchor)


def rounded(draw, box, radius, fill, outline=None, width=1):
    x0, y0, x1, y1 = box
    draw.rounded_rectangle((x0, y0, x1, y1), radius=radius, fill=fill,
                           outline=outline, width=width)


# ---------------------------------------------------------------------------
# 1. Hero / OG card
# ---------------------------------------------------------------------------
def hero():
    W, H = 1536, 1024
    img = Image.new("RGB", (W, H), BG)
    d = ImageDraw.Draw(img)

    # Decorative glow
    for i, c in enumerate([(0.5, 0.5, 0.4), (0.35, 0.35, 0.3), (0.2, 0.2, 0.2)]):
        d.ellipse([W * 0.55 - 220, H * 0.1 - 220, W * 0.55 + 220, H * 0.1 + 220],
                  fill=(40, 44, 54))

    # Brand mark
    text(d, (90, 80), "\u26a1  OptiSQL", 96, fill=ACCENT, bold=True)
    text(d, (94, 200), "SQL Performance-Tuning AI Agent", 46, fill=TEXT)

    # Tagline
    text(d, (94, 330), "Analyze the bottleneck.", 52, fill=TEXT, bold=True)
    text(d, (94, 400), "Explain it in plain English.", 52, fill=TEXT, bold=True)
    text(d, (94, 470), "Prove the speed-up.", 52, fill=GREEN, bold=True)

    # Feature pills
    pills = ["No real data needed", "100% synthetic 1M-row DB",
             "Explains every change simply", "Before/after benchmarks"]
    y = 600
    for p in pills:
        w = d.textlength(p, font=font(30))
        rounded(d, (90, y, 90 + w + 60, y + 70), 16, PANEL)
        text(d, (120, y + 15), p, 30, fill=TEXT)
        y += 92

    # Accent bar
    rounded(d, (90, H - 150, W - 90, H - 120), 8, ACCENT)

    img.save(os.path.join(ASSETS, "hero.png"))
    print("hero.png")


# ---------------------------------------------------------------------------
# 2. Architecture diagram
# ---------------------------------------------------------------------------
def architecture():
    W, H = 1536, 1024
    img = Image.new("RGB", (W, H), BG)
    d = ImageDraw.Draw(img)

    text(d, (90, 60), "How OptiSQL works", 64, fill=TEXT, bold=True)
    text(d, (92, 150),
         "The LLM decides which tools to call; your Python code runs them.",
         34, fill=MUTED)

    def node(cx, cy, w, h, label, sub, fill=PANEL, color=TEXT):
        rounded(d, (cx - w / 2, cy - h / 2, cx + w / 2, cy + h / 2), 18, fill)
        text(d, (cx, cy - 22), label, 34, fill=color, bold=True, anchor="ma")
        text(d, (cx, cy + 26), sub, 26, fill=MUTED, anchor="ma")

    def arrow(x0, y0, x1, y1):
        d.line([x0, y0, x1, y1], fill=ACCENT, width=5)
        # arrowhead
        import math
        ang = math.atan2(y1 - y0, x1 - x0)
        for a in (ang + 0.5, ang - 0.5):
            d.line([x1, y1, x1 - 22 * math.cos(a), y1 - 22 * math.sin(a)],
                   fill=ACCENT, width=5)

    cx = W / 2
    node(cx, 280, 320, 150, "Input", "slow SQL query", fill=PANEL, color=TEXT)
    node(cx, 470, 360, 170, "Agent Brain", "LLM (Claude)", fill="#242a3a", color=ACCENT)

    # Tool nodes
    tools = [
        ("get_schema", "tables + indexes"),
        ("run_explain", "find the scan"),
        ("benchmark", "before / after"),
        ("create_index", "on a copy"),
    ]
    ty = 760
    for label, sub in tools:
        node(cx, ty, 360, 120, label, sub)
        arrow(cx, 470 + 85, cx, ty - 60)
        ty += 160

    arrow(cx, 280 + 75, cx, 470 - 85)  # input -> brain
    text(d, (cx, 590), "\u2193 tools", 28, fill=ACCENT, anchor="ma")

    # Output card
    node(cx, 1000, 380, 110, "Report", "diagnosis + fix + timings", fill="#242a3a", color=GREEN)

    img.save(os.path.join(ASSETS, "architecture.png"))
    print("architecture.png")


# ---------------------------------------------------------------------------
# 3. Benchmark chart
# ---------------------------------------------------------------------------
def benchmark():
    fig, ax = plt.subplots(figsize=(15.36, 10.24), facecolor=BG)
    ax.set_facecolor(BG)

    labels = ["Before\n(full scan)", "After\n(index + rewrite)"]
    values = [1205, 8]
    colors = [RED, GREEN]

    bars = ax.bar(labels, values, color=colors, width=0.45, zorder=3)
    for bar, v in zip(bars, values):
        ax.text(bar.get_x() + bar.get_width() / 2, v * 1.05,
                f"{v:,} ms", ha="center", va="bottom",
                color=TEXT, fontsize=34, fontweight="bold")

    ax.text(0.98, 0.95, "99% faster", transform=ax.transAxes, ha="right", va="top",
            fontsize=60, color=GREEN, fontweight="bold")

    for s in ("top", "right"):
        ax.spines[s].set_visible(False)
    ax.spines["left"].set_color(MUTED)
    ax.spines["bottom"].set_color(MUTED)
    ax.tick_params(colors=MUTED, labelsize=26, labelcolor=MUTED)
    ax.set_ylabel("Execution time (ms)", color=MUTED, fontsize=28)
    ax.set_title("SELECT * FROM orders WHERE customer_id = 12345",
                 color=TEXT, fontsize=34, pad=30)
    ax.axhline(200, color=MUTED, linestyle="--", linewidth=1.5, alpha=0.4, zorder=1)
    ax.grid(axis="y", color=MUTED, alpha=0.15, zorder=1)
    ax.set_ylim(0, 1350)

    fig.tight_layout()
    fig.savefig(os.path.join(ASSETS, "benchmark.png"), facecolor=BG, dpi=110)
    plt.close(fig)
    print("benchmark.png")


# ---------------------------------------------------------------------------
# 4. "Explained simply" feature card
# ---------------------------------------------------------------------------
def explain():
    W, H = 1536, 1024
    img = Image.new("RGB", (W, H), BG)
    d = ImageDraw.Draw(img)

    text(d, (90, 60), "Explained simply", 64, fill=TEXT, bold=True)
    text(d, (92, 150), "Turns a cryptic EXPLAIN report into a friendly lesson.",
         34, fill=MUTED)

    card_y = 260
    rounded(d, (90, card_y, W - 90, card_y + 260), 24, PANEL)
    text(d, (150, card_y + 50), "\u201cThe database had to check every one of",
         36, fill=TEXT)
    text(d, (150, card_y + 110), "a million orders to find yours.\u201d", 36, fill=TEXT)
    text(d, (150, card_y + 180), "\u2192 WHAT WAS WRONG", 26, fill=ACCENT2, bold=True)

    card_y += 300
    rounded(d, (90, card_y, W - 90, card_y + 260), 24, PANEL)
    text(d, (150, card_y + 50), "An index is like the index at the back of a book:",
         36, fill=TEXT)
    text(d, (150, card_y + 110), "you jump straight to the page instead of reading",
         36, fill=TEXT)
    text(d, (150, card_y + 150), "every page.", 36, fill=TEXT)
    text(d, (150, card_y + 220), "\u2192 WHY IT'S FASTER", 26, fill=ACCENT2, bold=True)

    img.save(os.path.join(ASSETS, "explain.png"))
    print("explain.png")


if __name__ == "__main__":
    hero()
    architecture()
    benchmark()
    explain()
    print("Done. Images written to", ASSETS)
