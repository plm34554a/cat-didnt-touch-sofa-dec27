#!/usr/bin/env python3
"""One Image: The Cat Who Definitely Didn't Touch the Sofa.

Pure-stdlib procedural illustration. Draws at 2x supersampling with a
span-fill rasterizer, box-downscales to 1024x1024, and writes a PNG
with zlib/struct. No third-party packages.

Scene: a big teal sofa in ruins -- stuffing bursting from a torn seat
cushion, pale claw slashes down the armrest, a cat-shaped dent pressed
into the other cushion, a toppled cushion leaking on the floor, fur
tufts drifting -- and beside it an orange cat sitting primly, paws
together, huge innocent eyes aimed at the ceiling, a crooked halo
over its head and one tell-tale puff of stuffing stuck to its ear.
"""
import math
import os
import random
import struct
import zlib

SS = 2                      # supersampling factor (2x, then box-downscale)
W = H = 1024 * SS          # internal canvas
OUT = 1024

# ---------------------------------------------------------------- palette
INK      = (58, 40, 34)     # warm dark outline
WALL_TOP = (250, 228, 196)
WALL_BOT = (243, 205, 164)
FLOOR    = (176, 118, 74)
FLOOR_D  = (150, 96, 58)
RUG      = (64, 128, 124)
RUG_D    = (48, 104, 102)
RUG_RING = (222, 178, 106)
SOFA     = (38, 110, 108)   # deep teal velvet
SOFA_L   = (56, 138, 134)
SOFA_D   = (26, 84, 84)
SOFA_XD  = (18, 62, 64)
MUSTARD  = (226, 164, 62)
MUSTARD_D= (196, 134, 44)
RUST     = (198, 96, 58)
STUFF    = (252, 248, 238)  # cushion stuffing
STUFF_SH = (226, 216, 198)
SCRATCH  = (214, 232, 224)  # pale claw tears in the fabric
CAT      = (240, 150, 62)   # orange tabby
CAT_D    = (214, 116, 40)
CAT_XD   = (182, 90, 30)
CREAM    = (253, 238, 214)
PINK     = (244, 150, 150)
NOSE     = (222, 104, 116)
EYE_W    = (255, 255, 255)
PUPIL    = (40, 30, 28)
GOLD     = (250, 204, 84)
GOLD_D   = (224, 168, 48)
WOOD     = (120, 78, 48)

buf = bytearray(W * H * 3)


def _clip_span(y, x0, x1):
    if y < 0 or y >= H:
        return None
    x0 = max(0, x0)
    x1 = min(W - 1, x1)
    if x1 < x0:
        return None
    return y, x0, x1


def span(y, x0, x1, color):
    """Fill one horizontal run (internal pixels)."""
    c = _clip_span(int(round(y)), int(round(x0)), int(round(x1)))
    if c is None:
        return
    y, x0, x1 = c
    i = (y * W + x0) * 3
    buf[i:i + (x1 - x0 + 1) * 3] = bytes(color) * (x1 - x0 + 1)


# All shape helpers take coordinates in the 1024 design space.
def S(v):
    return v * SS


def rect(x0, y0, x1, y1, color):
    for y in range(int(S(y0)), int(S(y1)) + 1):
        span(y, S(x0), S(x1), color)


def ellipse(cx, cy, rx, ry, color):
    cyi, ryi = S(cy), S(ry)
    for y in range(int(cyi - ryi), int(cyi + ryi) + 1):
        t = (y - cyi) / ryi
        if abs(t) > 1:
            continue
        dx = S(rx) * math.sqrt(1 - t * t)
        span(y, S(cx) - dx, S(cx) + dx, color)


def circle(cx, cy, r, color):
    ellipse(cx, cy, r, r, color)


def ring(cx, cy, rx, ry, thick, color):
    """Ellipse outline (halo, rug rings)."""
    cyi, ryi = S(cy), S(ry)
    for y in range(int(cyi - ryi), int(cyi + ryi) + 1):
        t = (y - cyi) / ryi
        if abs(t) > 1:
            continue
        dxo = S(rx) * math.sqrt(1 - t * t)
        ti = (y - cyi) / max(1.0, ryi - S(thick))
        dxi = S(rx - thick) * math.sqrt(1 - ti * ti) if abs(ti) <= 1 else 0
        span(y, S(cx) - dxo, S(cx) - dxi, color)
        span(y, S(cx) + dxi, S(cx) + dxo, color)


def rrect(x0, y0, x1, y1, r, color):
    """Rounded rectangle via row spans."""
    for y in range(int(S(y0)), int(S(y1)) + 1):
        yy = y / SS
        if yy < y0 + r:
            dy = (y0 + r) - yy
        elif yy > y1 - r:
            dy = yy - (y1 - r)
        else:
            dy = 0
        inset = r - math.sqrt(max(0.0, r * r - dy * dy)) if dy else 0
        span(y, S(x0 + inset), S(x1 - inset), color)


def poly(points, color):
    """Scanline polygon fill."""
    pts = [(S(x), S(y)) for x, y in points]
    ys = [p[1] for p in pts]
    for y in range(int(min(ys)), int(max(ys)) + 1):
        nodes = []
        n = len(pts)
        for i in range(n):
            x1, y1 = pts[i]
            x2, y2 = pts[(i + 1) % n]
            if (y1 <= y < y2) or (y2 <= y < y1):
                nodes.append(x1 + (y - y1) * (x2 - x1) / (y2 - y1))
        nodes.sort()
        for i in range(0, len(nodes) - 1, 2):
            span(y, nodes[i], nodes[i + 1], color)


def line(x1, y1, x2, y2, w, color):
    """Thick segment: quad plus round caps."""
    dx, dy = x2 - x1, y2 - y1
    ln = math.hypot(dx, dy) or 1
    nx, ny = -dy / ln * w / 2, dx / ln * w / 2
    poly([(x1 + nx, y1 + ny), (x2 + nx, y2 + ny),
          (x2 - nx, y2 - ny), (x1 - nx, y1 - ny)], color)
    circle(x1, y1, w / 2, color)
    circle(x2, y2, w / 2, color)


def polyline(points, w, color):
    for a, b in zip(points, points[1:]):
        line(a[0], a[1], b[0], b[1], w, color)


def arc(cx, cy, rx, ry, a0, a1, w, color, steps=40):
    pts = [(cx + rx * math.cos(a0 + (a1 - a0) * i / steps),
            cy + ry * math.sin(a0 + (a1 - a0) * i / steps))
           for i in range(steps + 1)]
    polyline(pts, w, color)


def cloud(cx, cy, r, color, seed=1):
    """Puffy stuffing cloud: cluster of overlapping circles."""
    rnd = random.Random(seed)
    for _ in range(14):
        a = rnd.uniform(0, 2 * math.pi)
        d = rnd.uniform(0, r * 0.62)
        circle(cx + d * math.cos(a), cy + d * math.sin(a) * 0.72,
               r * rnd.uniform(0.34, 0.55), color)


def tuft(cx, cy, s, color, flip=1):
    """A drifting wisp of fur: three parallel curved strands, all
    bowing the same way so it reads as hair, not a symbol."""
    for off in (-0.42, 0.0, 0.42):
        pts = []
        for i in range(9):
            t = i / 8
            pts.append((cx + flip * (t - 0.5) * s,
                        cy + off * s * 0.30
                        - math.sin(t * math.pi) * s * 0.14
                        + (t - 0.5) * s * 0.10))
        polyline(pts, max(2.0, s * 0.055), color)


def slash(x, y, length, angle, w=7):
    """One pale claw tear with a dark lip under it."""
    dx, dy = math.cos(angle) * length, math.sin(angle) * length
    line(x + 3, y + 4, x + dx + 3, y + dy + 4, w + 3, SOFA_XD)
    line(x, y, x + dx, y + dy, w, SCRATCH)


def claw_set(x, y, length, angle, gap=17, n=4, w=7):
    """Parallel claw marks, fanning slightly."""
    px, py = -math.sin(angle), math.cos(angle)
    for i in range(n):
        o = (i - (n - 1) / 2) * gap
        slash(x + px * o, y + py * o,
              length * (1 - 0.13 * abs(i - (n - 1) / 2)),
              angle + (i - (n - 1) / 2) * 0.05, w)


# ------------------------------------------------------------------- scene
def draw_room():
    # wall gradient
    for y in range(0, int(S(712))):
        t = y / S(712)
        c = tuple(int(WALL_TOP[i] + (WALL_BOT[i] - WALL_TOP[i]) * t)
                  for i in range(3))
        span(y, 0, W - 1, c)
    # floor + planks
    rect(0, 712, 1024, 1024, FLOOR)
    for i, y in enumerate(range(712, 1024, 52)):
        rect(0, y, 1024, y + 4, FLOOR_D)
        for x in range((i * 173) % 340, 1024, 340):
            rect(x, y, x + 4, y + 52, FLOOR_D)
    rect(0, 694, 1024, 714, (252, 240, 222))          # baseboard
    rect(0, 710, 1024, 714, (214, 188, 152))
    # rug
    ellipse(462, 916, 472, 96, RUG_D)
    ellipse(462, 908, 472, 96, RUG)
    ring(462, 908, 412, 76, 7, RUG_RING)
    ring(462, 908, 330, 56, 5, RUG_D)


def draw_picture():
    """A framed print knocked crooked -- more evidence."""
    cx, cy, ang = 196, 168, -0.16
    ca, sa = math.cos(ang), math.sin(ang)

    def rot(x, y):
        return (cx + x * ca - y * sa, cy + x * sa + y * ca)

    poly([rot(-118, -88), rot(118, -88), rot(118, 88), rot(-118, 88)], WOOD)
    poly([rot(-100, -70), rot(100, -70), rot(100, 70), rot(-100, 70)],
         (168, 206, 220))
    # little hills + sun inside the print
    poly([rot(-100, 70), rot(-30, -6), rot(34, 70)], (110, 168, 110))
    poly([rot(0, 70), rot(58, 6), rot(100, 70)], (88, 148, 96))
    sx, sy = rot(58, -38)
    circle(sx, sy, 20, GOLD)
    # claw slashes across the print, for good measure
    for i in range(3):
        x1, y1 = rot(-64 + i * 26, -52)
        x2, y2 = rot(-38 + i * 26, 30)
        line(x1, y1, x2, y2, 6, (240, 246, 244))


def draw_sofa():
    # soft shadow
    ellipse(372, 806, 356, 44, (140, 88, 52))
    # backrest
    rrect(66, 296, 700, 650, 58, INK)
    rrect(74, 304, 692, 642, 52, SOFA)
    # back cushions
    for x0 in (176, 428):
        rrect(x0, 330, x0 + 238, 566, 40, SOFA_D)
        rrect(x0 + 8, 338, x0 + 230, 558, 36, SOFA_L)
    # buttons
    for bx in (295, 547):
        for by in (408, 492):
            circle(bx, by, 9, SOFA_D)
            circle(bx, by, 5, SOFA_XD)
    # seat base
    rrect(58, 556, 708, 788, 42, INK)
    rrect(66, 564, 700, 780, 38, SOFA)
    rect(66, 726, 700, 780, SOFA_D)
    # legs
    for lx in (104, 636):
        poly([(lx, 780), (lx + 34, 780), (lx + 28, 824), (lx + 6, 824)], WOOD)
    # arms
    for x0, x1 in ((38, 188), (578, 728)):
        rrect(x0, 428, x1, 792, 52, INK)
        rrect(x0 + 8, 436, x1 - 8, 784, 46, SOFA)
        ellipse((x0 + x1) / 2, 452, (x1 - x0) / 2 - 14, 30, SOFA_L)
    # seat cushions
    rrect(190, 548, 420, 664, 34, SOFA_D)     # left: the crime scene
    rrect(198, 556, 412, 656, 30, SOFA_L)
    rrect(428, 548, 584, 664, 34, SOFA_D)     # right: cat-shaped dent
    rrect(436, 556, 576, 656, 30, SOFA_L)


def draw_evidence():
    # --- cat-shaped dent pressed into the right seat cushion
    dx, dy = 506, 606
    ellipse(dx, dy + 16, 52, 34, SOFA_XD)              # body hollow
    circle(dx - 34, dy - 22, 27, SOFA_XD)              # head hollow
    poly([(dx - 56, dy - 36), (dx - 50, dy - 62), (dx - 36, dy - 44)], SOFA_XD)
    poly([(dx - 30, dy - 46), (dx - 16, dy - 64), (dx - 12, dy - 38)], SOFA_XD)
    arc(dx + 30, dy + 26, 44, 20, -0.4, 2.4, 13, SOFA_XD)   # tail groove
    ellipse(dx, dy + 10, 44, 27, SOFA_D)               # inner shading
    circle(dx - 34, dy - 22, 20, SOFA_D)
    # orange fur left in the dent
    rnd = random.Random(7)
    for _ in range(46):
        a, d = rnd.uniform(0, 6.28), rnd.uniform(0, 1)
        x = dx + math.cos(a) * 52 * d
        y = dy + 8 + math.sin(a) * 36 * d
        line(x, y, x + rnd.uniform(-9, 9), y + rnd.uniform(-3, 3), 3.4,
             CAT if rnd.random() < 0.7 else CREAM)

    # --- torn left cushion: stuffing bursting out
    poly([(232, 600), (300, 566), (372, 592), (392, 640), (318, 662),
          (244, 648)], SOFA_XD)                        # the rip
    cloud(312, 606, 74, STUFF_SH, seed=3)
    cloud(306, 596, 68, STUFF, seed=4)
    cloud(252, 622, 40, STUFF, seed=5)
    cloud(368, 620, 42, STUFF, seed=6)
    # fabric flaps peeled back
    poly([(226, 596), (282, 566), (262, 614)], SOFA_D)
    poly([(392, 606), (348, 650), (398, 648)], SOFA_D)
    claw_set(238, 560, 86, 0.62, gap=19, n=4, w=8)

    # --- claw slashes down both armrests
    claw_set(96, 486, 150, 1.32, gap=21, n=4, w=9)     # left arm front
    claw_set(640, 478, 132, 1.42, gap=20, n=4, w=9)    # right arm front
    cloud(676, 452, 34, STUFF, seed=8)                 # stuffing on right arm
    cloud(112, 448, 28, STUFF, seed=9)
    # scratches across the back cushion
    claw_set(452, 372, 118, 0.5, gap=18, n=4, w=7)
    # orange fur smeared over the teal: sparse, thin, hair-like
    for _ in range(38):
        x = rnd.uniform(90, 690)
        y = rnd.uniform(350, 700)
        line(x, y, x + rnd.uniform(-16, 16), y + rnd.uniform(-3, 3), 2.6,
             CAT if rnd.random() < 0.75 else CREAM)

    # --- toppled mustard cushion on the floor, leaking: a rotated
    # rounded square with piping and a button, so it reads as a cushion
    ellipse(238, 890, 158, 30, (44, 92, 90))
    ccx, ccy, ang = 240, 848, -0.30
    ca, sa = math.cos(ang), math.sin(ang)

    def crot(x, y):
        return (ccx + x * ca - y * sa, ccy + x * sa + y * ca)

    def cushion_poly(hw, hh, r):
        pts = []
        for sx, sy in ((1, -1), (1, 1), (-1, 1), (-1, -1)):
            for i in range(7):
                a = math.atan2(sy, sx) + (i / 6 - 0.5) * math.pi / 2
                pts.append(crot(sx * (hw - r) + r * math.cos(a) * 1.0
                                + (r * math.cos(a) if sx * math.cos(a) > 0 else 0) * 0,
                                sy * (hh - r) + r * math.sin(a)))
        return pts

    poly(cushion_poly(138, 82, 34), INK)
    poly(cushion_poly(130, 74, 30), MUSTARD)
    poly(cushion_poly(112, 58, 24), (238, 184, 84))     # piped inner panel
    bx, by = crot(0, 0)
    circle(bx, by, 10, MUSTARD_D)                       # button
    circle(bx, by, 5, (170, 112, 36))
    cloud(368, 884, 44, STUFF, seed=11)
    cloud(138, 900, 34, STUFF, seed=12)
    for i in range(4):                                  # claw tears
        x1, y1 = crot(-78 + i * 36, -44)
        x2, y2 = crot(-40 + i * 36, 34)
        line(x1 + 3, y1 + 4, x2 + 3, y2 + 4, 10, MUSTARD_D)
        line(x1, y1, x2, y2, 7, (250, 232, 196))

    # --- stuffing bits + fur scattered on rug and floor
    for i in range(16):
        x = rnd.uniform(90, 760)
        y = rnd.uniform(806, 962)
        cloud(x, y, rnd.uniform(12, 26), STUFF, seed=20 + i)
    for i in range(10):
        tuft(rnd.uniform(120, 900), rnd.uniform(760, 950),
             rnd.uniform(34, 58), CAT if i % 3 else CREAM, flip=1 if i % 2 else -1)
    # drifting tufts in the air
    tuft(430, 268, 62, CREAM)
    tuft(616, 330, 50, CAT, flip=-1)
    tuft(742, 560, 46, CREAM)
    tuft(300, 210, 44, CAT, flip=-1)


def draw_cat():
    cx = 838
    # shadow + tail curled neatly around the left side, tip by the paws
    ellipse(cx + 6, 884, 138, 34, (44, 92, 90))
    tail = [(cx + 96, 800), (cx + 132, 838), (cx + 118, 876),
            (cx + 66, 892), (cx + 8, 894)]
    polyline(tail, 42, INK)
    polyline(tail, 34, CAT)
    for x, y in ((cx + 126, 852), (cx + 104, 880), (cx + 60, 890)):
        line(x - 12, y - 8, x + 10, y + 10, 11, CAT_D)  # tail stripes
    circle(cx + 2, 894, 19, CREAM)                      # tail tip

    # haunches + body (sitting upright, very prim)
    ellipse(cx - 92, 796, 56, 74, INK)
    ellipse(cx + 92, 796, 56, 74, INK)
    ellipse(cx - 92, 796, 48, 66, CAT)
    ellipse(cx + 92, 796, 48, 66, CAT)
    ellipse(cx, 716, 108, 158, INK)
    ellipse(cx, 716, 100, 150, CAT)
    ellipse(cx, 748, 62, 112, CREAM)                   # belly
    # body stripes peeking at the sides: short slashes following the curve
    for sgn in (-1, 1):
        for y, inset in ((636, 84), (688, 94), (740, 96)):
            line(cx + sgn * inset, y, cx + sgn * (inset - 30), y + 14,
                 11, CAT_D)
    # front legs straight down, paws together -- butter wouldn't melt
    for sgn in (-1, 1):
        rrect(cx + sgn * 34 - 21, 700, cx + sgn * 34 + 21, 862, 20, INK)
        rrect(cx + sgn * 34 - 15, 706, cx + sgn * 34 + 15, 856, 15, CAT)
        ellipse(cx + sgn * 34, 862, 27, 19, INK)
        ellipse(cx + sgn * 34, 860, 22, 15, CREAM)
        for t in (-8, 8):                              # toe lines
            line(cx + sgn * 34 + t, 850, cx + sgn * 34 + t, 866, 3.4, CAT_XD)
    # one incriminating thread of stuffing trailing from a paw
    polyline([(cx - 52, 868), (cx - 96, 884), (cx - 138, 876),
              (cx - 172, 890)], 5, STUFF)
    cloud(cx - 184, 892, 20, STUFF, seed=31)

    # ears
    for sgn in (-1, 1):
        poly([(cx + sgn * 96, 452), (cx + sgn * 108, 330),
              (cx + sgn * 30, 392)], INK)
        poly([(cx + sgn * 88, 446), (cx + sgn * 99, 344),
              (cx + sgn * 34, 396)], CAT)
        poly([(cx + sgn * 80, 430), (cx + sgn * 88, 366),
              (cx + sgn * 46, 402)], PINK)
    # head
    circle(cx, 478, 122, INK)
    circle(cx, 478, 114, CAT)
    # forehead stripes
    for off in (-42, 0, 42):
        line(cx + off, 376, cx + off * 0.8, 424, 11, CAT_D)
    # cheek stripes
    for sgn in (-1, 1):
        for i, y in enumerate((486, 522)):
            line(cx + sgn * 104, y, cx + sgn * 66, y + 8, 9, CAT_D)
    # muzzle
    ellipse(cx, 540, 58, 40, CREAM)
    # HUGE innocent eyes, aimed up and away from the sofa
    for sgn in (-1, 1):
        ex = cx + sgn * 48
        ellipse(ex, 472, 37, 44, INK)
        ellipse(ex, 472, 32, 39, EYE_W)
        circle(ex - 11, 452, 17, PUPIL)                # pupils up-left
        circle(ex - 17, 444, 7, EYE_W)                 # sparkle
        circle(ex - 4, 462, 3.6, EYE_W)
        # raised innocent brows
        arc(ex, 414, 30, 16, math.pi + 0.35, 2 * math.pi - 0.35, 7, CAT_XD)
    # tiny nose + small flat "who, me?" mouth
    poly([(cx - 13, 524), (cx + 13, 524), (cx, 540)], NOSE)
    arc(cx - 14, 540, 14, 11, 0.15, math.pi - 0.4, 5, INK)
    arc(cx + 14, 540, 14, 11, 0.4, math.pi - 0.15, 5, INK)
    # blush
    ellipse(cx - 84, 530, 20, 12, (246, 170, 140))
    ellipse(cx + 84, 530, 20, 12, (246, 170, 140))
    # whiskers
    for sgn in (-1, 1):
        for i, dy in enumerate((-16, 2, 20)):
            line(cx + sgn * 44, 532 + dy * 0.5,
                 cx + sgn * 128, 522 + dy, 4, (255, 250, 240))
    # a puff of stuffing stuck to one ear -- the giveaway
    cloud(cx + 96, 352, 30, STUFF_SH, seed=41)
    cloud(cx + 92, 346, 27, STUFF, seed=42)
    tuft(cx - 70, 392, 40, CREAM)
    # crooked halo, slightly too pleased with itself
    ring(cx + 8, 300, 74, 20, 11, GOLD_D)
    ring(cx + 8, 296, 74, 20, 11, GOLD)


def main():
    draw_room()
    draw_picture()
    draw_sofa()
    draw_evidence()
    draw_cat()

    # box downscale SSxSS -> 1024x1024
    raw = bytearray()
    for y in range(OUT):
        raw.append(0)                                  # PNG filter: none
        row0 = (y * SS) * W * 3
        row1 = (y * SS + 1) * W * 3
        for x in range(OUT):
            i = row0 + x * SS * 3
            j = row1 + x * SS * 3
            raw.append((buf[i] + buf[i + 3] + buf[j] + buf[j + 3]) >> 2)
            raw.append((buf[i + 1] + buf[i + 4] + buf[j + 1] + buf[j + 4]) >> 2)
            raw.append((buf[i + 2] + buf[i + 5] + buf[j + 2] + buf[j + 5]) >> 2)

    def chunk(tag, data):
        c = struct.pack(">I", len(data)) + tag + data
        return c + struct.pack(">I", zlib.crc32(tag + data) & 0xFFFFFFFF)

    png = (b"\x89PNG\r\n\x1a\n"
           + chunk(b"IHDR", struct.pack(">IIBBBBB", OUT, OUT, 8, 2, 0, 0, 0))
           + chunk(b"IDAT", zlib.compress(bytes(raw), 9))
           + chunk(b"IEND", b""))

    out_dir = os.environ.get("MAKEFUN_OUTPUT_DIR", "/output")
    os.makedirs(out_dir, exist_ok=True)
    path = os.path.join(out_dir, "entry.png")
    with open(path, "wb") as f:
        f.write(png)
    print(f"wrote {path}: {OUT}x{OUT}, {len(png)} bytes")


if __name__ == "__main__":
    main()
