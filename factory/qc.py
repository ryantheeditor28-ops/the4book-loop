#!/usr/bin/env python3
"""Quality checker for 'The $4 Book' — pixel-level visual bug detection.

Scans stills/*.png and output/film.mp4 for drawing/animation bugs and writes
  build/qc/report.md, build/qc/report.json, build/qc/evidence/*.png

Purely pixel-based: it knows nothing about the drawing code, only about the
render contract (cuts.py 62-beat timeline, falling back to scenes.json,
plus film.ass caption timings).

Still detectors
  arms_from_neck  both arm strokes radiating from one node at chest top
                  (ray-sampling: strokes must leave the node in diverging
                  diagonal directions on both sides)
  stamp_empty     red stamp/ellipse ring with nothing inside it
  flat_room       no wall/floor separation around a grounded figure
  ground_shadow   grounded figure with no contact shadow under the feet
  props_dup       suspicious duplicated/overlapping prop shapes (info)

Video detectors
  black_flash / dead_frame / motion_glitch / missing_cut /
  caption_missing / card_missing / card_collision / art_mismatch

Usage:  python qc.py [stills] [video] [all]
"""
import json, os, re, sys, math
import numpy as np
import cv2

import design as D
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
STILLS = os.path.join(ROOT, "build", "stills")
BUILD = os.path.join(ROOT, "build")
OUTDIR = os.path.join(ROOT, "build")
QCDIR = os.path.join(BUILD, "qc")
EVIDIR = os.path.join(QCDIR, "evidence")

CFG = dict(fps=30, width=D.OW, height=D.OH, duration=None)
FPS = CFG["fps"]
W_OUT, H_OUT = CFG["width"], CFG["height"]

# working resolution: stills are processed at half size (1080x1920)
SCALE = 0.5

# ---------------------------------------------------------------- report infra
FLAGS = []          # list of dicts


def flag(scene, detector, severity, detail, bbox=None, t=None, evidence=None):
    if bbox is not None:
        bbox = [float(v) for v in bbox]
    # dedupe: same scene+detector near the same location
    for fl in FLAGS:
        if fl["scene"] == scene and fl["detector"] == detector:
            if bbox and fl["bbox"]:
                dx = (bbox[0] + bbox[2]) / 2 - (fl["bbox"][0] + fl["bbox"][2]) / 2
                dy = (bbox[1] + bbox[3]) / 2 - (fl["bbox"][1] + fl["bbox"][3]) / 2
                if math.hypot(dx, dy) < 140:
                    return
            elif t is not None and fl.get("t") is not None and abs(t - fl["t"]) < 0.5:
                return
    FLAGS.append(dict(scene=scene, detector=detector, severity=severity,
                      detail=detail, bbox=bbox, t=t, evidence=evidence))


def save_evidence(name, rgb, box, mark=None):
    """crop box (x0,y0,x1,y1) from the working array, optionally mark point."""
    x0, y0, x1, y1 = [int(v) for v in box]
    h, w = rgb.shape[:2]
    x0, y0 = max(0, x0), max(0, y0)
    x1, y1 = min(w, x1), min(h, y1)
    crop = rgb[y0:y1, x0:x1].copy()
    if mark is not None:
        mx, my = int(mark[0] - x0), int(mark[1] - y0)
        cv2.circle(crop, (mx, my), max(8, int(0.08 * (x1 - x0))), (0, 0, 255), 3)
    path = os.path.join(EVIDIR, name + ".png")
    cv2.imwrite(path, cv2.cvtColor(crop, cv2.COLOR_RGB2BGR))
    return path


# ---------------------------------------------------------------- primitives
def load_still(sid):
    """Return (rgb working array at SCALE, gray uint8)."""
    p = os.path.join(STILLS, sid + ".png")
    img = cv2.cvtColor(cv2.imread(p), cv2.COLOR_BGR2RGB)
    img = cv2.resize(img, None, fx=SCALE, fy=SCALE, interpolation=cv2.INTER_AREA)
    gray = cv2.cvtColor(img, cv2.COLOR_RGB2GRAY)
    return img, gray


def local_masks(gray):
    """Ink + bright-region masks via local contrast against two median
    scales.  dark:  pixel clearly darker than its 61px neighbourhood
    (ink stroke edges of any width, on any background).
    bright: pixel clearly brighter than its 201px neighbourhood (the big
    flat fills: head interiors, torso, letter paper).
    ink:   dark plus solid dark cores (gray << wide-window median) so that
    merged stroke junctions and filled shapes stay in the mask."""
    g = gray.astype(np.int16)
    medL = cv2.medianBlur(gray, 61).astype(np.int16)
    medW = cv2.medianBlur(gray, 201).astype(np.int16)
    dark = (medL - g) > 12
    bright = (g - medW) > 20
    ink = dark | (g < np.minimum(medW - 40, 100))
    return dark, bright, ink


def fill_dark_holes(dark, max_area=14000):
    """Solid ink fills (hand disks, merged nodes) so stroke connectivity
    survives: fill enclosed non-dark pockets inside dark regions."""
    inv = (~dark).astype(np.uint8)
    n, lab, stats, _ = cv2.connectedComponentsWithStats(inv, 4)
    Hh, Ww = dark.shape
    out = dark.copy()
    for i in range(1, n):
        x, y, w, h, area = stats[i]
        if area > max_area:
            continue
        if x == 0 or y == 0 or x + w >= Ww or y + h >= Hh:
            continue
        out[lab == i] = True
    return out


# ---------------------------------------------------------------- head finder
def find_heads(gray, dark, bright):
    """Detect stick-figure heads: a large bright circular interior enclosed
    by an ink ring, with two compact eye dots mirror-symmetric about the
    vertical axis. Works on paper and dark scenes. Returns [(cx, cy, r)]."""
    Hh, Ww = gray.shape
    b = bright.astype(np.uint8)
    b = cv2.morphologyEx(b, cv2.MORPH_CLOSE, np.ones((5, 5), np.uint8))
    n, lab, stats, cent = cv2.connectedComponentsWithStats(b, 8)
    cands = []
    for i in range(1, n):
        x, y, w, h, area = stats[i]
        if area < 5000 or area > 160000:
            continue
        if x == 0 or y == 0 or x + w >= Ww or y + h >= Hh:
            continue
        asp = w / max(1e-6, h)
        fillr = area / max(1e-6, float(w * h))
        if not (0.68 <= asp <= 1.45 and fillr >= 0.28):
            continue
        # radius from the bbox (face features eat the area of shock faces)
        cands.append((float(cent[i][0]), float(cent[i][1]),
                      max(w, h) / 2.0))
    ys = np.arange(Hh, dtype=np.float32)[:, None]
    xs = np.arange(Ww, dtype=np.float32)[None, :]
    out = []
    for (cx0, cy0, r0) in cands:
        cx, cy, r = cx0, cy0, r0 * 1.10   # interior radius -> true head radius
        if cx < r * 0.6 or cy < r * 0.6 or cx > Ww - r * 0.6 or cy > Hh - r * 0.6:
            continue
        d = np.sqrt((ys - cy) ** 2 + (xs - cx) ** 2)
        ins = d <= r * 0.70
        ringm = (d >= r * 0.90) & (d <= r * 1.28)
        outs = (d >= r * 1.45) & (d <= r * 1.90)
        if ins.sum() < 400 or ringm.sum() < 300 or outs.sum() < 300:
            continue
        v_in = float(np.median(gray[ins]))
        v_ring = float(np.median(gray[ringm]))
        v_out = float(np.median(gray[outs]))
        if (v_in - v_ring) < 20 or (v_in - v_out) < 8:
            continue
        # a drawn ink ring must actually surround the disk (or the brightness
        # step across it must be decisive - dark-scene rings half-register)
        ring_ink = float(dark[ringm].mean())
        if ring_ink < 0.25 and (v_in - v_ring) < 60:
            continue
        # interior mostly free of strokes
        interior = ins & ~dark
        if interior.sum() < 0.60 * ins.sum():
            continue
        # face: two compact eye dots roughly mirror-symmetric about x=cx
        cen = (d <= r * 0.50) & dark
        nc, lc, sc, cc = cv2.connectedComponentsWithStats(cen.astype(np.uint8), 8)
        dots = [sc[j] for j in range(1, nc) if 40 <= sc[j][4] <= 6000
                and sc[j][2] <= 0.42 * r and sc[j][3] <= 0.42 * r]
        pair = False
        for a in range(len(dots)):
            for b2 in range(a + 1, len(dots)):
                axc = dots[a][0] + dots[a][2] / 2.0 - cx
                bxc = dots[b2][0] + dots[b2][2] / 2.0 - cx
                ayc = dots[a][1] + dots[a][3] / 2.0 - cy
                byc = dots[b2][1] + dots[b2][3] / 2.0 - cy
                if (abs(ayc - byc) <= 0.30 * r
                        and 0.25 * r <= abs(axc - bxc) <= 1.25 * r
                        and abs(abs(axc) - abs(bxc)) <= 0.45 * r):
                    pair = True
        if not pair:
            continue
        score = min(v_in - v_ring, 80) / 80 + ring_ink * 0.5
        out.append((cx, cy, r, score))
    out.sort(key=lambda t: -t[3])
    kept = []
    for h in out:
        if any((h[0] - k[0]) ** 2 + (h[1] - k[1]) ** 2 < (0.9 * max(h[2], k[2])) ** 2
               for k in kept):
            continue
        kept.append(h)
    return [(cx, cy, r) for cx, cy, r, sc in kept[:6]]


def feet_of(head):
    cx, cy, r = head
    return cx, cy + 7.07 * r          # feet = head centre + 7.35s (s = r/1.04)


def feet_actual(head, ink):
    """Lowest ink row of the figure's leg component near the centreline -
    far more reliable than scaling the head radius (face features, wobble
    and component bleed skew the radius). Falls back to the geometric
    estimate when the leg component cannot be found."""
    cx, cy, r = head
    Hh, Ww = ink.shape
    fy0 = int(cy + 5.0 * r)
    if fy0 >= Hh - 4:
        return feet_of(head)[1]
    # erode hairlines (shadow outlines, wobble fragments) so the lowest ink
    # of the component is the thick foot itself, not a decorative stroke
    solid = cv2.erode(ink.astype(np.uint8), np.ones((5, 5), np.uint8)) > 0
    # nearest ink pixel to the knee point (always on the figure's legs)
    win = solid[max(0, fy0 - 25):min(Hh, fy0 + 25),
                max(0, int(cx) - 25):min(Ww, int(cx) + 25)]
    if not win.any():
        return feet_of(head)[1]
    wys, wxs = np.where(win)
    d2 = (wys - 25) ** 2 + (wxs - 25) ** 2
    k = int(np.argmin(d2))
    seed = (max(0, fy0 - 25) + wys[k], max(0, int(cx) - 25) + wxs[k])
    n, lab = cv2.connectedComponents(solid.astype(np.uint8), 8)
    seed_label = int(lab[seed])
    if seed_label == 0:
        return feet_of(head)[1]
    comp = (lab == seed_label)
    x0, x1 = max(0, int(cx - 1.1 * r)), min(Ww, int(cx + 1.1 * r))
    cols = comp[:, x0:x1]
    rows = np.where(cols.any(axis=1))[0]
    if len(rows) == 0:
        return feet_of(head)[1]
    return float(rows.max()) + 2


# ---------------------------------------------------------------- detectors
def check_arms(sid, img, gray, dark, bright, ink, heads):
    """Flag a figure when arm strokes descend from the MIDDLE of the
    torso-top band (arms anchored at the neck instead of the shoulders)."""
    for (cx, cy, r) in heads:
        Hh, Ww = gray.shape
        hk = max(21, int(1.6 * r)) | 1
        horiz = cv2.morphologyEx(ink.astype(np.uint8), cv2.MORPH_OPEN,
                                 np.ones((1, hk), np.uint8))
        n, lab, stats, cent = cv2.connectedComponentsWithStats(horiz, 8)
        band = None
        best = None
        for i in range(1, n):
            bx, by, bw, bh, ba = stats[i]
            if bw < 1.5 * r or bh > 0.35 * r:
                continue
            bcx = bx + bw / 2.0
            if abs(bcx - cx) > 0.55 * r:
                continue
            if not (cy + 1.00 * r <= by <= cy + 2.10 * r):
                continue
            score = abs(by - (cy + 1.29 * r))       # expected band position
            if best is None or score < best[0]:
                best = (score, (bx, by, bw, bh))
        if best is None:
            continue
        bx, by, bw, bh = best[1]
        bx1, by1 = bx + bw, by + bh
        # middle third of the band, also clipped to the figure centreline
        mx0 = int(max(bx + bw / 6.0, cx - 0.35 * r))
        mx1 = int(min(bx + 5 * bw / 6.0, cx + 0.35 * r))
        if mx1 - mx0 < 12:
            continue
        # ink descending from the band's middle (V of arms below); start
        # clear of the band's own wobble-thickened lower rows
        y0 = min(Hh - 1, by1 + 3 + int(0.12 * r))
        y1 = min(Hh, by1 + 3 + int(0.37 * r))
        frac_below = float(ink[y0:y1, mx0:mx1].mean()) if y1 > y0 else 0.0
        # ink rising into the head gap (face-in-hands / phone-to-ear): the
        # strip is the actual air gap between the ring's wobble reach and
        # the band; healthy figures keep it empty
        frac_above = 0.0
        ring_bottom = cy + 1.17 * r          # head ring outer edge (est.)
        gap = by - ring_bottom
        if gap >= 10:
            ya = int(ring_bottom) + 4
            yb = int(by - 3)
            if yb - ya >= 3:
                frac_above = float(ink[ya:yb, mx0:mx1].mean())
        if frac_below >= 0.18 or frac_above >= 0.12:
            ev = save_evidence(f"{sid}_arms_from_neck", img,
                               (cx - 2.8 * r, cy - 0.3 * r, cx + 2.8 * r, cy + 5.2 * r),
                               mark=((mx0 + mx1) / 2, (by1 + y0) / 2))
            flag(sid, "arms_from_neck", "CRITICAL",
                 f"arm strokes descend from the middle of the torso-top band "
                 f"(below {frac_below * 100:.0f}%, above {frac_above * 100:.0f}%) "
                 f"- arms anchored at the neck instead of the shoulders",
                 bbox=[cx - 2.8 * r, cy, cx + 2.8 * r, cy + 5.2 * r],
                 evidence=ev)


def check_stamp(sid, img, gray, dark):
    """Red stamp/ellipse ring whose interior carries no mark."""
    rgb = img
    R = rgb[:, :, 0].astype(np.int16); G = rgb[:, :, 1].astype(np.int16)
    B = rgb[:, :, 2].astype(np.int16)
    red = ((R > 110) & (R - G > 45) & (R - B > 55)).astype(np.uint8)
    red = cv2.morphologyEx(red, cv2.MORPH_CLOSE, np.ones((5, 5), np.uint8))
    n, lab, stats, cent = cv2.connectedComponentsWithStats(red, 8)
    Hh, Ww = red.shape
    for i in range(1, n):
        x, y, w, h, area = stats[i]
        if area < 3500 or w < 90 or h < 60:
            continue
        comp = (lab == i).astype(np.uint8)
        # fill holes properly: background components not touching the border
        inv = (comp == 0).astype(np.uint8)
        nn, ll, sst, sce = cv2.connectedComponentsWithStats(inv, 4)
        interior = np.zeros_like(comp)
        for j in range(1, nn):
            jx, jy, jw, jh, ja = sst[j]
            touches = jx == 0 or jy == 0 or jx + jw >= Ww or jy + jh >= Hh
            if not touches and ja >= 2500:
                interior |= (ll == j).astype(np.uint8)
        ringd = cv2.dilate(comp, np.ones((13, 13), np.uint8))
        interior &= 1 - ringd
        # other red comps that are themselves thin rings are part of the
        # stamp border, not content; compact red marks ARE content
        for j in range(1, n):
            if j == i:
                continue
            jx, jy, jw, jh, ja = stats[j]
            if jw >= 200 and ja / max(1e-6, jw * jh) < 0.25:
                interior &= 1 - cv2.dilate((lab == j).astype(np.uint8),
                                           np.ones((9, 9), np.uint8))
        if interior.sum() < 2500:
            continue
        iy0, ix0 = np.where(interior > 0)
        ix, iy = ix0.min(), iy0.min()
        iw, ih = ix0.max() - ix0.min() + 1, iy0.max() - iy0.min() + 1
        asp = iw / max(1e-6, ih)
        fillr = interior.sum() / max(1e-6, float(iw * ih))
        if not (0.30 <= asp <= 3.2 and fillr >= 0.55):
            continue
        # content = interior pixels deviating from the interior's own
        # median colour (measured on the interior mask, not the bbox)
        reg = rgb[iy:iy + ih, ix:ix + iw].astype(np.int16)[interior[iy:iy + ih, ix:ix + iw] > 0]
        mreg = np.median(reg, axis=0)
        dev = (np.abs(reg - mreg).max(axis=1) > 28).mean()
        if dev < 0.02:
            ev = save_evidence(f"{sid}_stamp_empty", img,
                               (x - 40, y - 40, x + w + 40, y + h + 40))
            flag(sid, "stamp_empty", "CRITICAL",
                 f"red stamp {w}x{h}px has an empty interior "
                 f"({dev * 100:.1f}% content pixels)",
                 bbox=[x, y, x + w, y + h], evidence=ev)


def check_room(sid, img, gray, head, fy=None):
    """Wall vs floor separation around a grounded figure. Wall is sampled in
    the upper side corners, floor below the figure's feet near the frame
    edges (avoids props in the middle of the composition)."""
    cx, cy, r = head
    if fy is None:
        fx, fy = feet_of(head)
    Hh, Ww = gray.shape
    if fy > Hh - 12 or (fy - cy) < 0.16 * Hh:
        return                        # feet out of frame or close-up
    lx0, lx1 = int(0.02 * Ww), int(0.10 * Ww)
    rx0, rx1 = int(0.90 * Ww), int(0.98 * Ww)
    wallband = np.concatenate([
        gray[int(0.10 * Hh):int(0.30 * Hh), lx0:lx1].ravel(),
        gray[int(0.10 * Hh):int(0.30 * Hh), rx0:rx1].ravel()])
    fy0 = min(Hh - 1, int(fy + 0.30 * r))
    fy1 = min(Hh, int(fy + 1.40 * r))
    floorband = np.concatenate([
        gray[fy0:fy1, lx0:lx1].ravel(), gray[fy0:fy1, rx0:rx1].ravel()])
    if wallband.size < 300 or floorband.size < 300:
        return
    wall, floor = float(np.median(wallband)), float(np.median(floorband))
    sep = abs(wall - floor)
    # a drawn floor boundary = a line spanning most of the width somewhere
    # between the figure's chest and below its feet; reference rows sit
    # +-7..13 away so the line's own thickness and slope cannot smear them
    has_line = False
    xa, xb = int(0.05 * Ww), int(0.95 * Ww)
    for yy in range(max(14, int(cy + 1.5 * r)), min(Hh - 14, int(fy + 1.4 * r)), 2):
        row = gray[yy, xa:xb].astype(np.int16)
        ref = (np.median(gray[yy - 13:yy - 7, xa:xb], axis=0).astype(np.int16)
               + np.median(gray[yy + 7:yy + 13, xa:xb], axis=0).astype(np.int16)) / 2
        if (np.abs(row - ref) > 13).mean() > 0.35:
            has_line = True
            break
    if sep < 8 and not has_line:
        ev = save_evidence(f"{sid}_flat_room", img,
                           (0, int(cy - 5.0 * r), Ww, min(Hh, int(fy + 1.6 * r))))
        flag(sid, "flat_room", "MAJOR",
             f"no wall/floor separation (wall d={sep:.1f} from floor, no "
             f"drawn boundary line) - room reads as one flat colour",
             bbox=[0, int(cy - 5 * r), Ww, int(fy + 1.6 * r)], evidence=ev)


def check_shadow(sid, img, gray, head, fy=None):
    """Contact shadow under the feet of a grounded figure. A shadow shows as
    a patch of lobe pixels clearly darker than their own row's median across
    the figure's width - immune to vignette gradients and nearby props."""
    cx, cy, r = head
    if fy is None:
        fx, fy = feet_of(head)
    Hh, Ww = gray.shape
    if fy + 0.9 * r > Hh:
        return
    y0, y1 = int(fy - 0.10 * r), int(fy + 0.55 * r)
    l0, l1 = int(cx - 1.5 * r), int(cx - 0.7 * r)
    r0, r1 = int(cx + 0.7 * r), int(cx + 1.5 * r)
    s0, s1 = int(cx - 2.8 * r), int(cx - 1.8 * r)
    s2, s3 = int(cx + 1.8 * r), int(cx + 2.8 * r)
    if y1 - y0 < 6 or (l1 - l0) + (r1 - r0) < 60:
        return
    if s1 - s0 < 40 or s3 - s2 < 40 or s0 < 0 or s3 >= Ww:
        return
    dark_frac = []
    for yy in range(y0, y1):
        # per-row ground reference from the side rings (just outside the
        # shadow's reach, same vignette level) - a wide shadow cannot
        # pollute its own reference
        rowmed = float(np.median(np.concatenate([
            gray[yy, s0:s1], gray[yy, s2:s3]])))
        lobes = np.concatenate([gray[yy, l0:l1], gray[yy, r0:r1]]).astype(np.int16)
        dark_frac.append(float((lobes < rowmed - 4).mean()))
    # the shadow may cover only part of the band vertically - judge by the
    # best 8-row window, not the whole-band average
    w = min(8, len(dark_frac))
    frac = max(float(np.mean(dark_frac[i:i + w]))
               for i in range(len(dark_frac) - w + 1)) if dark_frac else 0.0
    if frac < 0.30:
        ev = save_evidence(f"{sid}_ground_shadow", img,
                           (cx - 3.4 * r, fy - 1.2 * r, cx + 3.4 * r, fy + 1.2 * r))
        flag(sid, "ground_shadow", "WARN",
             f"no contact shadow under feet (only {frac * 100:.0f}% of the "
             f"ground beside the feet is darker than the row) - figure floats",
             bbox=[cx - 3.4 * r, fy - 1.2 * r, cx + 3.4 * r, fy + 1.2 * r],
             evidence=ev)


def check_props(sid, img, gray, dark, heads):
    """Info-level: near-identical prop shapes stacked on the same spot."""
    dd = dark.astype(np.uint8)
    dd = cv2.morphologyEx(dd, cv2.MORPH_OPEN, np.ones((3, 3), np.uint8))
    n, lab, stats, cent = cv2.connectedComponentsWithStats(dd, 8)
    boxes = []
    for i in range(1, n):
        x, y, w, h, area = stats[i]
        if 3000 <= area <= 90000 and w < 0.8 * gray.shape[1]:
            boxes.append((x, y, w, h, area))

    def iou(a, b):
        ax0, ay0, aw, ah, _ = a; bx0, by0, bw, bh, _ = b
        ix = max(0, min(ax0 + aw, bx0 + bw) - max(ax0, bx0))
        iy = max(0, min(ay0 + ah, by0 + bh) - max(ay0, by0))
        inter = ix * iy
        return inter / max(1e-6, aw * ah + bw * bh - inter)

    warned = set()
    for i in range(len(boxes)):
        for j in range(i + 1, len(boxes)):
            a, b = boxes[i], boxes[j]
            if not (0.85 <= a[4] / max(1e-6, b[4]) <= 1.18):
                continue
            v = iou(a, b)
            if v < 0.55:
                continue
            key = (min(i, j), max(i, j))
            if key in warned:
                continue
            warned.add(key)
            ev = save_evidence(f"{sid}_props_dup", img,
                               (min(a[0], b[0]) - 30, min(a[1], b[1]) - 30,
                                max(a[0] + a[2], b[0] + b[2]) + 30,
                                max(a[1] + a[3], b[1] + b[3]) + 30))
            flag(sid, "props_dup", "INFO",
                 f"two near-identical shapes overlap (IoU {v:.2f}) - "
                 f"check for duplicated prop",
                 bbox=[a[0], a[1], a[0] + a[2], a[1] + a[3]], evidence=ev)


# ---------------------------------------------------------------- stills pass
KNOWN = {  # user-confirmed buggy stills, used only for the self-check summary
    "arms": ["s04", "s05", "s10", "s14", "s15", "s16", "s19", "s22"],
    "stamp": ["s11"],
    "room": ["s06", "s07"],
}


def run_stills():
    files = sorted(f for f in os.listdir(STILLS) if re.fullmatch(r"s\d+\.png", f))
    for f in files:
        sid = f[:-4]
        img, gray = load_still(sid)
        dark, bright, ink = local_masks(gray)
        heads = find_heads(gray, dark, bright)
        for (cx, cy, r) in heads:
            fy = feet_actual((cx, cy, r), ink)
            check_room(sid, img, gray, (cx, cy, r), fy)
            check_shadow(sid, img, gray, (cx, cy, r), fy)
        check_arms(sid, img, gray, dark, bright, ink, heads)
        check_stamp(sid, img, gray, dark)
        check_props(sid, img, gray, dark, heads)
        print(f"  {sid}: {len(heads)} figure(s), "
              f"{sum(1 for fl in FLAGS if fl['scene'] == sid)} flag(s)", flush=True)


# ---------------------------------------------------------------- video pass
def ts_to_s(ts):
    h, m, rest = ts.split(":")
    return int(h) * 3600 + int(m) * 60 + float(rest)


def parse_ass(path):
    caps = []
    if not os.path.exists(path):
        return caps
    for line in open(path, encoding="utf-8"):
        if line.startswith("Dialogue:"):
            parts = line.split(",")
            try:
                caps.append((ts_to_s(parts[1].strip()), ts_to_s(parts[2].strip())))
            except (IndexError, ValueError):
                pass
    return caps


def white_frac(frame_gray, y0f, y1f):
    h = frame_gray.shape[0]
    band = frame_gray[int(y0f * h):int(y1f * h), :]
    return float((band > 215).mean())


def _frac_t(target, size, z):
    """Pan fraction centring `target` at zoom z (same math as render3)."""
    if z <= 1.0001:
        return 0.5
    f = (target / size - 1.0 / (2.0 * z)) / (1.0 - 1.0 / z)
    return max(0.0, min(1.0, f))


def caption_presence(frame_bgr):
    """B2 ivory-label captions: a compact block of PAPER-coloured pixels in
    the lower safe band with dark ink inside it.  Colour-matched to the
    label token (243,238,226) so bright artwork cannot masquerade as a
    label.  Returns (label_frac, text_frac)."""
    a = frame_bgr.astype(np.float32)
    dist = np.sqrt(((a - np.array([226, 238, 243], np.float32)) ** 2).sum(axis=2))
    h = a.shape[0]
    band = dist[int(0.72 * h):int(0.88 * h), :]
    is_lab = band < 30
    rows = np.where(is_lab.mean(axis=1) > 0.15)[0]
    if len(rows) < 30:
        return float(is_lab.mean()), 0.0
    lab = band[rows[0]:rows[-1] + 1, :]
    gray = cv2.cvtColor(frame_bgr, cv2.COLOR_BGR2GRAY)[int(0.72 * h):int(0.88 * h), :]
    ink = float((gray[rows[0]:rows[-1] + 1, :] < 110).mean())
    return float(is_lab.mean()), ink


def beat_model():
    """Render contract: the dynamic 62-beat plan from factory/plan (globals
    CUTS/CARDS/DUR, built by run.py before the check)."""
    import plan
    beats = [dict(id=i + 1, t0=c[0], t1=c[1], still=c[2], cut=c,
                  dip_in=bool(c[8].get("dip")))
             for i, c in enumerate(plan.CUTS)]
    cards = [dict(main=m, sub=s, t0=c0, t1=c1) for (m, s, c0, c1) in plan.CARDS]
    beat_model.cuts = plan
    return beats, cards, plan.DUR


def check_video(path):
    import time
    scenes, cards, dur = beat_model()
    dips = []
    for sc in scenes:
        if sc.get("dip_in"):
            # clip frame-count rounding can put the dip 1 frame early
            dips.append((sc["t0"] - 0.12, sc["t0"] + 0.24))
    dips.append((dur - 0.9, dur + 1))
    caps = parse_ass(os.path.join(BUILD, "film.ass"))

    cap = cv2.VideoCapture(path)
    if not cap.isOpened():
        flag("video", "video_open", "CRITICAL", f"cannot open {path}")
        return
    n_frames = int(cap.get(cv2.CAP_PROP_FRAME_COUNT))
    fps_v = cap.get(cv2.CAP_PROP_FPS)
    w_v = cap.get(cv2.CAP_PROP_FRAME_WIDTH)
    h_v = cap.get(cv2.CAP_PROP_FRAME_HEIGHT)
    print(f"  video: {n_frames} frames @ {fps_v:.2f}fps {w_v:.0f}x{h_v:.0f}")
    if abs(fps_v - FPS) > 0.5:
        flag("video", "video_meta", "MAJOR", f"fps {fps_v:.2f} != configured {FPS}")
    if abs(w_v - W_OUT) > 2 or abs(h_v - H_OUT) > 2:
        flag("video", "video_meta", "MAJOR", f"resolution {w_v:.0f}x{h_v:.0f} != {W_OUT}x{H_OUT}")

    prev = None
    means = np.zeros(max(n_frames, 1), np.float32)
    stds = np.zeros(max(n_frames, 1), np.float32)
    diffs = np.zeros(max(n_frames, 1), np.float32)
    i = 0
    t0 = time.time()
    while True:
        ok, fr = cap.read()
        if not ok:
            break
        g = cv2.cvtColor(cv2.resize(fr, (270, 480)), cv2.COLOR_BGR2GRAY)
        means[i] = g.mean(); stds[i] = g.std()
        if prev is not None:
            diffs[i] = np.abs(g.astype(np.int16) - prev.astype(np.int16)).mean()
        prev = g
        i += 1
    cap.release()
    n = i
    print(f"  scanned {n} frames in {time.time() - t0:.1f}s")

    def in_dip(t):
        return any(a <= t <= b for a, b in dips)

    def near_cut(t, win=0.30):
        return any(abs(t - sc["t0"]) <= win or abs(t - sc["t1"]) <= win for sc in scenes)

    # black / dead frames
    for i in range(n):
        t = i / FPS
        if stds[i] < 3.0 and means[i] < 22 and not in_dip(t):
            flag("video", "black_flash", "CRITICAL",
                 f"near-black frame (mean {means[i]:.0f}) outside dip windows",
                 t=t)
    # compress consecutive black flags to ranges later
    # dead frames: long runs of ~zero change mid-scene
    run = 0
    thr_dead = 0.06
    for i in range(1, n + 1):
        if i < n and diffs[i] < thr_dead and not near_cut(i / FPS, 0.5):
            run += 1
        else:
            if run >= int(0.5 * FPS):
                flag("video", "dead_frame", "MAJOR",
                     f"{run / FPS:.2f}s of frozen frames (no Ken Burns motion)",
                     t=(i - run) / FPS)
            run = 0
    # motion glitches: spikes far from cuts
    base = np.percentile(diffs[diffs > 0.01], 99) if (diffs > 0.01).any() else 10
    thr_glitch = max(14.0, base * 1.6)
    for i in range(1, n):
        t = i / FPS
        if diffs[i] > thr_glitch and not near_cut(t) and not in_dip(t):
            flag("video", "motion_glitch", "MAJOR",
                 f"frame jump (diff {diffs[i]:.1f} > {thr_glitch:.1f}) mid-scene",
                 t=t)
    # expected cuts present? (every beat boundary is a cut in the re-cut)
    for sc in scenes:
        t = sc["t0"]
        i0 = max(1, int((t - 0.3) * FPS)); i1 = min(n - 1, int((t + 0.3) * FPS))
        seg = diffs[i0:i1]
        if sc["t0"] > 0.5 and (len(seg) == 0 or seg.max() < 6.0):
            flag("video", "missing_cut", "MAJOR",
                 f"no visible cut at beat {sc['id']} start (t={t:.2f})")
    # captions visible?
    for (a, b) in caps:
        if b - a < 0.5:
            flag("video", "caption_short", "WARN",
                 "caption %.2f-%.2fs lasts only %dms - unreadable"
                 % (a, b, (b - a) * 1000))
        mid = (a + b) / 2
        idx = int(mid * FPS)
        if idx >= n:
            continue
        # re-read that frame at full res for the caption band
        cap = cv2.VideoCapture(path)
        cap.set(cv2.CAP_PROP_POS_FRAMES, idx)
        ok, fr = cap.read()
        cap.release()
        if not ok:
            continue
        g = cv2.cvtColor(fr, cv2.COLOR_BGR2GRAY)
        lab, txt = caption_presence(fr)
        if lab < 0.02 or txt < 0.004:
            flag("video", "caption_missing", "MAJOR",
                 f"caption window {a:.2f}-{b:.2f}s shows no ivory label with "
                 f"text (label {lab:.4f}, ink {txt:.4f})", t=mid)
        elif txt < 0.012:
            flag("video", "caption_faint", "WARN",
                 f"caption {a:.2f}-{b:.2f}s barely visible (ink frac "
                 f"{txt:.4f}) - check size/contrast/duration", t=mid)
    # title cards visible + collision (cards are global in the re-cut)
    for card in cards:
        mid = (card["t0"] + card["t1"]) / 2
        idx = int(mid * FPS)
        cap = cv2.VideoCapture(path)
        cap.set(cv2.CAP_PROP_POS_FRAMES, idx)
        ok, fr = cap.read()
        cap.release()
        if not ok:
            continue
        g = cv2.cvtColor(fr, cv2.COLOR_BGR2GRAY)
        wf = white_frac(g, 0.10, 0.30)
        if wf < 0.006:
            flag("video", "card_missing", "MAJOR",
                 f"card '{card['main']}' window shows no card text", t=mid)
            continue
        # collision: strong edges under the text band
        band = g[int(0.10 * H_OUT):int(0.30 * H_OUT), :]
        sob = cv2.magnitude(cv2.Sobel(band, cv2.CV_32F, 1, 0),
                            cv2.Sobel(band, cv2.CV_32F, 0, 1))
        edges = (sob > 90).astype(np.uint8)
        txt = (band > 215).astype(np.uint8)
        txt = cv2.dilate(txt, np.ones((25, 25), np.uint8))
        under = (edges & txt).sum() / max(1, txt.sum())
        if under > 0.22:
            flag("video", "card_collision", "WARN",
                 f"card '{card['main']}' overlaps busy art "
                 f"({under * 100:.0f}% of text zone on edges)", t=mid)
        cap.release()
    # art vs still consistency: each beat frame must match the expected
    # anchor-aimed crop window of its still (sampled 15% into the beat)
    cm = getattr(beat_model, "cuts", None)
    for sc in scenes:
        if "still" not in sc or cm is None:
            continue
        (_, _, sid, move, z0, z1, a0, a1, _fl) = sc["cut"]
        e = 0.15
        sm = 3 * e * e - 2 * e * e * e          # same easing as render3
        z = z0 + (z1 - z0) * sm
        p0, p1 = cm.target(sc["id"] - 1, 0), cm.target(sc["id"] - 1, 1)
        fx0 = _frac_t(p0[0], cm.W, z0); fx1 = _frac_t(p1[0], cm.W, z1)
        fy0 = _frac_t(p0[1], cm.H, z0); fy1 = _frac_t(p1[1], cm.H, z1)
        fxv = fx0 + (fx1 - fx0) * sm
        fyv = fy0 + (fy1 - fy0) * sm
        t = sc["t0"] + e * (sc["t1"] - sc["t0"])
        idx = int(t * FPS)
        if idx >= n:
            continue
        cap = cv2.VideoCapture(path)
        cap.set(cv2.CAP_PROP_POS_FRAMES, idx)
        ok, fr = cap.read()
        cap.release()
        if not ok:
            continue
        still = cv2.imread(os.path.join(STILLS, sid + ".png"), 0)
        if still is None:
            continue
        Ws, Hs = still.shape[1], still.shape[0]
        # expected source window (8% margin absorbs timing/rounding)
        w, h = Ws / z * 1.08, Hs / z * 1.08
        cx = fxv * (Ws - Ws / z) + Ws / (2 * z)
        cy = fyv * (Hs - Hs / z) + Hs / (2 * z)
        x0 = int(max(0, cx - w / 2)); y0 = int(max(0, cy - h / 2))
        x1 = int(min(Ws, cx + w / 2)); y1 = int(min(Hs, cy + h / 2))
        crop = still[y0:y1, x0:x1]
        g = cv2.cvtColor(fr, cv2.COLOR_BGR2GRAY)
        hg = cv2.calcHist([g], [0], None, [32], [0, 256])
        hs = cv2.calcHist([crop], [0], None, [32], [0, 256])
        c = cv2.compareHist(hg, hs, cv2.HISTCMP_CORREL)
        if c < 0.70:
            flag("video", "art_mismatch", "WARN",
                 f"beat {sc['id']} frame histogram correlates {c:.2f} with "
                 f"expected crop of {sid} — check zoompan/crop", t=t)


# ---------------------------------------------------------------- report
def write_report(video_done):
    by_scene = {}
    for fl in FLAGS:
        by_scene.setdefault(fl["scene"], []).append(fl)
    found = sorted(f[:-4] for f in os.listdir(STILLS) if re.fullmatch(r"s\d+\.png", f))
    scenes = found + (["video"] if video_done else [])
    lines = ["# Quality check report", "",
             f"Stills: `{STILLS}`  |  Video: `{os.path.join(OUTDIR, 'film.mp4')}`", ""]
    sev_rank = {"CRITICAL": 0, "MAJOR": 1, "WARN": 2, "INFO": 3}
    total = {}
    for sc in scenes:
        fls = sorted(by_scene.get(sc, []), key=lambda f: sev_rank[f["severity"]])
        if not fls:
            lines += [f"## {sc}", "- OK — no flags", ""]
            continue
        lines.append(f"## {sc}")
        for fl in fls:
            total[fl["severity"]] = total.get(fl["severity"], 0) + 1
            t = f" @ t={fl['t']:.2f}s" if fl.get("t") is not None else ""
            ev = f"  [evidence]({os.path.relpath(fl['evidence'], QCDIR).replace(os.sep, '/')})" if fl.get("evidence") else ""
            lines.append(f"- **{fl['severity']}** `{fl['detector']}`{t} — {fl['detail']}{ev}")
        lines.append("")
    # ground-truth self check
    lines += ["## Known-bug coverage (user-confirmed list)", ""]
    for det, sids in (("arms_from_neck", KNOWN["arms"]), ("stamp_empty", KNOWN["stamp"]),
                      ("flat_room", KNOWN["room"])):
        got = {fl["scene"] for fl in FLAGS if fl["detector"] == det}
        miss = [s for s in sids if s not in got]
        lines.append(f"- {det}: caught {len([s for s in sids if s in got])}/{len(sids)}"
                     + (f", MISSED: {', '.join(miss)}" if miss else " (all)"))
    extra = sorted({fl["scene"] for fl in FLAGS
                    if fl["detector"] == "arms_from_neck" and fl["scene"] not in KNOWN["arms"]})
    if extra:
        lines.append(f"- arms_from_neck additional findings: {', '.join(extra)}")
    lines.append("")
    open(os.path.join(QCDIR, "report.md"), "w", encoding="utf-8").write("\n".join(lines))
    json.dump(dict(flags=FLAGS, totals=total),
              open(os.path.join(QCDIR, "report.json"), "w"), indent=1)
    return total


def main():
    try:
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    except Exception:
        pass
    mode = sys.argv[1] if len(sys.argv) > 1 else "all"
    os.makedirs(EVIDIR, exist_ok=True)
    for old in os.listdir(EVIDIR):
        os.remove(os.path.join(EVIDIR, old))
    video_done = False
    if mode in ("stills", "all"):
        print("scanning stills...")
        run_stills()
    if mode in ("video", "all"):
        print("scanning video...")
        check_video(os.path.join(OUTDIR, "film.mp4"))
        video_done = True
    total = write_report(video_done)
    print("\n=== SUMMARY ===")
    for sev in ("CRITICAL", "MAJOR", "WARN", "INFO"):
        if total.get(sev):
            print(f"  {sev}: {total[sev]}")
    print(f"  report: {os.path.join(QCDIR, 'report.md')}")
    # console list
    for fl in FLAGS:
        t = f" t={fl['t']:.2f}s" if fl.get("t") is not None else ""
        print(f"  [{fl['severity']}] {fl['scene']} {fl['detector']}{t}: {fl['detail']}")


if __name__ == "__main__":
    main()
