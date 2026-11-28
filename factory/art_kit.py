#!/usr/bin/env python3
"""Drawing kit for 'The $4 Book' v2 — B2 colorful hand-drawn, tokenized.

Everything routes through design.py tokens.  The kit bakes in every lesson
the quality checker taught v1 (each is the ONLY way to draw here):

  - arms anchor at left/right shoulders, never one neck point
  - polylines are single continuous strokes: vertices jittered once,
    joints smoothed (no broken zigzag outlines)
  - lamps open downward with a visible bulb
  - every interior gets a wall/floor value split plus a drawn boundary
  - grounded figures get a contact shadow
  - scenes register named anchors (element -> x, y) so the beat plan aims
    framings at story elements, not magic numbers
"""
import math, random
import numpy as np
from PIL import Image, ImageDraw, ImageFilter

import design as D

W, H = D.W, D.H


# ---------------------------------------------------------------- paper
def paper(seed=7):
    rng = np.random.default_rng(seed)
    base = np.zeros((H, W, 3), np.float32)
    base[:, :] = D.PAPER
    small = rng.normal(0, 1, (H // 24, W // 24, 1)).astype(np.float32)
    small = np.array(Image.fromarray(
        ((small - small.min()) / (np.ptp(small) + 1e-6) * 255).astype(np.uint8)[:, :, 0]
    ).resize((W, H), Image.BICUBIC), np.float32)[:, :, None]
    base += (small - 128) / 128 * 7
    grain = rng.normal(0, 2.6, (H, W, 1)).astype(np.float32)
    return Image.fromarray(np.clip(base + grain, 0, 255).astype(np.uint8))


def radial_mask(cx, cy, rx, ry, power=1.8):
    yy, xx = np.mgrid[0:H, 0:W]
    d = np.sqrt(((xx - cx) / rx) ** 2 + ((yy - cy) / ry) ** 2)
    m = np.clip(1 - d, 0, 1) ** power
    return m[:, :, None]


def mood_pool(mood, cx, cy, rx, ry):
    """Pool tuple (cx, cy, rx, ry, col, st) in the mood's light colour."""
    m = D.MOODS[mood]
    col, st = m["pool"] if m["pool"] else ((255, 240, 200), 0.0)
    return (cx, cy, rx, ry, col, st)


def finish(img, mood, pools=()):
    """Per-mood grade: explicit light pools, tint, vignette, grain."""
    m = D.MOODS[mood]
    out = np.asarray(img.convert("RGB"), np.float32).copy()
    for (cx, cy, rx, ry, col, st) in pools:
        mk = radial_mask(cx, cy, rx, ry, 1.6)
        out += mk * np.array(col, np.float32) * st
    if m["tint"]:
        col, st = m["tint"]
        out = out * (1 - st) + np.array(col, np.float32) * st
    yy, xx = np.mgrid[0:H, 0:W]
    d = np.sqrt(((xx - W / 2) / (W * 0.62)) ** 2 + ((yy - H / 2) / (H * 0.62)) ** 2)
    v = np.clip(d - 0.55, 0, 1) ** 1.6 * m["vign"]
    out *= (1 - v[:, :, None])
    out += np.random.default_rng(3).normal(0, 1.4, (H, W, 1))
    return np.clip(out, 0, 255).astype(np.uint8)


STILLS_DIR = None      # set by run.py before drawing (build/stills)
ANCHORS_PATH = None

def save(img_np, sid, anchors):
    import json, os
    os.makedirs(STILLS_DIR, exist_ok=True)
    Image.fromarray(img_np).save(os.path.join(STILLS_DIR, f"{sid}.png"))
    all_a = {}
    try:
        all_a = json.load(open(ANCHORS_PATH, encoding="utf-8"))
    except Exception:
        all_a = {}
    all_a[sid] = anchors
    json.dump(all_a, open(ANCHORS_PATH, "w", encoding="utf-8"), indent=1)
    print("wrote", sid, f"({len(anchors)} anchors)", flush=True)


# ---------------------------------------------------------------- ink
def wobble_line_pts(pts, rng, amp=2.0):
    """Continuous wobbly polyline: vertices jittered once, dense interior."""
    verts = [(x + rng.uniform(-amp, amp) * 0.45,
              y + rng.uniform(-amp, amp) * 0.45) for (x, y) in pts]
    out = []
    for (x1, y1), (x2, y2) in zip(verts, verts[1:]):
        dist = math.hypot(x2 - x1, y2 - y1)
        n = max(2, int(dist // 26) + 2)
        nx, ny = -(y2 - y1) / (dist + 1e-6), (x2 - x1) / (dist + 1e-6)
        for k in range(n):
            t = k / n
            j = rng.uniform(-amp, amp)
            out.append((x1 + (x2 - x1) * t + nx * j,
                        y1 + (y2 - y1) * t + ny * j))
    out.append(verts[-1])
    return out


def ink_line(d, pts, w=9, rng=None, fill=D.INK):
    if rng is None:
        rng = random
    d.line(wobble_line_pts(pts, rng, amp=w * 0.16), fill=fill,
           width=int(w), joint="curve")
    for (x, y) in [pts[0], pts[-1]]:
        d.ellipse([x - w / 2, y - w / 2, x + w / 2, y + w / 2], fill=fill)


def ink_path(d, pts, w=9, rng=None, closed=False, fill=D.INK):
    seq = list(pts) + ([pts[0]] if closed else [])
    d.line(wobble_line_pts(seq, rng, amp=w * 0.16), fill=fill,
           width=int(w), joint="curve")
    if not closed:
        for (x, y) in [seq[0], seq[-1]]:
            d.ellipse([x - w / 2, y - w / 2, x + w / 2, y + w / 2], fill=fill)


def blob(d, pts, fill, rng, w=9, outline=D.INK):
    d.polygon(pts, fill=fill)
    ink_path(d, pts, w=w, rng=rng, closed=True, fill=outline)


def ink_ellipse(d, cx, cy, rx, ry, fill=None, w=9, rng=None, outline=D.INK):
    if fill:
        d.ellipse([cx - rx, cy - ry, cx + rx, cy + ry], fill=fill)
    pts = [(cx + rx * math.cos(2 * math.pi * i / 26),
            cy + ry * math.sin(2 * math.pi * i / 26)) for i in range(26)]
    ink_path(d, pts, w=w, rng=rng, closed=True, fill=outline)


# ---------------------------------------------------------------- room
def room(d, mood, floor_y, rng, boundary_w=10):
    """Interior base: bg, floor band, drawn boundary with distinct values."""
    m = D.MOODS[mood]
    d.rectangle([0, 0, W, H], fill=m["bg"])
    d.rectangle([0, floor_y, W, H], fill=m["floor"])
    ink_line(d, [(0, floor_y + 12), (W, floor_y - 12)], w=boundary_w, rng=rng,
             fill=m["bound"])


def contact_shadow(d, cx, cy, rx, ry, rng, strength=120):
    col = (20, 24, 30, strength)
    ink_ellipse(d, cx, cy, rx, ry, fill=col, w=2, rng=rng, outline=(0, 0, 0, 0))


# ---------------------------------------------------------------- stickman
def stickman(d, x, y, s, pose="stand", face=1, mood="neutral", rng=None,
             shirt=None, letter=None, book=None, phone=False):
    """Feet at (x, y); head radius s.  Arms anchor at both shoulders."""
    if rng is None:
        rng = random
    lw = max(6, int(D.ART_FLOOR["ink_weight_figure"] * s))
    shirt = shirt if shirt is not None else D.RUST
    hip = (x, y - 3.35 * s)
    sho = (x, y - 6.05 * s)
    headc = (x + 0.05 * s * face, y - 7.35 * s)
    legs = {"stand": [((x - 0.5 * s, y), (x - 0.35 * s, y - 1.6 * s)),
                      ((x + 0.5 * s, y), (x + 0.35 * s, y - 1.6 * s))],
            "walk": [((x + 0.95 * s * face, y - 0.06 * s), (x + 0.55 * s * face, y - 1.7 * s)),
                     ((x - 0.85 * s * face, y), (x - 0.4 * s * face, y - 1.65 * s))],
            "sit": [((x + 0.9 * s * face, y), (x + 0.15 * s * face, y - 1.9 * s)),
                    ((x + 0.55 * s * face, y + 0.1 * s), (x - 0.1 * s * face, y - 1.8 * s))]}[
        {"stand": "stand", "walk": "walk", "reach": "stand", "hold_book": "stand",
         "frozen": "stand", "sit_chair": "sit", "sit_floor": "sit", "despair": "sit",
         "clutch": "stand", "phone": "stand"}[pose]]
    shl = (sho[0] - 0.72 * s, sho[1] + 0.12 * s)
    shr = (sho[0] + 0.72 * s, sho[1] + 0.12 * s)
    arms = {
        "stand": [((x - 0.75 * s * face, y - 3.6 * s), None),
                  ((x + 0.75 * s * face, y - 3.6 * s), None)],
        "walk": [((x + 0.8 * s * face, y - 3.4 * s), None),
                 ((x - 0.8 * s * face, y - 4.1 * s), None)],
        "reach": [((x + 1.75 * s * face, y - 5.1 * s), None),
                  ((x - 0.7 * s * face, y - 3.5 * s), None)],
        "hold_book": [((x + 1.0 * s * face, y - 4.75 * s), None),
                      ((x - 1.0 * s * face, y - 4.75 * s), None)],
        "frozen": [((x + 1.15 * s * face, y - 5.0 * s), None),
                   ((x - 0.95 * s * face, y - 5.0 * s), None)],
        "sit_chair": [((x + 0.85 * s * face, y - 3.7 * s), None),
                      ((x - 0.55 * s * face, y - 3.9 * s), None)],
        "sit_floor": [((x + 1.35 * s * face, y - 4.3 * s), None),
                      ((x - 0.7 * s * face, y - 3.6 * s), None)],
        "despair": [((x - 0.55 * s, y - 6.6 * s), None),
                    ((x + 0.55 * s, y - 6.6 * s), None)],
        "clutch": [((x + 0.95 * s * face, y - 4.9 * s), None),
                   ((x - 0.85 * s * face, y - 4.55 * s), None)],
        "phone": [((x + 1.05 * s * face, y - 6.3 * s), None),
                  ((x - 0.75 * s * face, y - 3.6 * s), None)],
    }[pose]
    for foot, knee in legs:
        ink_line(d, [foot, knee, hip], w=lw, rng=rng)
        ink_ellipse(d, foot[0], foot[1], 0.34 * s, 0.22 * s, fill=D.INK, w=2, rng=rng)
    tw_top, tw_bot = 1.05 * s, 0.8 * s
    torso = [(sho[0] - tw_top, sho[1]), (sho[0] + tw_top, sho[1]),
             (hip[0] + tw_bot, hip[1] + 0.15 * s), (hip[0] - tw_bot, hip[1] + 0.15 * s)]
    d.polygon(torso, fill=D.IVORY)
    d.polygon([(sho[0] - tw_top, sho[1]), (sho[0] + tw_top, sho[1]),
               (sho[0] + tw_bot * 0.96, sho[1] + 1.9 * s),
               (sho[0] - tw_bot * 0.96, sho[1] + 1.9 * s)], fill=shirt)
    ink_path(d, torso, w=lw, rng=rng, closed=True)
    for hand, elb in arms:
        anchor = shr if hand[0] >= x else shl
        ink_line(d, [anchor, hand], w=lw, rng=rng)
        ink_ellipse(d, hand[0], hand[1], 0.3 * s, 0.3 * s, fill=D.INK, w=2, rng=rng)
    ink_ellipse(d, headc[0], headc[1], s * 1.04, s * 1.04, fill=(252, 250, 245),
                w=lw, rng=rng)
    ex, ey = headc[0], headc[1] + 0.08 * s
    er = 0.14 * s

    def brow(dx, tilt):
        ink_line(d, [(ex + dx - 0.22 * s, ey - 0.42 * s + tilt * 0.16 * s),
                     (ex + dx + 0.22 * s, ey - 0.42 * s - tilt * 0.16 * s)],
                 w=max(4, int(0.12 * s)), rng=rng)
    if mood == "shock":
        # wide oval eyes + open mouth (the base dot eyes are NOT drawn:
        # shock faces used to end up with four eyes)
        for dx in (-0.34 * s, 0.34 * s):
            ink_ellipse(d, ex + dx, ey - 0.30 * s, 0.17 * s, 0.13 * s,
                        w=max(4, int(0.1 * s)), rng=rng)
        ink_ellipse(d, ex, ey + 0.62 * s, 0.24 * s, 0.30 * s, fill=D.INK, w=2, rng=rng)
    else:
        for dx in (-0.34 * s, 0.34 * s):
            d.ellipse([ex + dx - er, ey - er, ex + dx + er, ey + er], fill=D.INK)
        if mood == "sad":
            for dx, tl in ((-0.34 * s, 1), (0.34 * s, -1)):
                brow(dx, tl)
            ink_path(d, [(ex - 0.3 * s, ey + 0.72 * s), (ex, ey + 0.52 * s),
                         (ex + 0.3 * s, ey + 0.72 * s)], w=max(5, int(0.13 * s)), rng=rng)
        elif mood == "determined":
            for dx, tl in ((-0.34 * s, -1), (0.34 * s, 1)):
                brow(dx, tl)
            ink_line(d, [(ex - 0.3 * s, ey + 0.62 * s), (ex + 0.3 * s, ey + 0.62 * s)],
                     w=max(5, int(0.13 * s)), rng=rng)
        else:
            ink_path(d, [(ex - 0.3 * s, ey + 0.55 * s), (ex, ey + 0.68 * s),
                         (ex + 0.3 * s, ey + 0.55 * s)], w=max(5, int(0.13 * s)), rng=rng)
    if phone:
        ph = arms[0][0]
        # the phone reads as a phone: dark body + lit screen inset
        blob(d, [(ph[0] - 0.18 * s, ph[1] - 0.75 * s), (ph[0] + 0.18 * s, ph[1] - 0.75 * s),
                 (ph[0] + 0.22 * s, ph[1] + 0.35 * s), (ph[0] - 0.22 * s, ph[1] + 0.35 * s)],
             (40, 44, 52), rng, w=6)
        d.polygon([(ph[0] - 0.11 * s, ph[1] - 0.60 * s), (ph[0] + 0.11 * s, ph[1] - 0.60 * s),
                   (ph[0] + 0.13 * s, ph[1] + 0.15 * s), (ph[0] - 0.13 * s, ph[1] + 0.15 * s)],
                  fill=(168, 200, 240, 220))
    if book is not None:
        bw, bh, col = book
        bx, by = (x + 0.05 * s * face, y - 4.75 * s)
        blob(d, [(bx - bw / 2, by - bh / 2), (bx + bw / 2, by - bh / 2),
                 (bx + bw / 2, by + bh / 2), (bx - bw / 2, by + bh / 2)],
             col, rng, w=max(6, int(0.16 * s)))
        ink_line(d, [(bx, by - bh / 2), (bx, by + bh / 2)], w=max(4, int(0.1 * s)), rng=rng)
    if letter is not None:
        lw_, lh_ = letter
        lx, ly = (x + 0.05 * s * face, y - 4.85 * s)
        blob(d, [(lx - lw_ / 2, ly - lh_ / 2), (lx + lw_ / 2, ly - lh_ / 2 + 0.1 * s),
                 (lx + lw_ / 2, ly + lh_ / 2), (lx - lw_ / 2, ly + lh_ / 2 - 0.1 * s)],
             D.YELLOW_P, rng, w=6)
        squiggles(d, lx - lw_ / 2 + 10, ly - lh_ / 2 + 26, lw_ - 20, 4, rng,
                  gap=int(lh_ / 5))
    return headc


# ---------------------------------------------------------------- props
def book_row(d, x, y, w_, hmax, rng):
    xx = x
    while xx < x + w_ - 20:
        bw = rng.uniform(34, 62)
        bh = rng.uniform(hmax * 0.55, hmax)
        lean = rng.uniform(-4, 4) if rng.random() < 0.3 else 0
        col = rng.choice([D.RUST, D.MUSTARD, D.SAGE, (110, 131, 149), (138, 107, 79),
                          D.TEAL, D.RUST_D, (228, 220, 202)])
        pts = [(xx, y - bh), (xx + bw, y - bh + lean), (xx + bw, y), (xx, y)]
        d.polygon(pts, fill=col)
        ink_path(d, pts, w=6, rng=rng, closed=True)
        if rng.random() < 0.5:
            ink_line(d, [(xx + bw * 0.2, y - bh * 0.72), (xx + bw * 0.8, y - bh * 0.72)],
                     w=4, rng=rng, fill=(255, 255, 255, 140))
        xx += bw + rng.uniform(2, 8)


def bookshelf(d, x, y, w_, h_, rng, rows=5):
    blob(d, [(x, y), (x + w_, y), (x + w_, y - h_), (x, y - h_)], (94, 72, 52), rng, w=10)
    rh = h_ / rows
    for i in range(rows):
        ry = y - i * rh
        ink_line(d, [(x, ry - rh), (x + w_, ry - rh)], w=8, rng=rng)
        book_row(d, x + 16, ry - rh + 6, w_ - 32, rh * 0.8, rng)


def squiggles(d, x, y, w_, n, rng, gap=34, dark=(96, 84, 60)):
    for i in range(n):
        yy = y + i * gap
        xx = x
        while xx < x + w_:
            seg = rng.uniform(30, 90)
            up = rng.choice([1, -1])
            y0, y1 = sorted((yy - 10 * up, yy + 10 * up))
            d.arc([xx, y0, xx + seg, y1], 200 if up > 0 else 20,
                  340 if up > 0 else 160, fill=dark, width=6)
            xx += seg * rng.uniform(0.7, 0.95)


def hand_word(d, x, y, word, size, rng, fill=(250, 248, 242)):
    glyphs = {
        'D': [[(0, 0), (0, 1.4)], [(0, 0), (0.5, 0.05), (0.74, 0.35), (0.74, 1.05), (0.5, 1.35), (0, 1.4)]],
        'U': [[(0, 0), (0, 1.02), (0.28, 1.38), (0.72, 1.38), (1, 1.02), (1, 0)]],
        'N': [[(0, 1.4), (0, 0), (1, 1.4), (1, 0)]],
        'E': [[(0.95, 0), (0, 0), (0, 1.4), (0.95, 1.4)], [(0, 0.68), (0.7, 0.68)]],
    }
    lw_ = max(6, int(size * 0.16))
    cx = x
    for ch in word:
        for stroke in glyphs.get(ch, []):
            pts = [(cx + px * size, y + py * size) for (px, py) in stroke]
            ink_path(d, pts, w=lw_, rng=rng, fill=fill)
        cx += (1 + 0.35) * size


# Full hand-lettered caps (unit boxes 0..1 wide, 0..1.4 tall) — the kit's
# sanctioned way to letter signage and branded props (Paxiul marks, story
# place names).  Straight-stroke caps; the ink wobble + smoothed joints make
# them read hand-painted, native to the B2 language.
GLYPHS2 = {
    'A': [[(0, 1.4), (0.5, 0), (1, 1.4)], [(0.2, 0.9), (0.8, 0.9)]],
    'B': [[(0, 0), (0, 1.4)],
          [(0, 0), (0.5, 0.03), (0.7, 0.2), (0.7, 0.48), (0.5, 0.65), (0, 0.66)],
          [(0.5, 0.65), (0.78, 0.8), (0.78, 1.18), (0.5, 1.37), (0, 1.4)]],
    'C': [[(0.92, 0.22), (0.55, 0.02), (0.22, 0.1), (0.05, 0.45), (0.05, 0.95),
           (0.22, 1.3), (0.55, 1.38), (0.92, 1.18)]],
    'D': [[(0, 0), (0, 1.4)],
          [(0, 0), (0.5, 0.05), (0.74, 0.35), (0.74, 1.05), (0.5, 1.35), (0, 1.4)]],
    'E': [[(0.95, 0), (0, 0), (0, 1.4), (0.95, 1.4)], [(0, 0.68), (0.7, 0.68)]],
    'F': [[(0.95, 0), (0, 0), (0, 1.4)], [(0, 0.66), (0.68, 0.66)]],
    'G': [[(0.92, 0.22), (0.55, 0.02), (0.22, 0.1), (0.05, 0.45), (0.05, 0.95),
           (0.22, 1.3), (0.55, 1.38), (0.88, 1.2), (0.95, 0.85)],
          [(0.95, 0.85), (0.55, 0.85)]],
    'H': [[(0, 0), (0, 1.4)], [(1, 0), (1, 1.4)], [(0, 0.7), (1, 0.7)]],
    'I': [[(0.15, 0), (0.75, 0)], [(0.45, 0), (0.45, 1.4)], [(0.15, 1.4), (0.75, 1.4)]],
    'J': [[(0.7, 0), (0.7, 1.05), (0.5, 1.32), (0.2, 1.38), (0.03, 1.18)]],
    'K': [[(0, 0), (0, 1.4)], [(0.92, 0), (0.02, 0.72), (0.92, 1.4)]],
    'L': [[(0, 0), (0, 1.4), (0.85, 1.4)]],
    'M': [[(0, 1.4), (0, 0), (0.5, 0.85), (1, 0), (1, 1.4)]],
    'N': [[(0, 1.4), (0, 0), (1, 1.4), (1, 0)]],
    'O': [[(0.5, 0.03), (0.85, 0.2), (1, 0.55), (1, 0.85), (0.85, 1.2), (0.5, 1.37),
           (0.15, 1.2), (0, 0.85), (0, 0.55), (0.15, 0.2), (0.5, 0.03)]],
    'P': [[(0, 0), (0, 1.4)],
          [(0, 0), (0.5, 0.03), (0.72, 0.22), (0.72, 0.48), (0.5, 0.66), (0, 0.66)]],
    'Q': [[(0.5, 0.03), (0.85, 0.2), (1, 0.55), (1, 0.85), (0.85, 1.2), (0.5, 1.37),
           (0.15, 1.2), (0, 0.85), (0, 0.55), (0.15, 0.2), (0.5, 0.03)],
          [(0.62, 0.95), (1.02, 1.42)]],
    'R': [[(0, 0), (0, 1.4)],
          [(0, 0), (0.5, 0.03), (0.72, 0.22), (0.72, 0.48), (0.5, 0.66), (0, 0.66)],
          [(0.38, 0.66), (0.95, 1.4)]],
    'S': [[(0.9, 0.2), (0.6, 0.03), (0.28, 0.06), (0.1, 0.26), (0.14, 0.5), (0.4, 0.62),
           (0.68, 0.74), (0.9, 0.9), (0.9, 1.14), (0.68, 1.33), (0.32, 1.37), (0.08, 1.2)]],
    'T': [[(0.02, 0), (0.98, 0)], [(0.5, 0), (0.5, 1.4)]],
    'U': [[(0, 0), (0, 1.02), (0.28, 1.38), (0.72, 1.38), (1, 1.02), (1, 0)]],
    'V': [[(0, 0), (0.5, 1.4), (1, 0)]],
    'W': [[(0, 0), (0.22, 1.4), (0.5, 0.55), (0.78, 1.4), (1, 0)]],
    'X': [[(0, 0), (1, 1.4)], [(1, 0), (0, 1.4)]],
    'Y': [[(0, 0), (0.5, 0.62)], [(1, 0), (0.5, 0.62)], [(0.5, 0.62), (0.5, 1.4)]],
    'Z': [[(0.02, 0), (0.98, 0), (0.02, 1.4), (0.98, 1.4)]],
    "'": [[(0.5, 0.15), (0.5, 0.55)]],
    '-': [[(0.05, 0.6), (0.95, 0.6)]],
    '.': [[(0.42, 1.28), (0.52, 1.32)]],
}
_ADV = 1.0 + 0.35          # glyph advance in units
_SPACE = 0.55              # extra advance for a space


def text_width(text, size):
    """Rendered width of hand_word2 text, for centring."""
    w = 0.0
    for ch in text.upper():
        w += _ADV if ch != ' ' else _SPACE
    return w * size


def hand_word2(d, x, y, text, size, rng, fill=(250, 248, 242), weight=0.16):
    """Letter arbitrary caps text in the kit's hand-painted style. x = left."""
    lw_ = max(5, int(size * weight))
    cx = x
    for ch in text.upper():
        if ch == ' ':
            cx += _SPACE * size
            continue
        for stroke in GLYPHS2.get(ch, []):
            pts = [(cx + px * size, y + py * size) for (px, py) in stroke]
            ink_path(d, pts, w=lw_, rng=rng, fill=fill)
        cx += _ADV * size


def steaming(d, x, y, rng, s=1.0):
    for dx in (-14 * s, 12 * s):
        pts = [(x + dx, y)]
        cy = y
        while cy > y - 150 * s:
            cy -= 22 * s
            pts.append((x + dx + rng.uniform(-9, 9) * s, cy))
        ink_line(d, pts, w=5, rng=rng, fill=(210, 200, 170, 150))


def dust_motes(d, box, n, rng):
    for _ in range(n):
        x = rng.uniform(box[0], box[2]); y = rng.uniform(box[1], box[3])
        r = rng.uniform(2.5, 6)
        d.ellipse([x - r, y - r, x + r, y + r], fill=(255, 250, 235, 110))


def lamp_hanging(d, x, top, floor_y, rng, s=1.0):
    """Pendant lamp: cord, DOWNWARD cone shade, glowing bulb, pool on floor."""
    ink_line(d, [(x, top), (x, top + 420 * s)], w=8, rng=rng)
    d.polygon([(x - 70 * s, top + 420 * s), (x + 70 * s, top + 420 * s),
               (x + 110 * s, top + 600 * s), (x - 110 * s, top + 600 * s)],
              fill=D.MUSTARD)
    ink_path(d, [(x - 70 * s, top + 420 * s), (x + 70 * s, top + 420 * s),
                 (x + 110 * s, top + 600 * s), (x - 110 * s, top + 600 * s),
                 (x - 70 * s, top + 420 * s)], w=8, rng=rng)
    d.ellipse([x - 18 * s, top + 600 * s, x + 18 * s, top + 636 * s], fill=(255, 232, 160))


def lamp_desk(d, x, base_y, rng, s=1.0):
    """Desk lamp: base, arm up-left, DOWNWARD-opening shade, bulb."""
    d.rectangle([x - 30 * s, base_y - 100 * s, x + 30 * s, base_y], fill=(94, 72, 52))
    ink_line(d, [(x, base_y - 60 * s), (x - 20 * s, base_y - 345 * s)], w=10, rng=rng)
    d.polygon([(x - 100 * s, base_y - 455 * s), (x + 60 * s, base_y - 455 * s),
               (x + 95 * s, base_y - 355 * s), (x - 135 * s, base_y - 355 * s)],
              fill=(214, 172, 92))
    ink_path(d, [(x - 100 * s, base_y - 455 * s), (x + 60 * s, base_y - 455 * s),
                 (x + 95 * s, base_y - 355 * s), (x - 135 * s, base_y - 355 * s),
                 (x - 100 * s, base_y - 455 * s)], w=8, rng=rng)
    d.ellipse([x - 58 * s, base_y - 355 * s, x + 28 * s, base_y - 322 * s],
              fill=(255, 214, 130))
