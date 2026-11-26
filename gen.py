#!/usr/bin/env python3
"""gen.py - renders "THE WORLD IN ONE DAY - Thursday 26 November 2026".

Deterministic by construction: fixed seed, fixed geometry, no clock, no
environment input. Draws at 2048x2048 and downscales to entry.png at
1024x1024 (<= 1 MiB). PIL is a build-time tool only; the shipped
entrypoint is main.ts.
"""

import hashlib
import io
import math
import os
import random

from PIL import Image, ImageChops, ImageDraw, ImageFilter, ImageFont

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, "entry.png")

W = 2048
SEED = 20261126

FONT_DIR = "/usr/share/fonts/truetype/dejavu"
SANS = os.path.join(FONT_DIR, "DejaVuSans.ttf")
SANSB = os.path.join(FONT_DIR, "DejaVuSans-Bold.ttf")
CONDB = os.path.join(FONT_DIR, "DejaVuSansCondensed-Bold.ttf")
CONDR = os.path.join(FONT_DIR, "DejaVuSansCondensed.ttf")
if not os.path.exists(CONDB):
    CONDB = SANSB
if not os.path.exists(CONDR):
    CONDR = SANS

_font_cache = {}


def font(path, size):
    key = (path, size)
    if key not in _font_cache:
        _font_cache[key] = ImageFont.truetype(path, size)
    return _font_cache[key]


def text_w(d, s, f):
    return d.textlength(s, font=f)


def fit_font(d, s, path, start, min_size, max_w):
    size = start
    while size > min_size:
        f = font(path, size)
        if text_w(d, s, f) <= max_w:
            return f
        size -= 2
    return font(path, min_size)


def wrap_lines(d, s, f, max_w):
    lines = []
    cur = ""
    for word in s.split(" "):
        trial = word if not cur else cur + " " + word
        if text_w(d, trial, f) <= max_w:
            cur = trial
        else:
            if cur:
                lines.append(cur)
            cur = word
    if cur:
        lines.append(cur)
    return lines


def wrap_fit(d, s, path, start, min_size, max_w, max_lines, line_h_ratio=1.18):
    """Largest font (<= start) whose wrap fits max_lines; returns (font, lines)."""
    size = start
    while size > min_size:
        f = font(path, size)
        lines = wrap_lines(d, s, f, max_w)
        if len(lines) <= max_lines:
            return f, lines
        size -= 2
    f = font(path, min_size)
    return f, wrap_lines(d, s, f, max_w)


def uniform_fit(d, texts, path, start, min_size, max_w, max_lines):
    """Largest font (<= start) at which EVERY text wraps within max_lines,
    so a row of panels or a column shares one font size."""
    size = start
    while size > min_size:
        f = font(path, size)
        if all(len(wrap_lines(d, t, f, max_w)) <= max_lines for t in texts):
            return f
        size -= 2
    return font(path, min_size)


def wrap_brief(d, rest, f_rest, col_w, first_w):
    """Wrap a brief's body text: the first line gets first_w (what is left
    of the column after the bold label), later lines get the full col_w."""
    lines = []
    cur = ""
    avail = first_w
    for word in rest.split(" "):
        trial = word if not cur else cur + " " + word
        if text_w(d, trial, f_rest) <= avail:
            cur = trial
        else:
            if cur:
                lines.append(cur)
            cur = word
            avail = col_w
    if cur:
        lines.append(cur)
    return lines


def lerp(a, b, t):
    return tuple(int(a[i] + (b[i] - a[i]) * t) for i in range(3))


# ---------------------------------------------------------------------------
# Hero scene: a vast oil refinery at dusk, burning.
# Scene-local canvas 2048 x 636, ground line GY.
# ---------------------------------------------------------------------------

SCENE_H = 636
GY = 571  # ground line inside the scene


def flame_poly(d, cx, base, h, w, rng, color, scale=1.0):
    """One teardrop flame: wide base, jittered tip."""
    hw = w * scale / 2.0
    hh = h * scale
    tip_x = cx + rng.uniform(-0.08, 0.08) * w
    pts = [
        (cx - hw, base),
        (cx - hw * 0.82, base - hh * 0.35),
        (cx - hw * 0.42, base - hh * 0.68),
        (tip_x, base - hh),
        (cx + hw * 0.42, base - hh * 0.68),
        (cx + hw * 0.82, base - hh * 0.35),
        (cx + hw, base),
    ]
    d.polygon(pts, fill=color)
    d.ellipse([cx - hw, base - 26 * scale, cx + hw, base + 14 * scale], fill=color)


def billow_flame(d, cx, base, h, w, rng):
    """A billowing fire plume: overlapping jittered blobs, wide at the base,
    narrowing and breaking up as they rise. Layered dark red -> pale yellow."""
    layers = [
        ((214, 44, 8, 255), 1.0),
        ((255, 84, 14, 255), 0.86),
        ((255, 128, 22, 255), 0.70),
        ((255, 178, 48, 255), 0.52),
        ((255, 222, 110, 255), 0.34),
        ((255, 246, 186, 255), 0.20),
    ]
    for color, s in layers:
        hw = w * s / 2.0
        hh = h * s
        # wide base
        d.ellipse([cx - hw * 1.06, base - hh * 0.16, cx + hw * 1.06, base + 10 * s], fill=color)
        n = 9
        for i in range(n):
            t = i / (n - 1)
            y = base - hh * (0.10 + 0.86 * t)
            x = cx + rng.uniform(-0.09, 0.09) * w * (1.0 - 0.45 * t) + t * t * w * 0.07
            r = hw * (1.0 - 0.72 * t) * (0.80 + 0.30 * math.sin(t * math.pi)) * rng.uniform(0.86, 1.14)
            d.ellipse([x - r, y - r * 0.92, x + r, y + r * 0.92], fill=color)
            if t < 0.45:  # side lobes low down make the base billow sideways
                for sgn in (-1, 1):
                    lx = cx + sgn * hw * rng.uniform(0.45, 0.72)
                    ly = base - hh * rng.uniform(0.08, 0.30)
                    lr = hw * rng.uniform(0.34, 0.52)
                    d.ellipse([lx - lr, ly - lr * 0.9, lx + lr, ly + lr * 0.9], fill=color)
        # detached tip blob, slightly offset - the plume breaks up as it rises
        tx = cx + rng.uniform(-0.10, 0.10) * w
        tr = hw * 0.30
        d.ellipse([tx - tr, base - hh - tr * 0.7, tx + tr, base - hh + tr * 0.7], fill=color)


def build_scene():
    rng = random.Random(SEED)

    # --- sky: vertical dusk gradient, ember near the horizon -------------
    sky = Image.new("RGB", (1, SCENE_H))
    sp = sky.load()
    top = (7, 9, 24)
    mid = (26, 16, 30)
    low = (64, 30, 16)
    for y in range(SCENE_H):
        t = y / (SCENE_H - 1)
        if t < 0.62:
            c = lerp(top, mid, t / 0.62)
        else:
            c = lerp(mid, low, (t - 0.62) / 0.38)
        sp[0, y] = c
    scene = sky.resize((W, SCENE_H)).convert("RGBA")

    # --- ember glow behind the fire --------------------------------------
    glow = Image.new("RGB", (W, SCENE_H), (0, 0, 0))
    gd = ImageDraw.Draw(glow)
    gd.ellipse([W // 2 - 820, GY - 360, W // 2 + 820, GY + 130], fill=(128, 42, 8))
    gd.ellipse([W // 2 - 430, GY - 230, W // 2 + 430, GY + 80], fill=(120, 44, 8))
    glow = glow.filter(ImageFilter.GaussianBlur(90))
    scene = Image.alpha_composite(scene, ImageChops.screen(scene.convert("RGB"), glow).convert("RGBA"))

    # --- ground ------------------------------------------------------------
    d = ImageDraw.Draw(scene)
    d.rectangle([0, GY, W, SCENE_H], fill=(7, 6, 9, 255))
    d.line([0, GY, W, GY], fill=(70, 36, 18, 255), width=3)

    # --- thick black smoke columns (behind the structures) ----------------
    smoke = Image.new("RGBA", (W, SCENE_H), (0, 0, 0, 0))
    sd = ImageDraw.Draw(smoke)
    columns = [
        (1024, 295, 120, 92, 300, 52),
        (880, 300, 300, 66, 235, 44),
        (1130, 285, 360, 80, 265, 48),
        (690, 330, 210, 52, 175, 30),
        (1360, 320, 260, 48, 160, 26),
    ]
    for cx0, base_y, drift, r0, r1, n in columns:
        for i in range(n):
            t = i / (n - 1)
            y = base_y - t * (base_y + 30)
            x = cx0 + drift * t + rng.uniform(-26, 26)
            r = r0 + (r1 - r0) * t
            sd.ellipse([x - r, y - r * 0.72, x + r, y + r * 0.72], fill=(8, 8, 10, 205))
    for i in range(20):  # canopy spreading along the top
        x = 420 + i * 76 + rng.uniform(-20, 20)
        r = rng.uniform(100, 185)
        sd.ellipse([x - r, 6 - r * 0.4, x + r, 6 + r * 0.55], fill=(8, 8, 10, 175))
    smoke = smoke.filter(ImageFilter.GaussianBlur(6))
    scene = Image.alpha_composite(scene, smoke)
    d = ImageDraw.Draw(scene)

    # --- fire glow, then the flames themselves (structures go in front) -------
    fglow = Image.new("RGB", (W, SCENE_H), (0, 0, 0))
    fd = ImageDraw.Draw(fglow)
    fd.ellipse([1024 - 330, GY - 330, 1024 + 330, GY + 60], fill=(150, 56, 8))
    fd.ellipse([742 - 170, GY - 190, 742 + 170, GY + 40], fill=(110, 40, 6))
    fd.ellipse([1338 - 150, GY - 150, 1338 + 150, GY + 40], fill=(100, 36, 6))
    fglow = fglow.filter(ImageFilter.GaussianBlur(55))
    scene = Image.alpha_composite(scene, ImageChops.screen(scene.convert("RGB"), fglow).convert("RGBA"))
    d = ImageDraw.Draw(scene)

    fires = [
        (1024, 420, 380),
        (742, 224, 204),
        (1338, 176, 168),
    ]
    for cx, fh, fw in fires:
        billow_flame(d, cx, GY + 8, fh, fw, rng)

    SIL = (5, 7, 13, 255)
    SIL2 = (9, 12, 22, 255)
    DET = (38, 50, 84, 255)

    # --- pipe racks ---------------------------------------------------------
    for x in range(60, 2000, 170):
        d.line([x, GY, x, GY - 128], fill=SIL2, width=7)
    for yy in (GY - 128, GY - 88):
        d.line([40, yy, 2010, yy], fill=SIL2, width=7)

    # --- distillation towers -------------------------------------------------
    def tower(x, w, h):
        d.rectangle([x, GY - h, x + w, GY], fill=SIL)
        d.ellipse([x, GY - h - w * 0.32, x + w, GY - h + w * 0.32], fill=SIL)
        steps = 5
        for i in range(1, steps):
            yy = GY - h + (h / steps) * i
            d.line([x - 7, yy, x + w + 7, yy], fill=DET, width=4)
        d.line([x + w // 2, GY - h, x + w // 2, GY - h - 26], fill=SIL, width=6)

    tower(150, 96, 350)
    tower(330, 66, 262)
    tower(1560, 84, 330)
    tower(1760, 60, 248)
    tower(1246, 52, 200)
    tower(706, 48, 176)

    # --- spherical storage tanks (unmistakable refinery shape) --------------
    def sphere(cx, r):
        cy = GY - r - 24
        d.line([cx - r * 0.55, cy + r * 0.6, cx - r * 0.72, GY], fill=SIL, width=8)
        d.line([cx + r * 0.55, cy + r * 0.6, cx + r * 0.72, GY], fill=SIL, width=8)
        d.ellipse([cx - r, cy - r, cx + r, cy + r], fill=SIL)
        d.line([cx - r, cy, cx + r, cy], fill=DET, width=4)
        d.line([cx, cy - r, cx, cy - r - 16], fill=SIL, width=6)

    sphere(520, 86)
    sphere(1440, 72)
    sphere(1905, 52)

    # --- cylindrical tanks ----------------------------------------------------
    def ctank(x, w, h):
        d.rectangle([x, GY - h, x + w, GY], fill=SIL2)
        d.ellipse([x, GY - h - 13, x + w, GY - h + 13], fill=SIL2)
        for i in (1, 2):
            yy = GY - h + (h / 3) * i
            d.line([x, yy, x + w, yy], fill=DET, width=3)

    ctank(56, 240, 100)
    ctank(1660, 200, 92)

    # --- chimney --------------------------------------------------------------
    d.rectangle([1330, GY - 285, 1372, GY], fill=SIL)
    d.rectangle([1324, GY - 292, 1378, GY - 278], fill=SIL)

    # --- flare stacks with small live flames ----------------------------------
    def flare(x, h):
        d.rectangle([x - 5, GY - h, x + 5, GY], fill=SIL)
        flame_poly(d, x, GY - h - 6, 52, 26, rng, (255, 138, 30, 255))
        flame_poly(d, x, GY - h - 6, 34, 15, rng, (255, 205, 92, 255))

    flare(92, 428)
    flare(1978, 398)

    # --- sparks -----------------------------------------------------------------
    spark_cols = [(255, 170, 60, 255), (255, 120, 30, 255), (255, 214, 116, 255)]
    for _ in range(140):
        cx = rng.choice([1024, 742, 1338]) + rng.uniform(-190, 190)
        y = GY - rng.uniform(30, 470)
        r = rng.uniform(2, 5.2)
        d.ellipse([cx - r, y - r, cx + r, y + r], fill=rng.choice(spark_cols))

    # --- foreground cylindrical tank overlapping the main flame base (depth) ----
    tx0, tx1, ttop = 806, 1106, GY - 118
    for x in range(tx0, tx1):
        t = (x - tx0) / (tx1 - tx0)
        # dark steel curving away at the edges, hot rim where the fire catches it
        c = lerp((8, 10, 16), (36, 31, 30), math.sin(t * math.pi) ** 1.5)
        if t > 0.93:
            c = lerp(c, (255, 122, 38), (t - 0.93) / 0.07)
        d.line([x, ttop, x, GY], fill=c + (255,))
    d.ellipse([tx0, ttop - 14, tx1, ttop + 14], fill=(17, 16, 19, 255))
    d.arc([tx0, ttop - 14, tx1, ttop + 14], start=295, end=65, fill=(255, 140, 44, 255), width=4)
    cy = GY - 60 - 22
    d.line([1150, cy + 40, 1138, GY], fill=(4, 6, 10, 255), width=8)
    d.line([1210, cy + 40, 1222, GY], fill=(4, 6, 10, 255), width=8)
    d.ellipse([1180 - 60, cy - 60, 1180 + 60, cy + 60], fill=(4, 6, 10, 255))

    # --- hot reflections on the ground -------------------------------------------
    refl = Image.new("RGBA", (W, SCENE_H), (0, 0, 0, 0))
    rd = ImageDraw.Draw(refl)
    for cx, rw in ((1024, 210), (742, 120), (1338, 105)):
        rd.ellipse([cx - rw, GY + 10, cx + rw, GY + 34], fill=(255, 110, 30, 64))
    rd.ellipse([846, GY + 8, 1066, GY + 27], fill=(255, 150, 50, 85))  # tank base reflection
    refl = refl.filter(ImageFilter.GaussianBlur(9))
    scene = Image.alpha_composite(scene, refl)

    return scene.convert("RGB")


# ---------------------------------------------------------------------------
# Majors motifs: bold, simple, geometric.
# Each draws inside a box (x, y, w, h=140).
# ---------------------------------------------------------------------------

STEEL = (198, 208, 226, 255)
STEEL2 = (168, 180, 204, 255)
DARK = (22, 25, 34, 255)
ORANGE = (255, 140, 44, 255)
YELLOW = (255, 205, 92, 255)


def motif_tanker(img, d, x, y, w, h):
    rng = random.Random(SEED + 1)
    # flames above the tank first (behind the body top edge)
    for cx, fh, fw in ((x + 120, 58, 52), (x + 185, 80, 64), (x + 250, 50, 46)):
        flame_poly(d, cx, y + 46, fh, fw, rng, (255, 116, 22, 255))
        flame_poly(d, cx, y + 46, fh, fw, rng, YELLOW, 0.55)
    # smoke puffs
    for cx, cy, r in ((x + 150, y + 2, 20), (x + 205, y - 4, 26), (x + 262, y + 4, 17)):
        d.ellipse([cx - r, cy - r * 0.7, cx + r, cy + r * 0.7], fill=(40, 42, 52, 255))
    # tank body + cab
    d.rounded_rectangle([x + 26, y + 40, x + 298, y + 98], radius=27, fill=STEEL)
    d.line([x + 40, y + 69, x + 284, y + 69], fill=ORANGE, width=6)
    d.polygon([(x + 304, y + 98), (x + 304, y + 58), (x + 336, y + 58),
               (x + 366, y + 80), (x + 366, y + 98)], fill=STEEL2)
    d.rectangle([x + 316, y + 64, x + 340, y + 78], fill=(228, 238, 252, 255))
    # wheels + road
    for cx in (x + 82, x + 244, x + 330):
        d.ellipse([cx - 16, y + 88, cx + 16, y + 120], fill=DARK)
        d.ellipse([cx - 6, y + 98, cx + 6, y + 110], fill=STEEL2)
    d.line([x + 6, y + 124, x + w - 6, y + 124], fill=(110, 122, 148, 255), width=5)


def motif_hormuz(img, d, x, y, w, h):
    rng = random.Random(SEED + 2)
    # hull + deck
    d.polygon([(x + 26, y + 88), (x + 330, y + 88), (x + 302, y + 116),
               (x + 56, y + 116)], fill=STEEL)
    d.rectangle([x + 50, y + 76, x + 306, y + 88], fill=STEEL2)
    # tank domes
    for cx in (x + 104, x + 168, x + 232):
        d.pieslice([cx - 30, y + 44, cx + 30, y + 92], 180, 360, fill=(216, 224, 240, 255))
    # bridge
    d.rectangle([x + 266, y + 40, x + 298, y + 76], fill=STEEL2)
    d.line([x + 270, y + 52, x + 294, y + 52], fill=(228, 238, 252, 255), width=4)
    # deck flames
    for cx, fh in ((x + 140, 44), (x + 205, 56)):
        flame_poly(d, cx, y + 62, fh, 40, rng, (255, 116, 22, 255))
        flame_poly(d, cx, y + 62, fh, 40, rng, YELLOW, 0.55)
    # naval mine in the water
    mx, my = x + 396, y + 94
    for a in range(0, 360, 45):
        rad = math.radians(a)
        d.line([mx, my, mx + 26 * math.cos(rad), my + 26 * math.sin(rad)], fill=DARK, width=5)
    d.ellipse([mx - 16, my - 16, mx + 16, my + 16], fill=DARK)
    d.ellipse([mx - 5, my - 8, mx + 3, my], fill=(120, 130, 150, 255))
    # water
    for row, yy in enumerate((y + 122, y + 133)):
        pts = []
        for i in range(0, int(w) - 8, 14):
            pts.append((x + 4 + i, yy + 3.5 * math.sin(i / 22.0 + row * 1.7)))
        d.line(pts, fill=(92, 152, 222, 255), width=3)


def motif_tariffs(img, d, x, y, w, h):
    tags = [
        (x + 96, y + 66, -14, (255, 140, 44, 255), "35%"),
        (x + 238, y + 58, 7, (233, 66, 44, 255), "20%"),
        (x + 372, y + 68, 17, (255, 192, 64, 255), "18%"),
    ]
    for cx, cy, ang, fill, label in tags:
        tw, th = 118, 84
        tile = Image.new("RGBA", (tw + 60, th + 60), (0, 0, 0, 0))
        td = ImageDraw.Draw(tile)
        td.rounded_rectangle([30, 30, 30 + tw, 30 + th], radius=14, fill=fill)
        td.ellipse([30 + 16, 30 + th / 2 - 9, 30 + 34, 30 + th / 2 + 9],
                   fill=(10, 13, 26, 255))
        f = font(CONDB, 46)
        twd = td.textlength(label, font=f)
        td.text((30 + (tw - twd) / 2 + 8, 30 + th / 2 - 25), label,
                font=f, fill=(24, 16, 8, 255))
        tile = tile.rotate(ang, resample=Image.BICUBIC, center=(30 + 24, 30 + th / 2))
        img.alpha_composite(tile, (int(cx - tile.width / 2), int(cy - tile.height / 2)))
        d.line([cx - 14, y + 2, cx - 8, cy - 40], fill=(150, 160, 184, 255), width=3)


def motif_mine(img, d, x, y, w, h):
    sx0, sx1 = x + 168, x + 268
    # lamp beams from the top corners, converging on the shaft mouth
    beams = Image.new("RGBA", (W, SCENE_H), (0, 0, 0, 0))  # placeholder size fixed below
    beams = Image.new("RGBA", (int(w), int(h) + 20), (0, 0, 0, 0))
    bd = ImageDraw.Draw(beams)
    bd.polygon([(36, 0), (sx0 - x + 16, 26), (sx0 - x + 62, 26)], fill=(255, 214, 92, 70))
    bd.polygon([(w - 36, 0), (sx1 - x - 62, 26), (sx1 - x - 16, 26)], fill=(255, 214, 92, 70))
    img.alpha_composite(beams, (int(x), int(y)))
    # shaft walls + cross beams
    d.line([sx0, y + 14, sx0, y + 132], fill=(150, 160, 182, 255), width=7)
    d.line([sx1, y + 14, sx1, y + 132], fill=(150, 160, 182, 255), width=7)
    for i in range(4):
        yy = y + 34 + i * 28
        d.line([sx0, yy, sx1, yy], fill=(110, 120, 144, 255), width=4)
    d.rectangle([sx0 - 12, y + 2, sx1 + 12, y + 16], fill=(150, 160, 182, 255))
    # flood water in the shaft
    d.rectangle([sx0 + 4, y + 92, sx1 - 4, y + 132], fill=(52, 110, 190, 255))
    pts = [(sx0 + 4 + i, y + 92 + 3 * math.sin(i / 11.0)) for i in range(0, int(sx1 - sx0 - 8), 10)]
    d.line(pts, fill=(150, 200, 245, 255), width=3)
    # helmet with lamp at the mouth
    cx = (sx0 + sx1) / 2
    d.pieslice([cx - 30, y - 18, cx + 30, y + 22], 180, 360, fill=(255, 192, 64, 255))
    d.rectangle([cx - 34, y + 0, cx + 34, y + 7], fill=(255, 192, 64, 255))
    d.ellipse([cx - 7, y - 14, cx + 7, y + 0], fill=(255, 246, 200, 255))
    # rope down the shaft
    d.line([cx + 44, y + 16, cx + 44, y + 88], fill=(190, 198, 216, 255), width=3)


# ---------------------------------------------------------------------------
# Page assembly
# ---------------------------------------------------------------------------

INK = (244, 236, 217, 255)
MUTED = (182, 192, 216, 255)
ACCENT = (255, 140, 44, 255)
TAGC = (255, 179, 92, 255)
PANEL = (17, 23, 44, 255)
PANEL_LINE = (52, 66, 105, 255)

MAJORS = [
    (motif_tanker,
     "FUEL TANKER INFERNO KILLS 31 ON CAIRO RING ROAD",
     "Tanker overturned in El Warraq, Giza, Wednesday evening; 31 dead, 21 injured, "
     "dozens of vehicles charred. Cause disputed: prosecutors say the driver lost "
     "control; Al-Ahram sources cite a fallen power cable."),
    (motif_hormuz,
     "IRAN SAYS TANKERS HIT MINES AND BURN IN THE STRAIT OF HORMUZ",
     "IRGC claim, not independently verified: two tankers struck sea mines north of "
     "Khasab on an \"unauthorised route\"; Hormuz shipping disrupted again."),
    (motif_tariffs,
     "TRUMP PROPOSES NEW TARIFFS ON 14 TRADING PARTNERS",
     "Section 301 duties of 15\u201335% proposed after an excess-capacity probe; "
     "China 20% on top of existing levies, Indonesia 18%, Vietnam up to 35%; "
     "comments close 5 January."),
    (motif_mine,
     "RESCUE HALTED BY RAIN AT FLOODED INDONESIAN GOLD MINE",
     "Bogor, West Java: 13 confirmed dead, 13 still trapped ~100 m down in an "
     "illegal mine flooded by the Ciseureuh River; heavy rain forced rescuers to "
     "pause on Thursday."),
]

BRIEFS = [
    ("EU", "Leaders clash in Brussels over a \u20ac45bn loan for Ukraine and the "
           "2028\u201334 budget; four countries object, decision eyed for December"),
    ("UKRAINE", "Kyiv says its strikes of 24\u201325 Nov damaged five jets at Russia's "
                "Savasleyka airbase (3 MiG-31, 2 Su-34); Moscow silent, damage unverified"),
    ("NORTH KOREA", "Kim Jong Un urges wider tactical-nuclear deployment as material "
                    "production expands, KCNA says"),
    ("SPAIN", "Snap election on Sunday 29 Nov: polls put PP ahead of S\u00e1nchez's PSOE, "
              "a PP\u2013Vox majority in prospect"),
    ("BANGLADESH", "Police fire tear gas at garment workers in Gazipur after a rejected "
                   "36% wage rise to $138 a month"),
    ("CHINA AI", "US chip curbs and an anti-distillation crackdown delay Z.AI's GLM-5.5 "
                 "and may double Moonshot's release cycle"),
    ("MINIMAX", "Researcher says confidential data sent to China's MiniMax was accessed "
                "by unidentified parties despite no-retention requests"),
    ("APPLE", "Apple pulls MiniMax's Talkie chatbot from the App Store worldwide over "
              "child-safety reports"),
    ("INDIA", "Congress party sues Meta and the government, saying automated removals "
              "block posts and images of Rahul Gandhi"),
    ("NVIDIA", "Nvidia halts AI server shipments to Indonesia, Malaysia, Singapore and "
               "Thailand under new US rules, FT reports; Jakarta says its position is safe"),
    ("INDONESIA", "Prosecutors name nickel firm PT BSJ and beneficial owner AK as "
                  "money-laundering suspects over a Southeast Sulawesi permit"),
    ("SYRIA", "ISIL attack on a security post in Hasakah kills 2 personnel and wounds 5; "
              "all four attackers die (Wednesday)"),
    ("SPACE", "Pakistan's Muhammad Zeeshan Ali becomes the first foreign astronaut to "
              "board China's Tiangong station (Shenzhou-24)"),
    ("SPORT", "Liverpool win 3-0 at Club Brugge (Isak 2, Wirtz 1) to move fifth in the "
              "Champions League"),
]

HERO_HEAD_1 = "HOUTHIS STRIKE SAUDI ARABIA'S"
HERO_HEAD_2A = "BIGGEST "
HERO_HEAD_2B = "REFINERY"
HERO_SUB = ("Houthis claim fires at Ras Tanura; satellite images show thick black smoke "
            "over the 550,000 bpd refinery. Saudi-led coalition confirms four drones "
            "intercepted; Riyadh has not confirmed a refinery hit. Brent jumps 3.5% to $94.6.")
TICKER = ("S&P 500 7,183 \u25bc0.25% \u00b7 NASDAQ 23,586 \u25bc0.62% \u00b7 "
          "NIKKEI 225 57,499 \u25b20.86% \u00b7 FTSE 100 10,574 \u25b11.41% \u00b7 "
          "BRENT $94.7 \u00b7 GOLD $3,584 \u00b7 EUR/USD 1.097 \u00b7 "
          "BTC $60,459 \u25b11.05% \u00b7 ETH $1,693 \u25b10.75%")


def build_poster():
    img = Image.new("RGBA", (W, W), (10, 13, 26, 255))
    d = ImageDraw.Draw(img)

    # --- masthead ---------------------------------------------------------
    f_title = fit_font(d, "THE WORLD IN ONE DAY", SANSB, 96, 40, 1250)
    d.text((40, 20), "THE WORLD IN ONE DAY", font=f_title, fill=INK)
    d.rectangle([40, 112, 78, 122], fill=ACCENT)
    d.line([40, 132, W - 40, 132], fill=INK, width=3)
    # date on its own baseline under the rule, clear of the title
    date = "Thursday 26 November 2026"
    f_date = font(SANSB, 38)
    dw = text_w(d, date, f_date)
    d.text((W - 40 - dw, 142), date, font=f_date, fill=TAGC)

    # --- hero scene (top sky cropped away so the lower bands get room) ------
    scene = build_scene().crop((0, 95, W, SCENE_H))
    hero_y = 184
    img.paste(scene, (0, hero_y))
    d = ImageDraw.Draw(img)
    hero_bottom = hero_y + scene.height
    d.line([0, hero_bottom + 2, W, hero_bottom + 2], fill=ACCENT, width=5)

    # --- hero headline ------------------------------------------------------
    f_h = fit_font(d, HERO_HEAD_1, SANSB, 112, 60, 1968)
    lh = int(f_h.size * 1.10)
    hy = hero_bottom + 14
    d.text((40, hy), HERO_HEAD_1, font=f_h, fill=INK)
    # second line: the last word carries the accent colour
    d.text((40, hy + lh), HERO_HEAD_2A, font=f_h, fill=INK)
    w_pre = text_w(d, HERO_HEAD_2A, f_h)
    d.text((40 + w_pre, hy + lh), HERO_HEAD_2B, font=f_h, fill=ACCENT)
    sub_y = hy + 2 * lh + 8
    f_sub, sub_lines = wrap_fit(d, HERO_SUB, SANS, 34, 26, 1968, 2)
    sub_pitch = int(f_sub.size * 1.18)
    for i, line in enumerate(sub_lines):
        d.text((40, sub_y + i * sub_pitch), line, font=f_sub, fill=MUTED)
    sub_bottom = sub_y + (len(sub_lines) - 1) * sub_pitch + int(f_sub.size * 1.17)

    # --- majors ---------------------------------------------------------------
    # One shared headline font and one shared body font for all four panels,
    # each the largest size at which every text fits its line budget, so all
    # bodies end inside the panel with padding to spare.
    panel_y = sub_bottom + 18
    panel_h, panel_w, gap, mx = 459, 484, 16, 32
    tw = panel_w - 36
    f_mh = uniform_fit(d, [h for _, h, _ in MAJORS], SANSB, 40, 28, tw, 3)
    mh_pitch = int(f_mh.size * 1.13)
    f_ml = uniform_fit(d, [b for _, _, b in MAJORS], SANS, 28, 20, tw, 6)
    ml_pitch = int(f_ml.size * 1.17)
    for i, (motif, head, line) in enumerate(MAJORS):
        px = mx + i * (panel_w + gap)
        d.rectangle([px, panel_y, px + panel_w, panel_y + panel_h], fill=PANEL)
        d.rectangle([px, panel_y, px + panel_w, panel_y + panel_h], outline=PANEL_LINE, width=2)
        motif(img, d, px + 18, panel_y + 20, tw, 140)
        d = ImageDraw.Draw(img)
        tx = px + 18
        hyy = panel_y + 166
        for ln in wrap_lines(d, head, f_mh, tw):
            d.text((tx, hyy), ln, font=f_mh, fill=INK)
            hyy += mh_pitch
        ly = panel_y + 166 + 3 * mh_pitch + 5
        for ln in wrap_lines(d, line, f_ml, tw):
            d.text((tx, ly), ln, font=f_ml, fill=MUTED)
            ly += ml_pitch
    majors_bottom = panel_y + panel_h

    # --- briefs -----------------------------------------------------------------
    # Two columns; each brief is a bold label plus body text wrapped over at
    # most 2 lines (first line shortened by the label's width), so nothing
    # can overprint a neighbouring column or the next brief.
    rule_y = majors_bottom + 12
    d.line([40, rule_y, W - 40, rule_y], fill=PANEL_LINE, width=2)
    d.text((40, rule_y + 6), "THE DAY IN BRIEF", font=font(SANSB, 26), fill=ACCENT)
    b_size = 24
    f_btag = font(CONDB, b_size)
    f_b = font(CONDR, b_size)
    b_pitch = int(b_size * 1.17)
    col_w = 964
    cols = [(40, BRIEFS[:7]), (1044, BRIEFS[7:])]
    for cx, items in cols:
        yy = rule_y + 38
        for tag, rest in items:
            prefix = tag + " \u2014 "
            pw = text_w(d, prefix, f_btag)
            lines = wrap_brief(d, rest, f_b, col_w, col_w - pw)
            d.text((cx, yy), tag, font=f_btag, fill=TAGC)
            d.text((cx + text_w(d, tag, f_btag), yy), " \u2014 ", font=f_btag, fill=MUTED)
            d.text((cx + pw, yy), lines[0], font=f_b, fill=INK)
            for j, ln in enumerate(lines[1:], start=1):
                d.text((cx, yy + j * b_pitch), ln, font=f_b, fill=INK)
            yy += len(lines) * b_pitch + 2

    # --- ticker -------------------------------------------------------------------
    # Scale-to-fit with a low floor and an exact width measurement, centred
    # with a middle anchor: the full string always fits inside the page.
    d.rectangle([0, 1986, W, W], fill=(5, 7, 15, 255))
    d.line([0, 1986, W, 1986], fill=ACCENT, width=3)
    t_size = 30
    while t_size > 12 and text_w(d, TICKER, font(CONDB, t_size)) > 2000:
        t_size -= 1
    f_t = font(CONDB, t_size)
    d.text((W // 2, 1986 + 31), TICKER, font=f_t, fill=INK, anchor="mm")

    return img.convert("RGB")


def save_entry(img):
    small = img.resize((1024, 1024), Image.LANCZOS)
    buf = io.BytesIO()
    small.save(buf, "PNG", optimize=True)
    data = buf.getvalue()
    if len(data) > 1_000_000:
        q = small.convert("P", palette=Image.ADAPTIVE, colors=256)
        buf = io.BytesIO()
        q.save(buf, "PNG", optimize=True)
        data = buf.getvalue()
    if len(data) > 1_000_000:
        q = small.convert("P", palette=Image.ADAPTIVE, colors=128)
        buf = io.BytesIO()
        q.save(buf, "PNG", optimize=True)
        data = buf.getvalue()
    with open(OUT, "wb") as fh:
        fh.write(data)
    return len(data), hashlib.sha256(data).hexdigest()


if __name__ == "__main__":
    poster = build_poster()
    n, digest = save_entry(poster)
    print(f"entry.png: {n} bytes sha256={digest}")
