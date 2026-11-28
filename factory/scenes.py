#!/usr/bin/env python3
"""Factory stills — the approved 28-scene skeleton, drawn per story spec.

Same story, same B2 language; every colour/zone from design tokens, every
figure from the kit (shoulder arms, continuous ink, contact shadows), every
interior with a real wall/floor split, and every story element registered
as a named anchor that cuts.py can aim a framing at.

Run:  python stills_v2.py          (writes stills/sXX.png + anchors.json)
"""
import random
from PIL import Image, ImageDraw, ImageFilter

import design as D
from art_kit import (W, H, paper, finish, save, mood_pool, room, contact_shadow,
                     ink_line, ink_path, blob, ink_ellipse, stickman, book_row,
                     bookshelf, squiggles, hand_word, hand_word2, text_width,
                     steaming, dust_motes, lamp_hanging, lamp_desk)

# ------------------------------------------------------------ story spec
# The stills draw the story, not a hard-coded film: cover colour + hand
# lettered title + branded venue signs all come from the spec (set once by
# run.py before drawing).
SPEC = {}
_COVER = D.COVER_COLORS["rust"]


def set_spec(spec):
    global SPEC, _COVER
    SPEC = spec
    _COVER = D.COVER_COLORS[spec.get("cover", "rust")]
    D.BRAND["shop_sign"] = spec.get("shop_sign", "PAXIUL BOOKS")
    D.BRAND["cafe_sign"] = spec.get("cafe_sign", "PAXIUL CAFE")


def cover_title_size(n):
    """Cover lettering size: fits 4-char titles at the approved 130px."""
    return int(min(130, 843 / (max(3, n) * 1.35)))


def title_box():
    """Source-px box of the cover lettering — the plan's spoiler gate."""
    t = SPEC.get("cover_title", "DUNE")
    s = cover_title_size(len(t))
    return (752, 830, int(text_width(t, s)), int(1.4 * s) + 16)


def s01():  # rainy Seattle street, bookstore exterior
    rng = random.Random(201)
    A = {}
    img = paper()
    d = ImageDraw.Draw(img, "RGBA")
    m = D.MOODS["rain"]
    d.rectangle([0, 0, W, 2500], fill=m["bg"])
    for (bx, bw, bh, col) in [(0, 480, 1500, (66, 80, 94)), (400, 380, 1150, (74, 90, 104)),
                              (W - 430, 430, 1600, (60, 74, 88)), (W - 880, 420, 1100, (72, 88, 102))]:
        d.rectangle([bx, 2500 - bh, bx + bw, 2500], fill=col + (255,))
        for wx in range(int(bx) + 60, int(bx + bw) - 60, 150):
            for wy in range(int(2500 - bh) + 90, 2350, 210):
                if rng.random() < 0.5:
                    d.rectangle([wx, wy, wx + 54, wy + 80], fill=(240, 214, 150, 200))
    fx, fw = 520, 1120
    d.rectangle([fx, 980, fx + fw, 2500], fill=(138, 107, 79))
    ink_path(d, [(fx, 2500), (fx, 980), (fx + fw, 980), (fx + fw, 2500)], w=14, rng=rng, closed=True)
    ink_line(d, [(fx - 60, 1010), (fx + fw + 60, 1010)], w=14, rng=rng)
    # shop sign board on the fascia — Paxiul-branded when the story leaves the
    # venue unnamed (design.BRAND), the story's own name otherwise
    sb = [fx + 45, 1005, fx + fw - 45, 1165]
    d.rectangle(sb, fill=(240, 231, 208))
    ink_path(d, [(sb[0], sb[1]), (sb[2], sb[1]), (sb[2], sb[3]), (sb[0], sb[3])],
             w=10, rng=rng, closed=True)
    sign = D.BRAND["shop_sign"]
    tw = text_width(sign, 56)
    hand_word2(d, fx + fw / 2 - tw / 2, 1063, sign, 56, rng, fill=D.INK)
    for wx in (fx + 60, fx + 620):
        blob(d, [(wx, 1180), (wx + 440, 1180), (wx + 440, 1900), (wx, 1900)],
             (250, 216, 150), rng, w=12)
        ink_line(d, [(wx, 1540), (wx + 440, 1540)], w=10, rng=rng)
        ink_line(d, [(wx + 220, 1180), (wx + 220, 1900)], w=10, rng=rng)
    blob(d, [(fx + 500, 1830), (fx + 700, 1830), (fx + 700, 2500), (fx + 500, 2500)],
         (120, 88, 60), rng, w=10)
    d.ellipse([fx + 664, 2160, fx + 686, 2182], fill=D.MUSTARD)
    d.rectangle([0, 2500, W, H], fill=m["floor"])
    for i in range(14):
        xx = rng.uniform(0, W); yy = rng.uniform(2560, H - 200)
        d.line([xx, yy, xx, yy + rng.uniform(160, 420)], fill=(240, 214, 150, 60),
               width=rng.randint(10, 26))
    hx, hy, hs = fx + 420, 2950, 95
    contact_shadow(d, hx, hy + 34, 135, 30, rng)
    headc = stickman(d, hx, hy, hs, "walk", face=1, rng=rng)
    refl = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    dr = ImageDraw.Draw(refl)
    for dx in (-0.5 * hs, 0.5 * hs):
        dr.line([hx + dx, hy + 30, hx + dx * 0.6, hy + 300], fill=(20, 24, 30, 140), width=16)
    dr.ellipse([hx - hs, hy + 260, hx + hs, hy + 380], fill=(252, 224, 150, 40))
    img.paste(refl, (0, 0), refl)
    for _ in range(240):
        xx = rng.uniform(0, W); yy = rng.uniform(0, H)
        d.line([xx, yy, xx - 16, yy + 44], fill=(210, 220, 230, 60), width=3)
    A.update(door=(fx + 600, 2165), windows=(fx + 280, 1540), hero_head=headc,
             street=(1080, 3200), facade=(fx + fw / 2, 1700))
    save(finish(img, "rain", [mood_pool("rain", fx + fw / 2, 2100, 1500, 1300)]), "s01", A)


def s02():  # bookstore interior aisle
    rng = random.Random(202)
    A = {}
    img = paper()
    d = ImageDraw.Draw(img, "RGBA")
    room(d, "bookstore", 2860, rng)
    bookshelf(d, -40, 2900, 760, 2500, rng, rows=6)
    bookshelf(d, W - 720, 2900, 760, 2500, rng, rows=6)
    for i in range(6):
        ink_line(d, [(300 + i * 60, 3000), (260 + i * 60, 3600)], w=8, rng=rng, fill=(120, 96, 70))
    shaft = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    ds = ImageDraw.Draw(shaft)
    ds.polygon([(880, 0), (1360, 0), (1700, 2900), (700, 2900)], fill=(255, 240, 200, 70))
    img.paste(shaft.filter(ImageFilter.GaussianBlur(30)), (0, 0), shaft.filter(ImageFilter.GaussianBlur(30)))
    d = ImageDraw.Draw(img, "RGBA")
    contact_shadow(d, W / 2, 3096, 150, 34, rng, strength=110)
    headc = stickman(d, W / 2, 3060, 105, "walk", face=1, rng=rng)
    dust_motes(d, (600, 600, 1700, 2600), 90, rng)
    A.update(hero_head=headc, shelf_l=(340, 1600), shelf_r=(1800, 1600),
             aisle=(1080, 2400), shaft_top=(1120, 500))
    save(finish(img, "bookstore", [mood_pool("bookstore", W / 2, 1500, 1400, 1900)]), "s02", A)


def s03():  # crowded shelf, the red book leaning out
    rng = random.Random(203)
    A = {}
    img = paper()
    d = ImageDraw.Draw(img, "RGBA")
    room(d, "bookstore", 2700, rng)
    ink_line(d, [(140, 1150), (W - 100, 1120)], w=18, rng=rng)
    ink_line(d, [(120, 640), (W - 120, 620)], w=14, rng=rng)
    book_row(d, 150, 1140, W - 300, 480, rng)
    ink_line(d, [(120, 2020), (W - 120, 2000)], w=14, rng=rng)
    book_row(d, 160, 2010, W - 340, 360, rng)
    bx, by = 1380, 2010
    blob(d, [(bx, by - 300), (bx + 190, by - 316), (bx + 205, by - 20), (bx + 12, by)],
         _COVER[0], rng, w=10)
    ink_line(d, [(bx + 26, by - 286), (bx + 186, by - 300)], w=6, rng=rng, fill=(255, 255, 255, 150))
    d.ellipse([bx + 60, by - 250, bx + 150, by - 160], fill=D.MUSTARD)
    headc = stickman(d, W - 380, 2700, 130, "reach", face=-1, rng=rng)
    contact_shadow(d, W - 380, 2735, 200, 44, rng, strength=100)
    dust_motes(d, (300, 400, 1900, 1000), 50, rng)
    A.update(dune=(bx + 100, by - 160), row_top=(1080, 900), row_low=(1080, 1830),
             hero_head=headc, hero_hand=(1553, 2036))
    save(finish(img, "bookstore", [mood_pool("bookstore", W / 2, 1400, 1500, 1100)]), "s03", A)


def s04():  # cover close-up: book, spine crack, planet, sticker, DUNE, hero below
    rng = random.Random(204)
    A = {}
    img = paper()
    d = ImageDraw.Draw(img, "RGBA")
    d.rectangle([0, 0, W, H], fill=D.MOODS["warm_close"]["bg"])
    bx, by, bw, bh = W / 2, 1500, 1150, 1500
    blob(d, [(bx - bw / 2, by - bh / 2), (bx + bw / 2 - 26, by - bh / 2 + 14),
             (bx + bw / 2, by + bh / 2 - 10), (bx - bw / 2 + 18, by + bh / 2)],
         _COVER[0], rng, w=14)
    ink_line(d, [(bx - bw / 2 + 90, by - bh / 2), (bx - bw / 2 + 90, by + bh / 2)],
             w=10, rng=rng, fill=_COVER[2])
    for i in range(4):
        xx = rng.uniform(bx - 200, bx + 300); yy = rng.uniform(by - 600, by + 600)
        ink_path(d, [(xx, yy), (xx + rng.uniform(60, 140), yy + rng.uniform(-30, 30))],
                 w=6, rng=rng, fill=_COVER[2])
    d.ellipse([bx - 140, by - 320, bx + 300, by + 120], fill=D.MUSTARD)
    ink_ellipse(d, bx + 80, by - 100, 210, 210, w=8, rng=rng, fill=None)
    blob(d, [(bx + 250, by + 430), (bx + 470, by + 420), (bx + 480, by + 580), (bx + 260, by + 592)],
         (247, 236, 170), rng, w=8)
    _t = SPEC.get("cover_title", "DUNE")
    hand_word2(d, 752, 830, _t, cover_title_size(len(_t)), rng, fill=(250, 248, 242))
    contact_shadow(d, W / 2 - 40, 3555, 220, 46, rng, strength=90)
    headc = stickman(d, W / 2 - 40, 3520, 150, "hold_book", face=1, rng=rng)
    A.update(dune_title=(900, 920), sticker=(1445, 2010), planet=(1160, 1400),
             spine=(595, 1500), cover=(1080, 1500), hero_head=headc)
    save(finish(img, "warm_close", [mood_pool("warm_close", W / 2, 1500, 1500, 1200)]), "s04", A)


def s05():  # hesitation: book halfway back to the shelf
    rng = random.Random(205)
    A = {}
    img = paper()
    d = ImageDraw.Draw(img, "RGBA")
    room(d, "bookstore", 3020, rng)
    ink_line(d, [(170, 1500), (W - 140, 1470)], w=16, rng=rng)
    book_row(d, 190, 1490, W - 360, 500, rng)
    ink_line(d, [(150, 2980), (W - 130, 2950)], w=14, rng=rng)
    book_row(d, 180, 2960, W - 320, 420, rng)
    contact_shadow(d, 1280, 3156, 220, 44, rng, strength=100)
    headc = stickman(d, 1280, 3120, 150, "hold_book", face=-1, mood="neutral", rng=rng,
                     book=(330, 460, _COVER[0]))
    _t = SPEC.get("cover_title", "DUNE")
    hand_word2(d, 1145, 2230, _t, min(52, int(330 / (len(_t) * 1.35))), rng, fill=(250, 248, 242))
    A.update(book=(1272, 2408), hero_head=headc, shelf=(540, 1230))
    save(finish(img, "bookstore", [mood_pool("bookstore", 1100, 1800, 1500, 1500)]), "s05", A)


def s06():  # the counter: register, book, coffee, bell, pendant lamp
    rng = random.Random(206)
    A = {}
    img = paper()
    d = ImageDraw.Draw(img, "RGBA")
    room(d, "bookstore", 3160, rng)
    blob(d, [(240, 2350), (W - 200, 2330), (W - 160, 3120), (280, 3140)], (138, 107, 79), rng, w=12)
    blob(d, [(430, 2050), (830, 2050), (860, 2340), (400, 2340)], D.SLATE, rng, w=10)
    blob(d, [(560, 1900), (760, 1900), (780, 2060), (540, 2060)], (94, 112, 126), rng, w=8)
    d.ellipse([610, 1950, 700, 2020], fill=(240, 230, 200))
    blob(d, [(1150, 2210), (1560, 2200), (1570, 2340), (1160, 2350)], _COVER[0], rng, w=8)
    blob(d, [(1750, 2160), (2050, 2160), (2070, 2340), (1730, 2340)], (250, 246, 236), rng, w=10)
    d.ellipse([1790, 2160, 2020, 2220], fill=(94, 72, 52))
    steaming(d, 1900, 2130, rng, s=1.1)
    ink_line(d, [(300, 620), (300, 830)], w=8, rng=rng)
    d.ellipse([240, 830, 360, 950], fill=D.MUSTARD)
    lamp_hanging(d, 1080, 560, 3160, rng, s=0.9)
    contact_shadow(d, 1450, 3596, 210, 44, rng, strength=100)
    headc = stickman(d, 1450, 3560, 155, "stand", face=1, rng=rng)
    A.update(register=(630, 2120), book=(1360, 2275), cup=(1900, 2250), bell=(300, 890),
             lamp=(1080, 990), hero_head=headc, counter=(1080, 2740))
    save(finish(img, "bookstore", [mood_pool("bookstore", 1300, 2400, 1600, 1400)]), "s06", A)


def s07():  # night desk, the sheet slipping out
    rng = random.Random(207)
    A = {}
    img = paper()
    d = ImageDraw.Draw(img, "RGBA")
    room(d, "home_night", 3360, rng)
    blob(d, [(300, 2560), (W - 280, 2540), (W - 240, 2720), (340, 2740)], (138, 107, 79), rng, w=12)
    for lx in (420, W - 460):
        d.rectangle([lx, 2720, lx + 60, 3300], fill=(94, 72, 52))
    blob(d, [(760, 2460), (1420, 2440), (1450, 2560), (790, 2580)], (250, 246, 236), rng, w=9)
    ink_line(d, [(1090, 2450), (1105, 2570)], w=7, rng=rng)
    blob(d, [(1265, 1450), (1520, 1430), (1540, 1750), (1285, 1775)], D.YELLOW_P, rng, w=9)
    squiggles(d, 1310, 1500, 180, 5, rng, gap=48)
    for dy in (-40, 30, 100):
        ink_line(d, [(1200, 1560 + dy), (1240, 1560 + dy)], w=5, rng=rng, fill=(210, 200, 170))
    lamp_desk(d, 1720, 2555, rng, s=1.0)
    headc = stickman(d, 560, 3380, 150, "sit_chair", face=1, mood="neutral", rng=rng)
    contact_shadow(d, 560, 3415, 240, 46, rng, strength=140)
    d.rectangle([280, 2860, 760, 2940], fill=(94, 72, 52))
    d.rectangle([300, 2940, 350, 3380], fill=(94, 72, 52))
    d.rectangle([690, 2940, 740, 3380], fill=(94, 72, 52))
    A.update(sheet=(1400, 1600), open_book=(1100, 2510), lamp=(1690, 2330),
             hero_head=headc, desk=(1080, 2650))
    save(finish(img, "home_night", [mood_pool("home_night", 1080, 2500, 1250, 1150)]), "s07", A)


def s08():  # top-down letter on the dark desk
    rng = random.Random(208)
    A = {}
    img = paper()
    d = ImageDraw.Draw(img, "RGBA")
    m = D.MOODS["dark_letter"]
    d.rectangle([0, 0, W, H], fill=m["bg"])
    for i in range(10):
        ink_line(d, [(0, 300 + i * 360), (W, 260 + i * 360)], w=8, rng=rng, fill=m["bound"])
    blob(d, [(330, 900), (1830, 860), (1880, 2650), (380, 2700)], D.YELLOW_P, rng, w=12)
    squiggles(d, 480, 1080, 1180, 20, rng, gap=76, dark=(70, 60, 44))
    squiggles(d, 486, 1084, 1174, 20, rng, gap=76, dark=(70, 60, 44))
    # Dad's emphasis, matching s09: red underline + rough circle on key lines
    ink_line(d, [(560, 1548), (1420, 1534)], w=10, rng=rng, fill=(178, 60, 48, 185))
    ink_ellipse(d, 1080, 1760, 560, 195, fill=None, w=9, rng=rng,
                outline=(178, 60, 48, 195))
    blob(d, [(250, 2760), (1080, 2740), (1100, 3120), (270, 3140)], (250, 246, 236), rng, w=9)
    ink_line(d, [(660, 2750), (672, 3130)], w=7, rng=rng)
    for (hx, hy, ang) in ((330, 2680, -20), (1840, 2660, 20)):
        ink_ellipse(d, hx, hy, 120, 100, fill=D.INK, w=6, rng=rng)
    A.update(letter=(1080, 1780), text=(1070, 1800), book=(660, 2940),
             hand_l=(330, 2680), hand_r=(1840, 2660))
    save(finish(img, "dark_letter", [mood_pool("dark_letter", 1080, 1750, 1500, 1400)]), "s08", A)


def s09():  # letter macro with the clipped photo
    rng = random.Random(209)
    A = {}
    img = paper()
    d = ImageDraw.Draw(img, "RGBA")
    d.rectangle([0, 0, W, H], fill=D.MOODS["letter"]["bg"])
    blob(d, [(140, 300), (W - 120, 260), (W - 60, H - 200), (200, H - 120)], D.YELLOW_P, rng, w=14)
    squiggles(d, 320, 620, W - 700, 26, rng, gap=104, dark=(70, 60, 44))
    squiggles(d, 326, 624, W - 706, 26, rng, gap=104, dark=(70, 60, 44))
    # Dad's emphasis: red underline + rough circle around the demand lines
    ink_line(d, [(400, 1690), (1500, 1672)], w=12, rng=rng, fill=(178, 60, 48, 190))
    ink_ellipse(d, 940, 1950, 640, 260, fill=None, w=10, rng=rng,
                outline=(178, 60, 48, 200))
    # the faded photograph: the father, actually visible (bust)
    blob(d, [(1380, 2620), (1900, 2600), (1920, 3120), (1400, 3140)], (222, 214, 196), rng, w=9)
    d.polygon([(1516, 3095), (1560, 2975), (1740, 2975), (1784, 3095)], fill=(148, 158, 148))
    ink_path(d, [(1516, 3095), (1560, 2975), (1740, 2975), (1784, 3095)], w=6, rng=rng,
             fill=(120, 126, 118))
    ink_ellipse(d, 1650, 2815, 95, 95, w=6, rng=rng, fill=(210, 202, 184))
    for dx in (-34, 34):
        d.ellipse([1650 + dx - 11, 2800 - 11, 1650 + dx + 11, 2800 + 11], fill=(96, 90, 78))
    ink_path(d, [(1622, 2868), (1650, 2852), (1678, 2868)], w=5, rng=rng, fill=(96, 90, 78))
    ink_line(d, [(1560, 2960), (1740, 2960)], w=6, rng=rng, fill=(140, 134, 120))
    ink_path(d, [(1450, 2570), (1520, 2500), (1530, 2620)], w=8, rng=rng)
    # Dad's signature scrawl at the foot of the letter
    ink_path(d, [(430, 3405), (560, 3355), (700, 3420), (840, 3360), (960, 3400)],
             w=9, rng=rng, fill=(80, 68, 50))
    A.update(photo=(1650, 2870), dateline=(890, 850), text=(890, 1900),
             signature=(680, 3390), letter=(1080, 1800))
    save(finish(img, "letter", [mood_pool("letter", 1000, 1700, 1700, 1600)]), "s09", A)


def s10():  # frozen with the letter
    rng = random.Random(210)
    A = {}
    img = paper()
    d = ImageDraw.Draw(img, "RGBA")
    room(d, "home_night", 3520, rng)
    lamp_hanging(d, 1080, 900, 3520, rng, s=1.1)
    headc = stickman(d, 1080, 3520, 165, "frozen", face=1, mood="shock", rng=rng,
                     letter=(380, 480))
    contact_shadow(d, 1080, 3558, 235, 48, rng, strength=150)
    A.update(hero_head=headc, letter=(1080, 2715), lamp=(1080, 1560), floor=(1080, 3650))
    save(finish(img, "home_night", [mood_pool("home_night", 1080, 2650, 1300, 1350)]), "s10", A)


def s11():  # ex-libris stamp inside the cover
    rng = random.Random(211)
    A = {}
    img = paper()
    d = ImageDraw.Draw(img, "RGBA")
    d.rectangle([0, 0, W, H], fill=D.MOODS["warm_close"]["bg"])
    blob(d, [(240, 760), (W - 220, 720), (W - 160, H - 420), (300, H - 380)], D.IVORY, rng, w=14)
    ink_line(d, [(240, 2100), (W - 200, 2060)], w=10, rng=rng, fill=(150, 140, 122))
    st = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    ds = ImageDraw.Draw(st)
    ds.ellipse([W / 2 - 480, 1450, W / 2 + 480, 1950], outline=D.RED_STAMP + (150,), width=14)
    ds.ellipse([W / 2 - 400, 1520, W / 2 + 400, 1880], outline=D.RED_STAMP + (110,), width=8)
    ink_r = D.RED_STAMP + (170,)
    bcx, bcy = W / 2, 1705
    ds.line([(bcx - 165, bcy - 38), (bcx - 8, bcy - 64), (bcx - 8, bcy + 58),
             (bcx - 165, bcy + 84), (bcx - 165, bcy - 38)], fill=ink_r, width=7, joint="curve")
    ds.line([(bcx + 165, bcy - 38), (bcx + 8, bcy - 64), (bcx + 8, bcy + 58),
             (bcx + 165, bcy + 84), (bcx + 165, bcy - 38)], fill=ink_r, width=7, joint="curve")
    ds.line([(bcx, bcy - 64), (bcx, bcy + 58)], fill=ink_r, width=7)
    for k in range(3):
        yy = bcy - 16 + k * 28
        ds.line([(bcx - 138, yy), (bcx - 34, yy - 8)], fill=ink_r, width=5)
        ds.line([(bcx + 34, yy - 8), (bcx + 138, yy)], fill=ink_r, width=5)
    ds.arc([bcx - 64, 1498, bcx + 64, 1600], 200, 340, fill=ink_r, width=6)
    ds.line([(bcx - 44, 1608), (bcx + 44, 1608)], fill=ink_r, width=6)
    img.paste(st.filter(ImageFilter.GaussianBlur(2)), (0, 0), st.filter(ImageFilter.GaussianBlur(2)))
    d = ImageDraw.Draw(img, "RGBA")
    ink_ellipse(d, W - 380, H - 700, 130, 105, fill=D.INK, w=6, rng=rng)
    A.update(stamp=(1080, 1700), mark=(1080, 1705), thumb=(1780, 3140), cover=(1080, 2000))
    save(finish(img, "warm_close", [mood_pool("warm_close", W / 2, 1800, 1600, 1500)]), "s11", A)


def s12():  # internet detective desk
    rng = random.Random(212)
    A = {}
    img = paper()
    d = ImageDraw.Draw(img, "RGBA")
    room(d, "desk_night", 3540, rng)
    blob(d, [(260, 2620), (W - 240, 2600), (W - 200, 2790), (300, 2810)], (138, 107, 79), rng, w=12)
    blob(d, [(760, 2180), (1420, 2160), (1470, 2620), (710, 2630)], (210, 224, 238), rng, w=10)
    ink_line(d, [(760, 2620), (1470, 2600)], w=10, rng=rng)
    for i in range(6):
        ink_line(d, [(830, 2300 + i * 55), (1340, 2290 + i * 55)], w=6, rng=rng, fill=(150, 168, 186))
    for (sx, sy, col) in ((240, 2380, D.MUSTARD), (1620, 2400, D.SAGE), (520, 2470, (222, 170, 160))):
        blob(d, [(sx, sy), (sx + 190, sy - 8), (sx + 200, sy + 160), (sx + 10, sy + 170)], col, rng, w=6)
    blob(d, [(1700, 2440), (1900, 2440), (1910, 2620), (1690, 2620)], (226, 220, 206), rng, w=8)
    contact_shadow(d, 1080, 3596, 230, 46, rng, strength=140)
    headc = stickman(d, 1080, 3560, 160, "sit_chair", face=1, mood="determined", rng=rng)
    d.rectangle([820, 2900, 1340, 2980], fill=(52, 60, 74))
    d.rectangle([840, 2980, 890, 3560], fill=(46, 54, 68))
    d.rectangle([1270, 2980, 1320, 3560], fill=(46, 54, 68))
    A.update(screen=(1090, 2390), hero_head=headc, mug=(1800, 2530),
             sticky_l=(335, 2460), desk=(1080, 2700))
    save(finish(img, "desk_night", [mood_pool("desk_night", 1080, 2350, 1100, 1100)]), "s12", A)


def s13():  # obituary + magnifier
    rng = random.Random(213)
    A = {}
    img = paper()
    d = ImageDraw.Draw(img, "RGBA")
    d.rectangle([0, 0, W, H], fill=D.MOODS["letter"]["bg"])
    blob(d, [(200, 700), (W - 180, 660), (W - 120, 2900), (260, 2940)], (247, 243, 232), rng, w=12)
    # obituary headline: two bold rules + a dense name band
    ink_line(d, [(340, 900), (1800, 880)], w=16, rng=rng)
    ink_line(d, [(360, 980), (1780, 962)], w=9, rng=rng, fill=(90, 84, 76))
    squiggles(d, 420, 1020, 1320, 2, rng, gap=44, dark=(72, 66, 58))
    squiggles(d, 340, 1150, W - 800, 13, rng, gap=88, dark=(80, 74, 66))
    squiggles(d, 346, 1154, W - 806, 13, rng, gap=88, dark=(80, 74, 66))
    # the photograph: the father, visible through the magnifier
    blob(d, [(1240, 1560), (1720, 1545), (1735, 1980), (1255, 1995)], (222, 214, 196), rng, w=8)
    d.polygon([(1330, 1965), (1370, 1875), (1590, 1875), (1630, 1965)], fill=(148, 158, 148))
    ink_path(d, [(1330, 1965), (1370, 1875), (1590, 1875), (1630, 1965)], w=5, rng=rng,
             fill=(120, 126, 118))
    ink_ellipse(d, 1480, 1790, 72, 72, w=5, rng=rng, fill=(210, 202, 184))
    for dx in (-26, 26):
        d.ellipse([1480 + dx - 8, 1778 - 8, 1480 + dx + 8, 1778 + 8], fill=(96, 90, 78))
    ink_line(d, [(1410, 1930), (1550, 1930)], w=5, rng=rng, fill=(140, 134, 120))
    ink_line(d, [(1900, 2380), (1660, 2050)], w=16, rng=rng)
    ink_ellipse(d, 1480, 1780, 330, 330, w=16, rng=rng)
    glass = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    dg = ImageDraw.Draw(glass)
    dg.ellipse([1480 - 310, 1780 - 310, 1480 + 310, 1780 + 310], fill=(255, 255, 240, 60))
    img.paste(glass, (0, 0), glass)
    d = ImageDraw.Draw(img, "RGBA")
    ink_ellipse(d, 700, 3150, 120, 95, fill=D.INK, w=6, rng=rng)
    A.update(photo=(1480, 1770), headline=(1070, 890), text=(800, 1500),
             glass=(1480, 1780), hand=(700, 3150))
    save(finish(img, "letter", [mood_pool("letter", 1300, 1900, 1600, 1500)]), "s13", A)


def s14():  # phone-glow shock close-up
    rng = random.Random(214)
    A = {}
    img = paper()
    d = ImageDraw.Draw(img, "RGBA")
    d.rectangle([0, 0, W, H], fill=(24, 30, 44))
    headc = stickman(d, W / 2, 4740, 300, "phone", face=1, mood="shock", rng=rng)
    A.update(face=headc, phone=(1395, 2850))
    save(finish(img, "desk_night", [mood_pool("desk_night", 1250, 2900, 950, 750)]), "s14", A)


def s15():  # the quiet call, on the floor
    rng = random.Random(215)
    A = {}
    img = paper()
    d = ImageDraw.Draw(img, "RGBA")
    room(d, "home_night", 3560, rng)
    headc = stickman(d, 1150, 3560, 175, "phone", face=1, mood="sad", rng=rng, letter=(400, 300))
    contact_shadow(d, 1150, 3598, 245, 50, rng, strength=150)
    A.update(face=headc, phone=(1334, 2458), letter=(1158, 2712))
    save(finish(img, "home_night", [mood_pool("home_night", 1150, 2700, 1200, 1200)]), "s15", A)


def s16():  # 2005 flashback: waiting room
    rng = random.Random(216)
    A = {}
    img = paper()
    d = ImageDraw.Draw(img, "RGBA")
    room(d, "grief", 2500, rng)
    for cx in (420, 1080, 1740):
        blob(d, [(cx - 220, 2150), (cx + 220, 2140), (cx + 240, 2520), (cx - 240, 2530)],
             (108, 118, 126), rng, w=10)
        ink_line(d, [(cx - 200, 2530), (cx - 200, 2760)], w=10, rng=rng)
        ink_line(d, [(cx + 200, 2530), (cx + 200, 2760)], w=10, rng=rng)
    contact_shadow(d, 1080, 2736, 240, 46, rng, strength=120)
    headc = stickman(d, 1080, 2700, 170, "despair", face=1, mood="sad", rng=rng, shirt=(96, 108, 96))
    d.rectangle([300, 400, W - 300, 470], fill=(226, 232, 230))
    A.update(man_head=headc, chairs_l=(420, 2350), chairs_r=(1740, 2350), light=(1080, 435))
    save(finish(img, "grief"), "s16", A)


def s17():  # the house, sold
    rng = random.Random(217)
    A = {}
    img = paper()
    d = ImageDraw.Draw(img, "RGBA")
    room(d, "cold", 2540, rng)
    blob(d, [(430, 1400), (1730, 1400), (1730, 2540), (430, 2540)], (196, 190, 176), rng, w=12)
    blob(d, [(330, 1440), (1080, 1050), (1830, 1440)], (150, 100, 76), rng, w=12)
    blob(d, [(880, 1900), (1280, 1900), (1280, 2540), (880, 2540)], (110, 84, 62), rng, w=10)
    for (wx, wy) in ((560, 1700), (1440, 1700)):
        blob(d, [(wx, wy), (wx + 220, wy), (wx + 220, wy + 220), (wx, wy + 220)],
             (168, 188, 196), rng, w=8)
    ink_line(d, [(420, 2900), (420, 2560)], w=12, rng=rng)
    blob(d, [(180, 2380), (700, 2360), (710, 2570), (190, 2590)], (240, 236, 226), rng, w=9)
    blob(d, [(1450, 2300), (2050, 2300), (2060, 2560), (1440, 2560)], (130, 136, 142), rng, w=9)
    for (bx, bh) in ((1250, 190), (1420, 240)):
        blob(d, [(bx, 2560 - bh), (bx + 150, 2560 - bh - 12), (bx + 160, 2560), (bx + 10, 2560)],
             (150, 128, 96), rng, w=7)
    A.update(sign=(445, 2470), house=(1080, 1800), door=(1080, 2220), truck=(1750, 2430),
             roof=(1080, 1250))
    save(finish(img, "cold"), "s17", A)


def s18():  # the garage, workbench under the bulb
    rng = random.Random(218)
    A = {}
    img = paper()
    d = ImageDraw.Draw(img, "RGBA")
    room(d, "garage", 2620, rng)
    sh = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    dsh = ImageDraw.Draw(sh)
    dsh.polygon([(1500, 400), (1720, 400), (2050, 2900), (1350, 2900)], fill=(255, 240, 200, 60))
    img.paste(sh.filter(ImageFilter.GaussianBlur(26)), (0, 0), sh.filter(ImageFilter.GaussianBlur(26)))
    d = ImageDraw.Draw(img, "RGBA")
    blob(d, [(560, 1960), (1560, 1940), (1600, 2140), (520, 2160)], (120, 94, 66), rng, w=12)
    for lx in (600, 1480):
        blob(d, [(lx, 2140), (lx + 90, 2140), (lx + 80, 3200), (lx - 10, 3200)], (96, 74, 52), rng, w=10)
    d.rectangle([640, 700, 1500, 1920], fill=(104, 88, 70))
    for tx in range(680, 1460, 120):
        for ty in range(780, 1860, 150):
            d.ellipse([tx, ty, tx + 16, ty + 16], fill=(70, 58, 46))
    for (tx, ty, th) in ((760, 940, 280), (1120, 1020, 320), (1340, 900, 260)):
        ink_line(d, [(tx, ty), (tx + 14, ty + th)], w=14, rng=rng)
    lamp_hanging(d, 1080, 0, 2620, rng, s=1.0)
    contact_shadow(d, 300, 3336, 190, 40, rng, strength=130)
    headc = stickman(d, 300, 3300, 135, "stand", face=1, mood="neutral", rng=rng)
    dust_motes(d, (1200, 600, 2000, 2600), 60, rng)
    A.update(bench=(1080, 2050), leg_l=(645, 2670), leg_r=(1520, 2670), bulb=(1080, 630),
             hero_head=headc, pegboard=(1070, 1300))
    save(finish(img, "garage", [mood_pool("garage", 1080, 1900, 1150, 1500)]), "s18", A)


def s19():  # David at the porch with the photo, two tenants
    rng = random.Random(219)
    A = {}
    img = paper()
    d = ImageDraw.Draw(img, "RGBA")
    room(d, "morning", 2580, rng)
    d.rectangle([300, 900, W - 260, 2580], fill=(206, 196, 176))
    blob(d, [(1180, 1450), (1560, 1450), (1560, 2580), (1180, 2580)], (96, 118, 96), rng, w=12)
    d.ellipse([1470, 1950, 1510, 1990], fill=D.MUSTARD)
    d.ellipse([1080, 1150, 1160, 1230], fill=(255, 226, 150))
    contact_shadow(d, 760, 3500, 225, 38, rng, strength=95)
    headc = stickman(d, 760, 3480, 165, "hold_book", face=1, mood="neutral", rng=rng,
                     shirt=(90, 122, 84))
    blob(d, [(880, 2780), (1150, 2770), (1160, 2990), (890, 3000)], (244, 240, 228), rng, w=7)
    ink_ellipse(d, 1015, 2870, 60, 60, w=5, rng=rng, fill=(196, 188, 170))
    contact_shadow(d, 1800, 3456, 195, 40, rng, strength=90)
    contact_shadow(d, 2020, 3416, 180, 38, rng, strength=90)
    h2 = stickman(d, 1800, 3420, 140, "stand", face=-1, rng=rng, shirt=D.TEAL)
    h3 = stickman(d, 2020, 3380, 128, "stand", face=-1, rng=rng, shirt=D.MUSTARD)
    A.update(david_head=headc, photo=(1020, 2885), tenants=(1910, 3010), door=(1370, 2000))
    save(finish(img, "morning", [mood_pool("morning", 1000, 2400, 1600, 1600)]), "s19", A)


def s20():  # hollow leg macro
    rng = random.Random(220)
    A = {}
    img = paper()
    d = ImageDraw.Draw(img, "RGBA")
    d.rectangle([0, 0, W, H], fill=(56, 48, 40))
    blob(d, [(620, 500), (1560, 480), (1600, 3300), (580, 3320)], (108, 84, 60), rng, w=14)
    ink_line(d, [(700, 560), (700, 3240)], w=10, rng=rng, fill=(70, 54, 40))
    blob(d, [(880, 1900), (1340, 1880), (1360, 2500), (900, 2520)], (24, 20, 16), rng, w=12)
    ink_line(d, [(1900, 700), (1500, 1500), (1230, 2050)], w=54, rng=rng)
    ink_ellipse(d, 1195, 2120, 105, 105, fill=D.INK, w=5, rng=rng)
    dust_motes(d, (900, 1500, 1500, 2400), 40, rng)
    A.update(hollow=(1120, 2200), hand=(1195, 2120), arm=(1700, 1100))
    save(finish(img, "garage", [mood_pool("garage", 1080, 700, 1100, 800)]), "s20", A)


def s21():  # bonds + deed in the strongbox
    rng = random.Random(221)
    A = {}
    img = paper()
    d = ImageDraw.Draw(img, "RGBA")
    d.rectangle([0, 0, W, H], fill=(74, 60, 48))
    blob(d, [(420, 1250), (1740, 1230), (1760, 2450), (400, 2470)], (86, 66, 50), rng, w=12)
    d.rectangle([420, 2450, 1740, 2620], fill=(104, 80, 58))
    for i in range(5):
        yoff = 2430 - i * 40
        blob(d, [(1150 + i * 14, yoff), (1810 + i * 10, yoff - 18), (1830 + i * 10, yoff + 130),
                 (1170 + i * 14, yoff + 148)], (238, 229, 203), rng, w=7)
        ink_line(d, [(1220, yoff + 52), (1770, yoff + 38)], w=6, rng=rng, fill=(150, 120, 80))
        ink_ellipse(d, 1660, yoff + 74, 56, 56, w=5, rng=rng, fill=None)
        ink_line(d, [(1225, yoff + 96), (1560, yoff + 88)], w=5, rng=rng, fill=(160, 132, 92))
    blob(d, [(500, 2000), (1180, 1980), (1200, 2760), (520, 2780)], (244, 236, 212), rng, w=10)
    squiggles(d, 580, 2140, 520, 6, rng, gap=64, dark=(110, 96, 74))
    d.ellipse([770, 2420, 970, 2620], fill=D.RED_STAMP)
    ink_ellipse(d, 870, 2520, 62, 62, w=5, rng=rng, fill=(150, 44, 36))
    blob(d, [(360, 2600), (1800, 2580), (1820, 2760), (340, 2780)], (118, 92, 66), rng, w=12)
    dust_motes(d, (700, 900, 1700, 2100), 70, rng)
    A.update(bonds=(1500, 2350), deed=(850, 2380), seal=(870, 2520), box=(1080, 1950))
    save(finish(img, "garage", [mood_pool("garage", 1120, 2050, 1350, 1250)]), "s21", A)


def s22():  # David clutching the book, golden light
    rng = random.Random(222)
    A = {}
    img = paper()
    d = ImageDraw.Draw(img, "RGBA")
    room(d, "golden", 2760, rng)
    d.rectangle([1450, 500, 2050, 1900], fill=(252, 214, 140))
    ink_path(d, [(1450, 500), (2050, 500), (2050, 1900), (1450, 1900)], w=12, rng=rng, closed=True)
    ink_line(d, [(1450, 1200), (2050, 1200)], w=10, rng=rng)
    ink_line(d, [(1750, 500), (1750, 1900)], w=10, rng=rng)
    contact_shadow(d, 900, 3596, 250, 48, rng, strength=140)
    headc = stickman(d, 900, 3560, 185, "clutch", face=1, mood="sad", rng=rng,
                     shirt=(90, 122, 84), book=(360, 500, _COVER[0]))
    ink_path(d, [(838, 3010), (824, 3070), (840, 3120)], w=6, rng=rng, fill=(150, 170, 200))
    ink_path(d, [(980, 3010), (990, 3075), (972, 3130)], w=6, rng=rng, fill=(150, 170, 200))
    _t = SPEC.get("cover_title", "DUNE")
    hand_word2(d, 763, 2495, _t, min(58, int(360 / (len(_t) * 1.35))), rng, fill=(250, 248, 242))
    A.update(face=headc, book=(909, 2681), window=(1750, 1200))
    save(finish(img, "golden", [mood_pool("golden", 1700, 1300, 1400, 1600)]), "s22", A)


def s23():  # cafe table, two mugs, the book between — objects ON the table
    rng = random.Random(223)
    A = {}
    img = paper()
    d = ImageDraw.Draw(img, "RGBA")
    d.rectangle([0, 0, W, H], fill=D.MOODS["cafe"]["bg"])
    # rainy window with city bokeh low, near the tabletop's horizon
    d.rectangle([140, 200, W - 140, 2150], fill=(150, 168, 176))
    for _ in range(70):
        xx = rng.uniform(180, W - 180); yy = rng.uniform(240, 2100)
        d.line([xx, yy, xx - 8, yy + rng.uniform(60, 150)], fill=(220, 232, 238, 90), width=4)
    for bx in (420, 900, 1450, 1900):
        d.ellipse([bx, 1600, bx + 90, 1690], fill=(255, 214, 140, 190))
    ink_path(d, [(140, 200), (140, 2150)], w=12, rng=rng)
    ink_path(d, [(W - 140, 200), (W - 140, 2150)], w=12, rng=rng)
    # table: back edge strip first, then the mugs/book stand on it, then front
    d.rectangle([120, 2150, W - 120, 2450], fill=(152, 118, 88))
    ink_line(d, [(120, 2150), (W - 120, 2130)], w=10, rng=rng, fill=(110, 88, 62))
    # painted window decal — Paxiul-branded when the story leaves the cafe
    # unnamed (design.BRAND); sits between the mugs, above the book
    cafe_sign = D.BRAND["cafe_sign"]
    tw = text_width(cafe_sign, 46)
    hx = 1080 - tw / 2
    hand_word2(d, hx, 1770, cafe_sign, 46, rng, fill=(250, 248, 242, 216), weight=0.15)
    ink_line(d, [(hx - 18, 1930), (hx + tw + 18, 1930)], w=6, rng=rng,
             fill=(250, 248, 242, 170))

    def mug(cx, base_y):
        body = [(cx - 150, base_y - 460), (cx + 150, base_y - 460),
                (cx + 170, base_y), (cx - 170, base_y)]
        blob(d, body, (250, 246, 236), rng, w=9)
        d.ellipse([cx - 128, base_y - 452, cx + 128, base_y - 380], fill=(94, 72, 52))
        ink_ellipse(d, cx, base_y - 416, 128, 36, fill=None, w=6, rng=rng)
        ink_path(d, [(cx + 165, base_y - 330), (cx + 265, base_y - 310),
                     (cx + 255, base_y - 160), (cx + 160, base_y - 140)],
                 w=14, rng=rng)
        steaming(d, cx, base_y - 500, rng, s=1.0)
    mug(600, 2440)
    mug(1620, 2440)
    # the book between: rust cover, planet hint, worn spine
    blob(d, [(830, 2160), (1350, 2140), (1370, 2400), (850, 2420)], D.RUST, rng, w=9)
    d.ellipse([960, 2230, 1130, 2340], fill=D.MUSTARD)
    ink_line(d, [(860, 2160), (872, 2415)], w=6, rng=rng, fill=_COVER[1])
    # table front face
    blob(d, [(120, 2440), (W - 120, 2430), (W - 80, 3260), (160, 3280)], (138, 107, 79), rng, w=12)
    A.update(book=(1090, 2290), cup_l=(600, 2200), cup_r=(1620, 2200), window=(1080, 1100))
    save(finish(img, "cafe", [mood_pool("cafe", 1080, 1900, 1500, 1500)]), "s23", A)


def s24():  # the book alone on the shelf
    rng = random.Random(224)
    A = {}
    img = paper()
    d = ImageDraw.Draw(img, "RGBA")
    d.rectangle([0, 0, W, H], fill=(64, 54, 44))
    for sy in (2400, 3300):
        blob(d, [(180, sy), (W - 160, sy - 20), (W - 140, sy + 90), (200, sy + 110)],
             (110, 86, 60), rng, w=10)
    blob(d, [(920, 1560), (1330, 1545), (1345, 2390), (935, 2400)], _COVER[0], rng, w=12)
    ink_line(d, [(1000, 1560), (1010, 2390)], w=8, rng=rng, fill=_COVER[1])
    d.ellipse([1100, 1750, 1320, 1970], fill=D.MUSTARD)
    _t = SPEC.get("cover_title", "DUNE")
    hand_word2(d, 1035, 1590, _t, min(56, int(425 / (len(_t) * 1.35))), rng, fill=(250, 248, 242))
    for (bx, bw, bh) in ((600, 130, 760), (1500, 120, 700), (1700, 140, 780)):
        blob(d, [(bx, 2400 - bh), (bx + bw, 2400 - bh - 14), (bx + bw + 6, 2400), (bx, 2400)],
             (74, 60, 48), rng, w=8)
    dust_motes(d, (700, 1000, 1600, 2200), 60, rng)
    A.update(book=(1130, 1970), shelf=(1080, 2440), pool=(1120, 1700))
    save(finish(img, "finale", [mood_pool("finale", 1130, 1900, 1000, 1300)]), "s24", A)


# ------------------------------------------------------------ screen stills
# The messaging sequence (plan beats 33/34/36/37): the social profile page,
# the sent message, the reply, the incoming call.  Full-bleed "screen"
# macros in the film's own ink language — no lettering (the no_text floor):
# names are squiggle bands, icons are drawn symbols, all words stay in the
# narration, captions and title cards.

def _panel(d, box, fill, rng, w=10, r=56, outline=D.INK):
    """Hand-drawn UI panel: chamfered rounded rect through the kit ink."""
    x0, y0, x1, y1 = box
    pts = [(x0 + r, y0), (x1 - r, y0), (x1, y0 + r), (x1, y1 - r),
           (x1 - r, y1), (x0 + r, y1), (x0, y1 - r), (x0, y0 + r)]
    blob(d, pts, fill, rng, w=w, outline=outline)


def _handset(d, cx, cy, s, col):
    """Receiver glyph: bridge arc + two earpiece pads."""
    d.arc([cx - s, cy - s, cx + s, cy + s], 205, 335, fill=col, width=max(10, int(s * 0.30)))
    for sgn in (-1, 1):
        x = cx + sgn * s * 0.88
        y = cy - s * 0.36
        d.rounded_rectangle([x - s * 0.24, y - s * 0.24, x + s * 0.24, y + s * 0.24],
                            radius=int(s * 0.14), fill=col)


def _avatar_tile(size, skin, hair, cloth, glasses, eye=None, mouth=None, pad=6):
    """Bust portrait on a circular tile (detector-safe: no ink ring, low
    contrast, eye dots only when eye= is given)."""
    av = Image.new("RGBA", (size, size), (0, 0, 0, 0))
    da = ImageDraw.Draw(av)
    u = size / 620.0
    da.ellipse([0, 0, size, size], fill=(222, 214, 196) if skin else (88, 100, 118))
    da.polygon([(60 * u, size), (130 * u, 470 * u), (310 * u, 420 * u),
                (490 * u, 470 * u), (560 * u, size)], fill=cloth)
    da.ellipse([200 * u, 145 * u, 420 * u, 365 * u], fill=skin)
    for k in range(5):
        da.arc([(210 + k * 6) * u, (140 + k * 10) * u, (410 + k * 6) * u,
                (300 + k * 10) * u], 180, 360, fill=hair, width=max(8, int(13 * u)))
    if glasses:
        for ex in (262, 358):
            da.ellipse([(ex - 38) * u, 228 * u, (ex + 38) * u, 296 * u],
                       outline=glasses, width=max(4, int(5 * u)))
        da.line([(300 * u, 262 * u), (320 * u, 262 * u)], fill=glasses,
                width=max(4, int(5 * u)))
    if eye:
        for ex in (262, 358):
            da.ellipse([(ex - 9) * u, 254 * u, (ex + 9) * u, 272 * u], fill=eye)
    if mouth:
        da.arc([280 * u, 300 * u, 340 * u, 340 * u], 20, 160, fill=mouth,
               width=max(4, int(6 * u)))
    mask = Image.new("L", (size, size), 0)
    ImageDraw.Draw(mask).ellipse([pad, pad, size - pad, size - pad], fill=255)
    return av, mask


def s25():  # the profile page — David Halloway, found
    rng = random.Random(225)
    A = {}
    img = paper()
    d = ImageDraw.Draw(img, "RGBA")
    d.rectangle([0, 0, W, H], fill=(247, 243, 232))
    # app chrome: slate header, logo dot, search pill
    d.rectangle([0, 140, W, 470], fill=D.SLATE)
    ink_path(d, [(0, 470), (W, 470), (W, 140), (0, 140)], w=10, rng=rng, closed=True)
    d.ellipse([190, 245, 310, 365], fill=(226, 220, 206))
    _panel(d, (400, 250, 1150, 360), (94, 112, 126), rng, w=7, r=52,
           outline=(56, 68, 82))
    squiggles(d, 470, 285, 380, 1, rng, gap=34, dark=(210, 216, 222))
    # avatar: a man in his fifties (glasses, grey hair), low-contrast photo
    av, mask = _avatar_tile(620, (226, 216, 200), (150, 144, 132), (168, 164, 148),
                            (110, 104, 94), eye=(86, 80, 70), mouth=(150, 140, 126))
    img.paste(av, (310, 770), mask)
    d = ImageDraw.Draw(img, "RGBA")
    ink_ellipse(d, 620, 1080, 309, 309, w=10, rng=rng)
    # name band + town line (squiggle language, like the obituary)
    for _ in range(2):
        squiggles(d, 430, 1548, 780, 1, rng, gap=44, dark=(72, 66, 58))
    squiggles(d, 430, 1668, 430, 1, rng, gap=38, dark=(112, 104, 92))
    # action pills: message + connect
    _panel(d, (430, 1810, 950, 1950), D.SLATE, rng, w=8, r=64)
    squiggles(d, 500, 1862, 320, 1, rng, gap=34, dark=(226, 220, 206))
    _panel(d, (1000, 1810, 1430, 1950), (247, 243, 232), rng, w=8, r=64)
    squiggles(d, 1060, 1862, 300, 1, rng, gap=34, dark=(112, 104, 92))
    # the message box waits below
    ink_line(d, [(300, 2090), (1860, 2082)], w=6, rng=rng, fill=(168, 158, 142))
    _panel(d, (430, 2230, 1730, 2680), D.IVORY, rng, w=10, r=70)
    squiggles(d, 510, 2410, 640, 1, rng, gap=38, dark=(150, 142, 128))
    d.polygon([(1560, 2400), (1700, 2455), (1560, 2510)], fill=D.SLATE)
    ink_path(d, [(1560, 2400), (1700, 2455), (1560, 2510)], w=7, rng=rng, closed=True)
    A.update(page=(1080, 1500), header=(700, 300), avatar=(620, 1080),
             name=(760, 1580), town=(600, 1700), pills=(900, 1880),
             msgbox=(1080, 2450))
    save(finish(img, "desk_night", [mood_pool("desk_night", 1080, 1500, 1500, 1300)]),
         "s25", A)


def s26():  # the sent message — a long bubble, settled as sent
    rng = random.Random(226)
    A = {}
    img = paper()
    d = ImageDraw.Draw(img, "RGBA")
    d.rectangle([0, 0, W, H], fill=(243, 238, 226))
    # chat header: back chevron, his dot, his name band, active dot
    d.rectangle([0, 120, W, 440], fill=D.SLATE)
    ink_path(d, [(0, 440), (W, 440), (W, 120), (0, 120)], w=10, rng=rng, closed=True)
    ink_line(d, [(190, 210), (120, 280)], w=12, rng=rng, fill=(226, 220, 206))
    ink_line(d, [(120, 280), (190, 350)], w=12, rng=rng, fill=(226, 220, 206))
    av, mask = _avatar_tile(140, (226, 216, 200), (150, 144, 132), (168, 164, 148),
                            (110, 104, 94))
    img.paste(av, (320, 210), mask)
    d = ImageDraw.Draw(img, "RGBA")
    squiggles(d, 520, 245, 420, 1, rng, gap=40, dark=(226, 220, 206))
    d.ellipse([980, 320, 1016, 356], fill=D.SAGE)
    # the long message, right-aligned, mustard-tinted paper
    _panel(d, (900, 800, 1960, 1720), (247, 232, 196), rng, w=10, r=70)
    for i in range(5):
        squiggles(d, 990, 920 + i * 150, 860 - (90 if i % 2 else 0), 1, rng,
                  gap=44, dark=(80, 72, 60))
    d.polygon([(1958, 1560), (2030, 1610), (1958, 1660)], fill=(247, 232, 196))
    ink_path(d, [(1958, 1560), (2030, 1610), (1958, 1660)], w=8, rng=rng, closed=True)
    # settled as sent: two small ticks under the bubble
    ink_line(d, [(1800, 1810), (1840, 1850)], w=9, rng=rng, fill=(96, 108, 96))
    ink_line(d, [(1840, 1850), (1900, 1770)], w=9, rng=rng, fill=(96, 108, 96))
    ink_line(d, [(1860, 1810), (1900, 1850)], w=9, rng=rng, fill=(96, 108, 96))
    ink_line(d, [(1900, 1850), (1960, 1770)], w=9, rng=rng, fill=(96, 108, 96))
    A.update(screen=(1080, 1300), header=(700, 280), bubble=(1430, 1260),
             ticks=(1880, 1810), thread=(1080, 2400))
    save(finish(img, "desk_night", [mood_pool("desk_night", 1400, 1300, 1400, 1250)]),
         "s26", A)


def s27():  # the reply — a grey bubble and the stunned question
    rng = random.Random(227)
    A = {}
    img = paper()
    d = ImageDraw.Draw(img, "RGBA")
    d.rectangle([0, 0, W, H], fill=(243, 238, 226))
    d.rectangle([0, 120, W, 440], fill=D.SLATE)
    ink_path(d, [(0, 440), (W, 440), (W, 120), (0, 120)], w=10, rng=rng, closed=True)
    ink_line(d, [(190, 210), (120, 280)], w=12, rng=rng, fill=(226, 220, 206))
    ink_line(d, [(120, 280), (190, 350)], w=12, rng=rng, fill=(226, 220, 206))
    av, mask = _avatar_tile(140, (226, 216, 200), (150, 144, 132), (168, 164, 148),
                            (110, 104, 94))
    img.paste(av, (320, 210), mask)
    d = ImageDraw.Draw(img, "RGBA")
    squiggles(d, 520, 245, 420, 1, rng, gap=40, dark=(226, 220, 206))
    d.ellipse([980, 320, 1016, 356], fill=D.SAGE)
    # my message, now a small stub at the top
    _panel(d, (1240, 520, 1960, 860), (247, 232, 196), rng, w=9, r=56)
    squiggles(d, 1320, 600, 560, 1, rng, gap=44, dark=(80, 72, 60))
    squiggles(d, 1320, 690, 380, 1, rng, gap=44, dark=(80, 72, 60))
    # his reply: grey bubble, left-aligned, heavy squiggle text
    _panel(d, (200, 1580, 1240, 2600), (222, 218, 206), rng, w=10, r=70)
    for i in range(4):
        squiggles(d, 290, 1700 + i * 190, 840 - (120 if i % 2 else 0), 1, rng,
                  gap=48, dark=(72, 66, 58))
    d.polygon([(202, 2340), (130, 2395), (202, 2450)], fill=(222, 218, 206))
    ink_path(d, [(202, 2340), (130, 2395), (202, 2450)], w=8, rng=rng, closed=True)
    # the stunned question, drawn large beside it
    d.arc([1450, 1750, 1730, 2030], 180, 405, fill=(72, 66, 58), width=24)
    ink_path(d, [(1689, 1989), (1655, 2075), (1602, 2112)], w=24, rng=rng)
    d.ellipse([1560, 2180, 1642, 2262], fill=(72, 66, 58))
    A.update(screen=(1080, 1500), sent_stub=(1600, 690), reply=(720, 2090),
             question=(1590, 2000))
    save(finish(img, "desk_night", [mood_pool("desk_night", 800, 2000, 1400, 1300)]),
         "s27", A)


def s28():  # the incoming call — the phone lights up
    rng = random.Random(228)
    A = {}
    img = paper()
    d = ImageDraw.Draw(img, "RGBA")
    d.rectangle([0, 0, W, H], fill=(52, 62, 80))
    # caller avatar: dim portrait, no ring, no eyes (detector-safe)
    av, mask = _avatar_tile(620, (96, 108, 126), (128, 138, 152), (108, 118, 134),
                            (108, 118, 134))
    img.paste(av, (770, 870), mask)
    d = ImageDraw.Draw(img, "RGBA")
    ink_ellipse(d, 1080, 1180, 307, 307, w=9, rng=rng, outline=(140, 150, 164))
    # his name, and the pulsing answer
    for _ in range(2):
        squiggles(d, 760, 1600, 640, 1, rng, gap=46, dark=(226, 220, 206))
    squiggles(d, 860, 1740, 440, 1, rng, gap=38, dark=(150, 158, 170))
    # decline / answer
    d.ellipse([500, 2540, 820, 2860], fill=(150, 64, 52))
    _handset(d, 660, 2700, 78, (240, 230, 214))
    d.ellipse([1340, 2540, 1660, 2860], fill=D.SAGE)
    _handset(d, 1500, 2700, 78, (250, 246, 236))
    A.update(screen=(1080, 1800), avatar=(1080, 1180), caller=(1000, 1640),
             answer=(1500, 2700), decline=(660, 2700))
    save(finish(img, "desk_night", [mood_pool("desk_night", 1080, 1900, 1300, 1300)]),
         "s28", A)


