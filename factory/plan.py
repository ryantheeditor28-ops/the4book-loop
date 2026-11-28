#!/usr/bin/env python3
"""The factory beat plan: the approved shot skeleton, re-timed to the VO.

The 62 (still, move, zoom, anchors) framings are the approved film's — they
aim at named anchors and pass the same gates.  Only the timings are dynamic:
sentences are synthesized, word timings split them back into the 62 clauses,
and beat boundaries land on word boundaries exactly like the approved edit.

Exports (set by build()):  CUTS, CARDS, DUR, TITLE_BOX  — the same shapes
cuts.py used, so the renderer and the checker consume them unchanged.
"""
from __future__ import annotations

import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import design as D

W, H = D.W, D.H
FPS = 30
VOICE_LEAD = 0.15          # VO starts a beat-nudge after the cut (approved)
SENT_GAP = 0.14            # breath between sentences (speech-anchored)
LEAD_IN = 0.35             # silence before the first word
TRAIL_OUT = 1.0            # silence after the last word

# ---------------------------------------------------------------- skeleton
# (still, move, z0, z1, (anchor, dx, dy), (anchor, dx, dy), flags) — verbatim
# framings from the approved 62-beat cut plan.
SKELETON = [
    ("s01", "push",  1.02, 1.14, ("facade", 0, 300),     ("door", -70, 435),     {}),
    ("s02", "sink",  1.10, 1.26, ("aisle", 0, -1050),    ("aisle", 0, -650),     {}),
    ("s02", "rise",  1.32, 1.42, ("shelf_r", -240, 900), ("shelf_r", -300, -400), {}),
    ("s04", "push",  1.50, 1.60, ("cover", 0, 1200),     ("cover", 0, 1000),     {}),
    ("s03", "punch", 1.70, 1.78, ("row_top", 0, 0),      ("row_top", 0, 50),     {}),
    ("s03", "punch", 1.58, 1.85, ("row_low", 70, -530),  ("dune", 0, 0),         {}),
    ("s04", "sink",  1.35, 1.55, ("dune_title", -20, 130), ("sticker", -365, -110), {}),
    ("s04", "punch", 1.90, 2.00, ("sticker", 0, 60),     ("sticker", 0, 60),     {}),
    ("s05", "hold",  1.45, 1.52, ("book", 0, 0),         ("book", 0, 0),         {}),
    ("s04", "pull",  1.60, 1.48, ("cover", 0, 0),        ("cover", 0, -50),      {}),
    ("s06", "push",  1.08, 1.20, ("register", 320, 680), ("book", -210, 445),    {}),
    ("s06", "pan",   1.42, 1.50, ("book", 0, 0),         ("cup", 0, 50),         {}),
    ("s07", "push",  1.00, 1.10, ("desk", 0, 0),         ("open_book", -20, 70), {"dip": True}),
    ("s07", "push",  1.28, 1.48, ("open_book", 0, 0),    ("open_book", 0, -20),  {}),
    ("s07", "rise",  1.55, 1.95, ("open_book", 200, -500), ("sheet", 0, 0),      {}),
    ("s08", "push",  1.55, 1.68, ("letter", 0, 20),      ("letter", 0, -30),     {}),
    ("s09", "push",  1.22, 1.42, ("dateline", 190, 200), ("dateline", 190, -100), {}),
    ("s08", "rise",  1.45, 1.55, ("text", 10, -600),     ("text", 10, 150),      {}),
    ("s18", "push",  1.12, 1.48, ("bench", 100, -300),   ("bench", 100, 0),      {}),
    ("s08", "hold",  1.50, 1.60, ("text", -130, -50),    ("text", -130, 0),      {}),
    ("s09", "push",  1.35, 1.65, ("text", 50, 50),       ("text", 40, 300),      {}),
    ("s09", "sink",  1.68, 1.75, ("signature", 270, -640), ("signature", 320, -240), {}),
    ("s10", "push",  1.02, 1.18, ("hero_head", -8, 643), ("hero_head", -8, 543), {}),
    ("s10", "push",  1.42, 1.58, ("letter", 0, 5),       ("letter", 0, 0),       {}),
    ("s11", "push",  1.15, 1.45, ("cover", 0, 100),      ("stamp", 0, 20),       {}),
    ("s11", "punch", 1.65, 1.92, ("stamp", 0, 0),        ("stamp", 0, 0),        {}),
    ("s12", "push",  1.00, 1.10, ("hero_head", -10, 566), ("desk", 0, 150),      {}),
    ("s12", "push",  1.22, 1.42, ("screen", 0, 60),      ("screen", -10, -10),   {}),
    ("s13", "rise",  1.38, 1.52, ("headline", -220, 260), ("text", -80, -50),    {}),
    ("s13", "push",  1.28, 1.55, ("glass", 0, 0),        ("glass", 0, 0),        {}),
    ("s12", "pan",   1.32, 1.38, ("sticky_l", 345, -10), ("mug", -280, -80),     {}),
    ("s13", "punch", 1.65, 1.98, ("photo", 0, 0),        ("photo", 0, -10),      {}),
    ("s09", "punch", 1.45, 1.75, ("photo", 0, 0),        ("photo", 0, 0),        {}),
    ("s25", "push",  1.10, 1.50, ("page", 0, 150),       ("avatar", 0, 80),      {}),
    ("s26", "push",  1.22, 1.58, ("screen", 0, 100),     ("bubble", -60, -30),   {}),
    ("s12", "pull",  1.48, 1.22, ("screen", -10, -10),   ("hero_head", -10, 366), {}),
    ("s27", "push",  1.35, 1.62, ("screen", 0, 500),     ("reply", -40, -120),   {}),
    ("s28", "punch", 1.50, 1.78, ("screen", 0, 80),      ("answer", 0, -140),    {}),
    ("s15", "push",  1.12, 1.32, ("face", -9, 626),      ("face", -9, 526),      {}),
    ("s16", "push",  1.00, 1.18, ("man_head", -8, 849),  ("man_head", -8, 749),  {"dip": True}),
    ("s17", "pan",   1.12, 1.22, ("house", 0, 150),      ("sign", 195, -90),     {}),
    ("s17", "punch", 1.48, 1.62, ("sign", 0, 0),         ("sign", 0, -10),       {}),
    ("s18", "push",  1.08, 1.28, ("bench", 0, 0),        ("bench", 0, 100),      {}),
    ("s13", "hold",  1.58, 1.64, ("text", 100, 0),       ("text", 100, 0),       {}),
    ("s17", "pull",  1.30, 1.10, ("house", 0, 250),      ("house", 0, 300),      {}),
    ("s24", "punch", 1.78, 1.88, ("pool", 10, 0),        ("pool", 10, -20),      {}),
    ("s18", "push",  1.05, 1.32, ("bench", 100, -200),   ("bench", 100, 100),    {"dip": True}),
    ("s19", "push",  1.08, 1.20, ("door", -170, 50),     ("door", -220, 200),    {}),
    ("s19", "push",  1.35, 1.52, ("tenants", -510, 90),  ("tenants", -560, 40),  {}),
    ("s18", "push",  1.18, 1.32, ("hero_head", 207, 642), ("hero_head", 107, 742), {}),
    ("s20", "push",  1.28, 1.58, ("arm", -370, 600),     ("hand", 0, -40),       {}),
    ("s20", "punch", 1.72, 1.78, ("hollow", -40, 50),    ("hollow", 0, 10),      {}),
    ("s21", "punch", 1.45, 1.65, ("bonds", -20, -30),    ("bonds", 20, -50),     {}),
    ("s21", "pan",   1.42, 1.52, ("bonds", -270, 100),   ("deed", 10, 20),       {}),
    ("s22", "push",  1.18, 1.32, ("window", -650, 1500), ("face", 91, 450),      {}),
    ("s22", "push",  1.42, 1.58, ("face", 41, 400),      ("face", 11, 350),      {}),
    ("s09", "punch", 1.68, 1.82, ("photo", 0, 0),        ("photo", 0, -10),      {}),
    ("s23", "push",  1.15, 1.30, ("book", 0, -180),      ("book", 0, 0),         {}),
    ("s23", "pan",   1.35, 1.42, ("cup_l", -40, -20),    ("book", -5, 10),       {}),
    ("s04", "punch", 1.55, 1.90, ("planet", 40, 300),    ("sticker", 0, -10),    {}),
    ("s24", "push",  1.12, 1.38, ("book", 0, -20),       ("book", 0, -40),       {}),
    ("s08", "pull",  1.42, 1.04, ("letter", 0, -30),     ("letter", 0, -60),     {"end_fade": D.END_FADE}),
]

# which beat each global card rides on
CARD_BEATS = [7, 16, 20, 25, 36, 39, 46, 53]

CUTS = None
CARDS = None
DUR = None
TITLE_BOX = None
SPANS = None        # per-clause (t0, t1) on the VO timeline
SENT_T0 = None      # per-sentence placement (for the audio mix)


# ---------------------------------------------------------------- timing
def sentence_groups(clauses):
    """Split the 62 clauses into sentences; returns [(text, (c0, w0), (c1, w1))]
    where (clause_idx, word_idx) mark the sentence's first and last word."""
    sents, cur, start = [], [], (0, 0)
    word_counts = [len(c.split()) for c in clauses]
    ci, wi = 0, 0
    for ci, text in enumerate(clauses):
        words = text.split()
        for wi, w in enumerate(words):
            cur.append(w)
            if re.search(r'[.!?,;:]$', w) and re.search(r'[.!?]$', w):
                sents.append((" ".join(cur), start, (ci, wi)))
                cur = []
                if ci + 1 < len(clauses) or wi + 1 < len(words):
                    nxt_wi, nxt_ci = wi + 1, ci
                    if nxt_wi >= word_counts[ci]:
                        nxt_ci, nxt_wi = ci + 1, 0
                    start = (nxt_ci, nxt_wi)
    if cur:
        sents.append((" ".join(cur), start, (len(clauses) - 1, word_counts[-1] - 1)))
    return sents


import re  # noqa: E402 (used by sentence_groups above)


def _coords(c0, w0, c1, w1, counts):
    """True (clause, word) coordinates from (c0,w0) to (c1,w1) inclusive."""
    ci, wi = c0, w0
    while True:
        yield ci, wi
        if (ci, wi) == (c1, w1):
            return
        wi += 1
        if wi >= counts[ci]:
            ci += 1
            wi = 0


def build(spec, clauses, segs, anchors):
    """segs: per-sentence [{mp3, dur, words}] from voice.synth for the
    sentence groups of these clauses.  Builds CUTS/CARDS/DUR globals."""
    global CUTS, CARDS, DUR, TITLE_BOX, SPANS, SENT_T0
    groups = sentence_groups(clauses)
    assert len(groups) == len(segs), f"{len(groups)} sentences vs {len(segs)} segments"
    counts = [len(c.split()) for c in clauses]

    # sentence placement on the VO timeline — anchored to actual speech
    # (word events), never to file length: each sentence begins SENT_GAP
    # after the previous sentence's last word ends, so the read flows
    # continuously like the approved film's single-track narration.
    sent_t0, cursor = [], LEAD_IN
    for g, s in zip(groups, segs):
        sent_t0.append(cursor - s["speech_start"])
        cursor += (s["speech_end"] - s["speech_start"]) + SENT_GAP
    SENT_T0 = sent_t0

    # word -> timeline map: (clause, wordidx) -> (start, end).
    # TTS word events don't always match text tokens (dates, numbers), so
    # when counts differ the sentence's real audio span is divided across
    # its skeleton words by character share — still anchored to real speech.
    word_pos = {}
    for (text, (c0, w0), (c1, w1)), s, t0 in zip(groups, segs, sent_t0):
        coords = list(_coords(c0, w0, c1, w1, counts))
        ev = s["words"]
        skels = text.split()
        if len(ev) == len(coords):
            pairs = [(coords[i], ev[i]["t0"], ev[i]["t1"]) for i in range(len(coords))]
        else:
            total_chars = sum(len(w) + 1 for w in skels)
            t_first, t_last = ev[0]["t0"], ev[-1]["t1"]
            acc, pairs = 0, []
            for i, w in enumerate(skels):
                f0 = acc / total_chars
                acc += len(w) + 1
                f1 = acc / total_chars
                pairs.append((coords[i], t_first + (t_last - t_first) * f0,
                              t_first + (t_last - t_first) * f1))
        for (ci, wi), a, b in pairs:
            word_pos[(ci, wi)] = (t0 + a, t0 + b)

    # clause audio spans
    n = len(clauses)
    spans = []
    for ci in range(n):
        keys = [k for k in word_pos if k[0] == ci]
        assert keys, f"clause {ci} has no words"
        s0 = min(word_pos[k][0] for k in keys)
        s1 = max(word_pos[k][1] for k in keys)
        spans.append((s0, s1))

    # beat boundaries: midpoints of the inter-clause gaps; when speech is
    # continuous (mid-sentence cut), the boundary lands on the word end
    bounds = [0.0]
    for i in range(n - 1):
        end_i, start_next = spans[i][1], spans[i + 1][0]
        b = (end_i + start_next) / 2 if start_next > end_i + 0.05 else end_i + 0.06
        bounds.append(max(b, bounds[-1] + 0.85))     # every beat readable
    total = max(spans[-1][1] + TRAIL_OUT, bounds[-1] + 0.9)
    bounds.append(total)
    SPANS = spans

    CUTS = []
    for i, (still, move, z0, z1, a0, a1, flags) in enumerate(SKELETON):
        fl = dict(flags)
        if i == n - 1:
            fl["end_fade"] = D.END_FADE
        CUTS.append((round(bounds[i], 3), round(bounds[i + 1], 3), still, move,
                     z0, z1, a0, a1, fl))
    DUR = round(bounds[-1], 3)

    cs = narration_cards(spec, CUTS)
    CARDS = cs
    TITLE_BOX = scenes_title_box(spec)
    return validate(anchors)


def narration_cards(spec, cuts):
    import narration
    out = []
    for (main, sub), bi in zip(narration.cards(spec), CARD_BEATS):
        t0 = cuts[bi][0] + 0.10
        dur = min(3.5, max(2.0, cuts[bi][1] - cuts[bi][0] + 0.6))
        out.append((main, sub, round(t0, 3), round(t0 + dur, 3)))
    return out


def scenes_title_box(spec):
    import scenes
    return scenes.title_box()


# ---------------------------------------------------------------- gates
_ANCHORS = None


def _load_anchors(anchors):
    global _ANCHORS
    _ANCHORS = anchors


def anchor_pos(sid, ref):
    name, dx, dy = ref
    a = _ANCHORS[sid][name]
    return (a[0] + dx, a[1] + dy)


def target(i, end):
    c = CUTS[i]
    return anchor_pos(c[2], c[6] if end == 0 else c[7])


def _window(z, tx, ty):
    w, h = W / z, H / z
    x0 = min(max(tx - w / 2, 0), W - w)
    y0 = min(max(ty - h / 2, 0), H - h)
    return x0, y0, x0 + w, y0 + h


def validate(anchors=None):
    if anchors is not None:
        _load_anchors(anchors)
    t = 0.0
    for i, c in enumerate(CUTS):
        t0, t1, sid, move, z0, z1, a0, a1, flags = c
        assert abs(t0 - t) < 0.02, f"beat {i}: boundary {t0} != {t:.3f}"
        assert t1 > t0, f"beat {i}: bad duration"
        assert 1.0 <= z0 <= D.Z_MAX and 1.0 <= z1 <= D.Z_MAX, f"beat {i}: zoom"
        if move in ("push", "punch", "sink", "rise"):
            assert z1 >= z0 - 0.001, f"beat {i}: {move} must zoom in"
        if move in ("pull",):
            assert z1 <= z0 + 0.001, f"beat {i}: pull must zoom out"
        if move == "pan":
            assert abs(z1 - z0) <= 0.12, f"beat {i}: pan holds zoom"
        assert sid in _ANCHORS, f"beat {i}: no anchors for {sid}"
        for ref in (a0, a1):
            assert ref[0] in _ANCHORS[sid], f"beat {i}: anchor {ref[0]} missing on {sid}"
        for (z, ref) in ((z0, a0), (z1, a1)):
            tx, ty = anchor_pos(sid, ref)
            x0, y0, x1, y1 = _window(z, tx, ty)
            assert x0 + 40 <= tx <= x1 - 40 and y0 + 60 <= ty <= y1 - 60, \
                f"beat {i}: anchor {ref[0]} unreachable at z={z}"
        if i and CUTS[i - 1][2] == sid:
            p = CUTS[i - 1]
            w_prev = _window(p[5], *target(i - 1, 1))
            w_now = _window(z0, *target(i, 0))
            ix = max(0.0, min(w_prev[2], w_now[2]) - max(w_prev[0], w_now[0]))
            iy = max(0.0, min(w_prev[3], w_now[3]) - max(w_prev[1], w_now[1]))
            inter = ix * iy
            a1_ = (w_prev[2] - w_prev[0]) * (w_prev[3] - w_prev[1])
            a2_ = (w_now[2] - w_now[0]) * (w_now[3] - w_now[1])
            iou = inter / (a1_ + a2_ - inter)
            dz = abs((z0 + z1) / 2 - (p[4] + p[5]) / 2)
            assert iou <= 0.75 or dz >= 0.25, \
                f"beat {i}: same still, framing barely changes (IoU {iou:.2f}, dz {dz:.2f})"
        t = t1
    assert abs(t - DUR) < 0.05, f"timeline ends at {t} vs {DUR}"
    for (main, sub, c0, c1) in CARDS:
        assert 0 <= c0 < c1 <= DUR, f"card {main!r} outside timeline"
    return len(CUTS)
