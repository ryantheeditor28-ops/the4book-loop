#!/usr/bin/env python3
"""Design tokens for the daily factory — ported 1:1 from the approved film's
design.py (the $4 Book v2 system), with runner-safe relative font paths plus
the factory's story-parameter surfaces:

  - PALETTES: hand-tuned mood variants (apply_palette swaps MOODS values once
    per story; the tokens stay declared here, never ad-hoc)
  - COVER_COLORS: book-cover accent sets (prop accents only)
  - BRAND: the in-world ownership marks (Paxiul naming policy)
  - WATERMARK: the burned @paxiulclips ownership overlay

Everything else (canvas, moods, captions, cards, motion, art floor) is the
approved system, unchanged.
"""
import os

# ---------------------------------------------------------------- canvas
W, H = 2160, 3840          # still canvas (2x output)
OW, OH = 1080, 1920        # output plane
SCALE = OW / 1280.0

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
FONTS = os.path.join(ROOT, "assets", "fonts")

# ---------------------------------------------------------------- palette
PAPER      = (243, 238, 226)
PAPER_WARM = (238, 228, 208)
INK        = (56, 50, 43)
INK_SOFT   = (96, 88, 76)
IVORY      = (250, 246, 236)

MOODS = {
    "rain":       dict(bg=(90, 108, 124),  floor=(52, 62, 74),   bound=(70, 84, 106),
                       pool=((255, 200, 120), 0.20), tint=((60, 74, 96), 0.10),  vign=0.26),
    "bookstore":  dict(bg=(214, 200, 176), floor=(138, 107, 79), bound=(110, 88, 62),
                       pool=((255, 232, 180), 0.16), tint=None,                  vign=0.24),
    "warm_close": dict(bg=(206, 190, 165), floor=(150, 130, 104), bound=(120, 100, 78),
                       pool=((255, 226, 170), 0.18), tint=None,                  vign=0.27),
    "home_night": dict(bg=(46, 58, 77),    floor=(38, 48, 66),   bound=(70, 84, 106),
                       pool=((255, 210, 130), 0.30), tint=((30, 40, 66), 0.28),  vign=0.34),
    "letter":     dict(bg=(214, 200, 176), floor=(84, 66, 50),   bound=(64, 50, 38),
                       pool=((255, 220, 150), 0.18), tint=None,                  vign=0.27),
    "desk_night": dict(bg=(38, 46, 62),    floor=(32, 40, 56),   bound=(70, 86, 110),
                       pool=((170, 200, 235), 0.24), tint=((28, 38, 62), 0.28),  vign=0.34),
    "grief":      dict(bg=(168, 176, 180), floor=(140, 148, 152), bound=(110, 118, 122),
                       pool=None, tint=((96, 108, 118), 0.30),                   vign=0.30),
    "cold":       dict(bg=(158, 166, 172), floor=(120, 126, 130), bound=(96, 102, 106),
                       pool=None, tint=((110, 120, 130), 0.26),                  vign=0.28),
    "garage":     dict(bg=(74, 66, 56),    floor=(96, 84, 70),   bound=(72, 62, 52),
                       pool=((255, 206, 120), 0.30), tint=((40, 32, 26), 0.20),  vign=0.36),
    "morning":    dict(bg=(196, 200, 196), floor=(150, 146, 132), bound=(118, 114, 102),
                       pool=((255, 224, 160), 0.18), tint=None,                  vign=0.26),
    "golden":     dict(bg=(88, 70, 52),    floor=(116, 96, 72),  bound=INK,
                       pool=((255, 196, 110), 0.26), tint=((40, 30, 20), 0.14),  vign=0.30),
    "cafe":       dict(bg=(74, 88, 96),    floor=(138, 107, 79), bound=(110, 88, 62),
                       pool=((255, 214, 150), 0.18), tint=None,                  vign=0.28),
    "finale":     dict(bg=(64, 54, 44),    floor=(110, 86, 60),  bound=(84, 66, 46),
                       pool=((255, 200, 120), 0.24), tint=((34, 26, 20), 0.18),  vign=0.40),
    "dark_letter": dict(bg=(84, 66, 50),  floor=(64, 50, 38),   bound=(52, 40, 30),
                       pool=((255, 216, 140), 0.22), tint=None,                  vign=0.30),
}

# story accents (props only, never backgrounds)
RUST      = (196, 100, 59)   # default Dune-like book
RUST_D    = (166, 78, 42)
MUSTARD   = (217, 164, 65)
SAGE      = (138, 155, 110)
SLATE     = (74, 90, 104)
TEAL      = (95, 138, 139)
YELLOW_P  = (238, 220, 140)  # legal paper
RED_STAMP = (178, 60, 48)

# cover accent sets: key -> (cover fill, spine shading, detail-ink tone)
COVER_COLORS = {
    "rust":   ((196, 100, 59), (130, 60, 34), (120, 52, 30)),
    "teal":   ((72, 122, 122), (44, 88, 88),  (40, 80, 80)),
    "slate":  ((84, 100, 126), (52, 64, 92),  (48, 60, 86)),
    "forest": ((88, 116, 84),  (54, 78, 52),  (50, 72, 48)),
    "oxblood":((128, 54, 52),  (88, 34, 34),  (82, 32, 32)),
    "cocoa":  ((140, 104, 72), (96, 68, 44),  (90, 64, 42)),
}

# ---------------------------------------------------------------- palettes
# Hand-tuned mood variants: each overrides a few mood values; everything
# stays inside the declared-token discipline (variants are defined HERE).
def _shift(rgb, dr, dg, db):
    return (max(0, min(255, rgb[0] + dr)), max(0, min(255, rgb[1] + dg)),
            max(0, min(255, rgb[2] + db)))

_PALETTE_VARIANTS = {
    "classic": {},
    # cooler, duskier read (blues + violet pools)
    "dusk": {
        "bookstore": dict(bg=(196, 190, 202), floor=(124, 106, 96), pool=((214, 200, 255), 0.16)),
        "morning":   dict(bg=(172, 176, 196), pool=((210, 210, 255), 0.18)),
        "cafe":      dict(bg=(64, 74, 96),    pool=((200, 200, 255), 0.18)),
        "rain":      dict(bg=(78, 90, 116),   pool=((190, 190, 255), 0.22)),
    },
    # warm sepia read
    "sepia": {
        "bookstore": dict(bg=(222, 204, 172), floor=(146, 112, 84)),
        "morning":   dict(bg=(206, 196, 174), pool=((255, 226, 150), 0.20)),
        "cafe":      dict(bg=(92, 82, 68),    pool=((255, 208, 140), 0.20)),
        "cold":      dict(bg=(176, 164, 148), tint=((120, 100, 80), 0.24)),
        "grief":     dict(bg=(180, 170, 156), tint=((110, 96, 80), 0.30)),
    },
    # green-grey, rain-soaked read
    "moss": {
        "bookstore": dict(bg=(198, 206, 188), floor=(118, 116, 84), pool=((228, 255, 210), 0.16)),
        "morning":   dict(bg=(184, 196, 178), pool=((224, 255, 200), 0.18)),
        "cafe":      dict(bg=(70, 88, 80),    pool=((214, 255, 210), 0.18)),
        "home_night": dict(bg=(42, 56, 50),  tint=((26, 44, 36), 0.28)),
        "desk_night": dict(bg=(34, 46, 42),  tint=((24, 40, 34), 0.28)),
    },
}

def apply_palette(name):
    """Swap mood values to a story's palette variant (once, before drawing)."""
    for mood, over in _PALETTE_VARIANTS.get(name, {}).items():
        MOODS[mood].update(over)

# ---------------------------------------------------------------- safe areas
SAFE = dict(left=0.06, right=0.12, top=0.08, bottom=0.18)
SAFE_X0 = int(OW * SAFE["left"])
SAFE_X1 = int(OW * (1 - SAFE["right"]))
SAFE_Y0 = int(OH * SAFE["top"])
SAFE_Y1 = int(OH * (1 - SAFE["bottom"]))

# ---------------------------------------------------------------- captions
CAPTION = dict(
    font=os.path.join(FONTS, "NotoSans.ttf"),
    size_design=72,
    size_out=round(72 * SCALE),
    ink=INK,
    label=PAPER,
    label_pad=round(16 * SCALE),
    center_y=round(SAFE_Y1 - (72 * SCALE * 0.75 + 16 * SCALE)),
    max_chars=30,
    min_dur=0.85,
)
BAND_TOP_OUT = round(CAPTION["center_y"] - (72 * SCALE * 0.5 + (18 + 48) * SCALE))
BAND_TOP_SRC = BAND_TOP_OUT * 2

# ---------------------------------------------------------------- cards
CARDS = dict(
    font_title=os.path.join(FONTS, "Anton.ttf"),
    font_sub=os.path.join(FONTS, "ArchivoBlack.ttf"),
    title_y=250, sub_y=430,
    title_size_big=132, title_size_small=100,
    sub_size=54,
    fade=0.25,
    ink=(250, 248, 242), border=INK,
    sub_ink=(250, 248, 242), sub_box=(0, 0, 0), sub_box_alpha=0.66,
)

# ---------------------------------------------------------------- watermark
WATERMARK = dict(
    text="@paxiulclips",
    font=os.path.join(FONTS, "NotoSans.ttf"),
    size_out=34,
    y=1064,
    alpha=0.5,
)

# ---------------------------------------------------------------- branding
BRAND = dict(
    shop_sign="PAXIUL BOOKS",
    cafe_sign="PAXIUL CAFE",
)

# ---------------------------------------------------------------- motion
EASE = "smooth"
Z_MAX = 2.2
MOVES = {
    "push":  dict(z=(1.04, 1.24)),
    "punch": dict(z=(1.55, 1.95)),
    "pull":  dict(z=(1.30, 1.08)),
    "pan":   dict(z=(1.30, 1.38)),
    "drift": dict(z=(1.10, 1.22)),
    "hold":  dict(z=(1.16, 1.22)),
    "rise":  dict(z=(1.28, 1.42)),
    "sink":  dict(z=(1.20, 1.34)),
}
DIP = 0.18
END_FADE = 0.8

# ---------------------------------------------------------------- art floor
ART_FLOOR = dict(
    figure_head_r=(0.09, 0.16),
    ink_weight_figure=0.24,
    feet_above=3560,
    focal_below=BAND_TOP_SRC,
    min_wall_floor_sep=10,
    no_text=True,
)
