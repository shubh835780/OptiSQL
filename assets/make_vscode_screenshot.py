"""Generate a VS Code marketplace mockup showing OptiSQL Tuner in the Extensions view.

Style: realistic VS Code window with macOS traffic lights, activity bar, extensions
sidebar showing "optisql-tuner" search results with the ⚡ bolt icon, and an editor
area showing a SQL file being tuned.

Output:  assets/vscode-marketplace.png  (1536x1024, LinkedIn-ready)
Run:  python assets/make_vscode_screenshot.py
"""

import os

from PIL import Image, ImageDraw, ImageFont

HERE = os.path.dirname(os.path.abspath(__file__))
ASSETS = HERE
OUT = os.path.join(ASSETS, "vscode-marketplace.png")
ICON_PATH = os.path.normpath(os.path.join(HERE, os.pardir, "vscode-extension", "assets", "icon.png"))

# VS Code palette
VS_BG = "#1e1e1e"
VS_SIDEBAR = "#252526"
VS_ACTIVITY = "#333333"
VS_ACTIVITY_ACTIVE = "#1e1e1e"
VS_TITLE = "#3c3c3c"
VS_SEARCH = "#3c3c3c"
VS_SELECTED = "#094771"
VS_HOVER = "#2a2d2e"
VS_TEXT = "#cccccc"
VS_TEXT_DIM = "#858585"
VS_TEXT_BRIGHT = "#ffffff"
VS_ACCENT = "#0078d4"
VS_BLUE = "#569cd6"
VS_GREEN = "#6a9955"
VS_ORANGE = "#ce9178"
VS_YELLOW = "#dcdcaa"
VS_PURPLE = "#c586c0"
VS_WHITE = "#e1e1e1"

W, H = 1536, 1024


def font(size, bold=False, mono=False):
    for p in [
        "C:/Windows/Fonts/segoeuib.ttf" if bold else "C:/Windows/Fonts/segoeui.ttf",
        "C:/Windows/Fonts/consola.ttf" if mono else "",
        "C:/Windows/Fonts/arialbd.ttf" if bold else "C:/Windows/Fonts/arial.ttf",
        "C:/Windows/Fonts/DejaVuSans-Bold.ttf" if bold else "C:/Windows/Fonts/DejaVuSans.ttf",
    ]:
        if p and os.path.exists(p):
            return ImageFont.truetype(p, size)
    return ImageFont.load_default()


def rounded_rect(d, box, radius, fill, outline=None, width=1):
    x0, y0, x1, y1 = box
    d.rounded_rectangle((x0, y0, x1, y1), radius=radius, fill=fill,
                        outline=outline, width=width)


def text(d, xy, s, size, fill=VS_TEXT, bold=False, anchor="la", mono=False):
    bbox = d.textbbox((0, 0), s, font=font(size, bold, mono))
    tw, th = bbox[2] - bbox[0], bbox[3] - bbox[1]
    if anchor == "ma":
        d.text((xy[0] - tw / 2 - bbox[0], xy[1] - th / 2 - bbox[1]), s, font=font(size, bold, mono), fill=fill)
    elif anchor == "ra":
        d.text((xy[0] - tw - bbox[0], xy[1] - bbox[1]), s, font=font(size, bold, mono), fill=fill)
    else:
        d.text((xy[0] - bbox[0], xy[1] - bbox[1]), s, font=font(size, bold, mono), fill=fill)


def draw_traffic_lights(d):
    """macOS-style window controls at top-left."""
    cx, cy = 40, 22
    for dx, c in [(-12, "#ff5f56"), (0, "#ffbd2e"), (12, "#27c93f")]:
        d.ellipse([cx + dx - 6, cy - 6, cx + dx + 6, cy + 6], fill=c, outline=None)


def draw_title_bar(d):
    """VS Code title bar with window title."""
    # Title bar
    d.rectangle([0, 0, W, 38], fill=VS_TITLE)
    draw_traffic_lights(d)
    # Window title
    text(d, (W // 2, 19), "Visual Studio Code", 13, fill=VS_TEXT_DIM, anchor="ma")


def draw_activity_bar(d):
    """Left activity bar with icons."""
    bar_w = 48
    d.rectangle([0, 38, bar_w, H], fill=VS_ACTIVITY)
    # Activity bar icons (simplified as colored dots)
    icons = [
        (24, 70, "#c5c5c5"),   # Files
        (24, 106, "#c5c5c5"),  # Search
        (24, 142, "#c5c5c5"),  # Source Control
        (24, 178, "#0078d4"),  # Extensions (active - blue)
        (24, 214, "#c5c5c5"),  # Debug
        (24, 250, "#c5c5c5"),  # Extensions
    ]
    for x, y, c in icons:
        d.ellipse([x - 6, y - 6, x + 6, y + 6], fill=c)
    # Bottom gear icon
    d.ellipse([24, H - 48, 24, H - 48], fill="#858585")  # settings


def draw_sidebar(d):
    """Extensions sidebar with search box and results."""
    sb_x = 48
    sb_w = 340
    d.rectangle([sb_x, 38, sb_x + sb_w, H], fill=VS_SIDEBAR)
    # Sidebar header
    d.rectangle([sb_x, 38, sb_x + sb_w, 68], fill=VS_TITLE)
    text(d, (sb_x + 16, 53), "EXTENSIONS: marketplace", 12, fill=VS_TEXT_DIM, bold=True)

    # Search box
    box_x = sb_x + 10
    box_y = 80
    box_w = sb_w - 20
    box_h = 30
    rounded_rect(d, (box_x, box_y, box_x + box_w, box_y + box_h), 4, VS_SEARCH)
    # Search icon (magnifying glass)
    cx = box_x + 16
    cy = box_y + 15
    d.ellipse([cx - 5, cy - 5, cx + 5, cy + 5], outline=VS_TEXT_DIM, width=2)
    d.line([cx + 5, cy + 5, cx + 10, cy + 10], fill=VS_TEXT_DIM, width=2)
    # Search text
    text(d, (box_x + 28, box_y + 16), "optisql-tuner", 13, fill=VS_WHITE)

    # "Marketplace" pill
    pill_x = box_x + 160
    pill_y = box_y + 6
    pill_w = 80
    pill_h = 18
    rounded_rect(d, (pill_x, pill_y, pill_x + pill_w, pill_y + pill_h), 9, "#3c3c3c")
    text(d, (pill_x + pill_w // 2, pill_y + 9), "Marketplace", 10, fill=VS_TEXT_DIM, anchor="ma")

    # --- Extension listing card ---
    card_y = 130
    # Load the icon
    icon = Image.open(ICON_PATH).convert("RGBA").resize((48, 48), Image.Resampling.LANCZOS)

    # Card background (slightly highlighted)
    rounded_rect(d, (sb_x + 6, card_y, sb_x + sb_w - 6, card_y + 76), 6, VS_SELECTED)

    # Draw icon
    icon_x = sb_x + 16
    icon_y = card_y + 14
    # Icon background
    # (icon is already transparent, paste it)
    img.paste(icon, (icon_x, icon_y, icon_x + 48, icon_y + 48), icon)

    # Extension name
    text(d, (icon_x + 60, card_y + 16), "OptiSQL Tuner", 14, fill=VS_TEXT_BRIGHT, bold=True)
    # Publisher
    text(d, (icon_x + 60, card_y + 36), "shubh835780", 12, fill=VS_TEXT_DIM)
    # Install button
    btn_x = sb_x + sb_w - 80
    btn_y = card_y + 16
    rounded_rect(d, (btn_x, btn_y, btn_x + 68, btn_y + 26), 4, VS_ACCENT)
    text(d, (btn_x + 34, btn_y + 13), "Install", 13, fill=VS_WHITE, bold=True, anchor="ma")

    # Rating stars
    text(d, (icon_x + 60, card_y + 54), "★★★★★  0.1.4  ⚡  Signed build", 11, fill=VS_TEXT_DIM)

    # --- Second card (unselected) ---
    card_y2 = 215
    rounded_rect(d, (sb_x + 6, card_y2, sb_x + sb_w - 6, card_y2 + 76), 6, VS_SIDEBAR)
    # Placeholder icon
    d.ellipse([sb_x + 22, card_y2 + 20, sb_x + 58, card_y2 + 56], fill=VS_SEARCH)
    text(d, (sb_x + 70, card_y2 + 22), "sql-formatter", 13, fill=VS_TEXT)
    text(d, (sb_x + 70, card_y2 + 42), "SQL formatting tool", 11, fill=VS_TEXT_DIM)
    btn_x2 = sb_x + sb_w - 80
    rounded_rect(d, (btn_x2, card_y2 + 22, btn_x2 + 68, card_y2 + 48), 4, VS_SEARCH)
    text(d, (btn_x2 + 34, card_y2 + 35), "Install", 13, fill=VS_TEXT_DIM, bold=True, anchor="ma")

    # --- Third card ---
    card_y3 = 300
    rounded_rect(d, (sb_x + 6, card_y3, sb_x + sb_w - 6, card_y3 + 76), 6, VS_SIDEBAR)
    d.ellipse([sb_x + 22, card_y3 + 20, sb_x + 58, card_y3 + 56], fill=VS_SEARCH)
    text(d, (sb_x + 70, card_y3 + 22), "SQLTools", 13, fill=VS_TEXT)
    text(d, (sb_x + 70, card_y3 + 42), "Database manager", 11, fill=VS_TEXT_DIM)
    rounded_rect(d, (btn_x2, card_y3 + 22, btn_x2 + 68, card_y3 + 48), 4, VS_SEARCH)
    text(d, (btn_x2 + 34, card_y3 + 35), "Install", 13, fill=VS_TEXT_DIM, bold=True, anchor="ma")

    # Bottom info bar
    text(d, (sb_x + 16, H - 22), "Marketplace  |  optisql-tuner  |  shubh835780", 11, fill=VS_TEXT_DIM)


def draw_code_editor(d):
    """Right-side editor area showing a SQL file being tuned."""
    ed_x = 388
    ed_y = 38
    ed_w = W - ed_x
    ed_h = H - ed_y

    # Editor tabs
    tab_y = ed_y
    tab_h = 35
    d.rectangle([ed_x, tab_y, ed_x + ed_w, tab_y + tab_h], fill=VS_TITLE)

    # Active tab
    tab_w = 180
    tab_x = ed_x + 10
    d.rectangle([tab_x, tab_y, tab_x + tab_w, tab_y + tab_h], fill=VS_BG)
    # SQL icon (simplified)
    d.ellipse([tab_x + 12, tab_y + 11, tab_x + 22, tab_y + 21], fill=VS_BLUE)
    text(d, (tab_x + 30, tab_y + 16), "orders.sql", 13, fill=VS_WHITE)
    # Close button
    d.line([tab_x + tab_w - 12, tab_y + 12, tab_x + tab_w - 7, tab_y + 17], fill=VS_TEXT_DIM, width=2)
    d.line([tab_x + tab_w - 12, tab_y + 17, tab_x + tab_w - 7, tab_y + 12], fill=VS_TEXT_DIM, width=2)

    # Tab bar
    tab_x2 = tab_x + tab_w + 2
    d.rectangle([tab_x2, tab_y, tab_x2 + 140, tab_y + tab_h], fill=VS_TITLE)
    d.ellipse([tab_x2 + 12, tab_y + 11, tab_x2 + 22, tab_y + 21], fill=VS_ORANGE)
    text(d, (tab_x2 + 30, tab_y + 16), "settings.json", 13, fill=VS_TEXT_DIM)

    # Editor content area
    ed_top = tab_y + tab_h
    d.rectangle([ed_x, ed_top, ed_x + ed_w, ed_y + ed_h], fill=VS_BG)

    # Line numbers gutter
    gutter_w = 50
    d.rectangle([ed_x, ed_top, ed_x + gutter_w, ed_y + ed_h], fill="#1e1e1e")

    # Line numbers
    line_nums = list(range(1, 32))
    for i, ln in enumerate(line_nums):
        text(d, (ed_x + gutter_w - 8, ed_top + 12 + i * 22), str(ln), 13, fill=VS_TEXT_DIM, anchor="ra")

    # SQL code with syntax-like coloring
    code = [
        ("--  Checking a slow query   ", VS_GREEN),
        ("SELECT * FROM orders         ", VS_BLUE),
        ("WHERE customer_id = 12345;    ", VS_TEXT_BRIGHT),
        ("                               ", None),
        ("--  EXPLAIN output            ", VS_GREEN),
        ("SCAN TABLE orders (~1M rows)  ", VS_ORANGE),
        ("                               ", None),
        ("--  OptiSQL says: missing index on customer_id", VS_GREEN),
        ("--  Fix applied on copy:     ", VS_GREEN),
        ("CREATE INDEX idx_customer     ", VS_PURPLE),
        ("  ON orders(customer_id);     ", VS_PURPLE),
        ("                               ", None),
        ("--  After: 1,205 ms -> 8 ms  ", VS_GREEN),
        ("--  That's 99% faster.      ", VS_GREEN),
        ("                               ", None),
        ("--  What changed, explained simply:", VS_GREEN),
        ("--  \"The database had to check    ", VS_GREEN),
        ("--   every single row to find     ", VS_GREEN),
        ("--   yours. Now it jumps straight ", VS_GREEN),
        ("--   to the right page.\"          ", VS_GREEN),
    ]
    for i, (line, col) in enumerate(code):
        if col:
            text(d, (ed_x + gutter_w + 20, ed_top + 12 + i * 22), line, 13, fill=col, mono=True)

    # Status bar at bottom
    sb_y = ed_y + ed_h - 22
    d.rectangle([ed_x, sb_y, ed_x + ed_w, ed_y + ed_h], fill=VS_ACCENT)
    # Git branch
    text(d, (ed_x + 12, sb_y + 11), "master  |  ✕ 0  ⚑ 1", 11, fill=VS_WHITE)
    # Right side status items
    text(d, (ed_x + ed_w - 12, sb_y + 11), "Ln 8, Col 12  |  UTF-8  |  Python 3.11  |  ⚡ OptiSQL", 11, fill=VS_WHITE, anchor="ra")


def main():
    global img
    img = Image.new("RGB", (W, H), VS_BG)
    d = ImageDraw.Draw(img)

    draw_title_bar(d)
    draw_activity_bar(d)
    draw_sidebar(d)
    draw_code_editor(d)

    # Bottom-right corner: OptiSQL watermark
    icon = Image.open(ICON_PATH).convert("RGBA").resize((32, 32), Image.Resampling.LANCZOS)
    img.paste(icon, (W - 48, H - 50), icon)
    d = ImageDraw.Draw(img)
    text(d, (W - 14, H - 34), "OptiSQL", 14, fill=VS_ACCENT, anchor="ra")

    img.save(OUT, optimize=True)
    print("vscode-marketplace.png written to", OUT)


if __name__ == "__main__":
    main()