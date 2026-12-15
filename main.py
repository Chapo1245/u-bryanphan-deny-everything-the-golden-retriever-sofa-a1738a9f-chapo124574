#!/usr/bin/env python3
"""Deny Everything: a golden retriever, an exploded sofa cushion, total calm.

Stdlib-only editorial cartoon renderer. Draws at 2x and box-downscales to
1024x1024, then writes a PNG with a hand-rolled encoder (zlib + struct).
Three expression variants share the scene; DENY_VARIANT picks one locally,
the shipped default is the self-graded winner.
"""
import math
import os
import struct
import zlib

S = 2                      # supersample factor
W = H = 1024 * S
VARIANT = int(os.environ.get("DENY_VARIANT", "1"))

INK = (43, 26, 18)
WALL = (191, 227, 221)
WALL_D = (164, 210, 203)
FLOOR = (222, 184, 135)
FLOOR_D = (203, 164, 112)
SOFA = (23, 107, 107)
SOFA_D = (16, 82, 84)
SOFA_L = (38, 134, 130)
CUSHION = (228, 87, 61)
CUSHION_D = (196, 66, 44)
FLUFF = (255, 253, 248)
FLUFF_SH = (214, 226, 230)
FLUFF_OL = (122, 148, 156)
GOLD = (232, 163, 61)
GOLD_D = (201, 122, 36)
GOLD_L = (246, 192, 102)
CREAM = (251, 227, 176)
NOSE = (35, 24, 22)
PINK = (240, 138, 138)
WHITE = (255, 255, 255)


class Canvas:
    def __init__(self):
        self.px = bytearray(W * H * 3)

    def span(self, y, x0, x1, color):
        if y < 0 or y >= H:
            return
        x0 = max(0, int(x0)); x1 = min(W - 1, int(x1))
        if x1 < x0:
            return
        i = (y * W + x0) * 3
        self.px[i:i + (x1 - x0 + 1) * 3] = bytes(color) * (x1 - x0 + 1)

    def rect(self, x, y, w, h, color):
        for yy in range(int(y * S), int((y + h) * S)):
            self.span(yy, x * S, (x + w) * S - 1, color)

    def ellipse(self, cx, cy, rx, ry, color, rot=0.0):
        cx, cy, rx, ry = cx * S, cy * S, rx * S, ry * S
        if rot == 0.0:
            for yy in range(int(cy - ry), int(cy + ry) + 1):
                t = (yy - cy) / ry
                if abs(t) > 1:
                    continue
                dx = rx * math.sqrt(1 - t * t)
                self.span(yy, cx - dx, cx + dx, color)
            return
        ca, sa = math.cos(rot), math.sin(rot)
        ext = math.sqrt((rx * ca) ** 2 + (ry * sa) ** 2)
        exty = math.sqrt((rx * sa) ** 2 + (ry * ca) ** 2)
        for yy in range(int(cy - exty), int(cy + exty) + 1):
            run = None
            for xx in range(int(cx - ext), int(cx + ext) + 1):
                dx, dy = xx - cx, yy - cy
                u = (dx * ca + dy * sa) / rx
                v = (-dx * sa + dy * ca) / ry
                inside = u * u + v * v <= 1.0
                if inside and run is None:
                    run = xx
                elif not inside and run is not None:
                    self.span(yy, run, xx - 1, color)
                    run = None
            if run is not None:
                self.span(yy, run, int(cx + ext), color)

    def poly(self, pts, color):
        pts = [(x * S, y * S) for x, y in pts]
        ys = [p[1] for p in pts]
        for yy in range(int(min(ys)), int(max(ys)) + 1):
            xs = []
            n = len(pts)
            for i in range(n):
                x1, y1 = pts[i]
                x2, y2 = pts[(i + 1) % n]
                if (y1 <= yy < y2) or (y2 <= yy < y1):
                    xs.append(x1 + (yy - y1) * (x2 - x1) / (y2 - y1))
            xs.sort()
            for i in range(0, len(xs) - 1, 2):
                self.span(yy, xs[i], xs[i + 1], color)

    def disc(self, cx, cy, r, color):
        self.ellipse(cx, cy, r, r, color)

    def capsule(self, p1, p2, r, color):
        x1, y1 = p1; x2, y2 = p2
        dist = math.hypot(x2 - x1, y2 - y1)
        steps = max(1, int(dist / max(2.0, r * 0.35)))
        for i in range(steps + 1):
            t = i / steps
            self.disc(x1 + (x2 - x1) * t, y1 + (y2 - y1) * t, r, color)

    def bezier(self, p0, p1, p2, p3, r0, r1, color):
        steps = 90
        for i in range(steps + 1):
            t = i / steps
            mt = 1 - t
            x = mt**3 * p0[0] + 3 * mt * mt * t * p1[0] + 3 * mt * t * t * p2[0] + t**3 * p3[0]
            y = mt**3 * p0[1] + 3 * mt * mt * t * p1[1] + 3 * mt * t * t * p2[1] + t**3 * p3[1]
            self.disc(x, y, r0 + (r1 - r0) * t, color)

    def arc(self, cx, cy, rx, ry, a0, a1, r, color):
        steps = max(8, int(abs(a1 - a0) * max(rx, ry) / 4))
        prev = None
        for i in range(steps + 1):
            a = a0 + (a1 - a0) * i / steps
            p = (cx + rx * math.cos(a), cy + ry * math.sin(a))
            if prev:
                self.capsule(prev, p, r, color)
            prev = p

    def outline_poly(self, pts, r=4.5, color=INK):
        n = len(pts)
        for i in range(n):
            self.capsule(pts[i], pts[(i + 1) % n], r, color)

    def shape(self, pts, color, r=4.5):
        self.poly(pts, color)
        self.outline_poly(pts, r)

    def blob(self, cx, cy, rx, ry, color, rot=0.0, ol=5.0):
        self.ellipse(cx, cy, rx + ol, ry + ol, INK, rot)
        self.ellipse(cx, cy, rx, ry, color, rot)

    def rrect(self, x, y, w, h, rad, color, ol=5.0):
        if ol:
            self.rrect(x - ol, y - ol, w + 2 * ol, h + 2 * ol, rad + ol, INK, 0)
        self.rect(x + rad, y, w - 2 * rad, h, color)
        self.rect(x, y + rad, w, h - 2 * rad, color)
        for cx, cy in ((x + rad, y + rad), (x + w - rad, y + rad),
                       (x + rad, y + h - rad), (x + w - rad, y + h - rad)):
            self.disc(cx, cy, rad, color)


def fluff(cv, cx, cy, scale=1.0, seed=0):
    """A scalloped puff of cushion stuffing."""
    lobes = [(-46, 8, 34), (-18, -16, 40), (16, -20, 44), (48, 4, 36),
             (22, 20, 38), (-22, 22, 36), (0, 2, 46)]
    rot = seed * 0.7
    pts = []
    for lx, ly, lr in lobes:
        ca, sa = math.cos(rot), math.sin(rot)
        pts.append((cx + (lx * ca - ly * sa) * scale,
                    cy + (lx * sa + ly * ca) * scale, lr * scale))
    for x, y, r in pts:
        cv.disc(x, y + 5 * scale, r + 3.5 * scale, FLUFF_OL)
    for x, y, r in pts:
        cv.disc(x, y, r, FLUFF)
    for x, y, r in pts[1:4]:
        cv.arc(x, y, r * 0.55, r * 0.4, math.pi * 1.05, math.pi * 1.75,
               2.2 * scale, FLUFF_SH)


# Tiny stroke font for the denial bubble (unit box, y down).
GLYPHS = {
    "N": [[(0, 1), (0, 0), (1, 1), (1, 0)]],
    "E": [[(1, 0), (0, 0), (0, 1), (1, 1)], [(0, 0.5), (0.8, 0.5)]],
    "V": [[(0, 0), (0.5, 1), (1, 0)]],
    "R": [[(0, 1), (0, 0), (0.75, 0), (0.95, 0.22), (0.75, 0.5), (0, 0.5)],
          [(0.45, 0.5), (1, 1)]],
    "S": [[(0.95, 0.15), (0.6, 0), (0.2, 0.08), (0.08, 0.32), (0.4, 0.5),
           (0.85, 0.6), (0.95, 0.85), (0.55, 1), (0.05, 0.88)]],
    "I": [[(0.5, 0), (0.5, 1)], [(0.15, 0), (0.85, 0)], [(0.15, 1), (0.85, 1)]],
    "T": [[(0, 0), (1, 0)], [(0.5, 0), (0.5, 1)]],
    ".": [[(0.5, 0.95), (0.52, 0.95)]],
    " ": [],
}


def draw_text(cv, text, cx, cy, size, color=INK):
    adv = size * 0.78
    x = cx - adv * len(text) / 2
    for ch in text:
        for stroke in GLYPHS.get(ch, []):
            pts = [(x + gx * size * 0.62, cy - size / 2 + gy * size)
                   for gx, gy in stroke]
            for a, b in zip(pts, pts[1:]):
                cv.capsule(a, b, size * 0.085, color)
        x += adv


def room(cv):
    cv.rect(0, 0, 1024, 1024, WALL)
    for x in range(64, 1024, 128):                     # wallpaper stripes
        cv.rect(x, 0, 34, 800, WALL_D)
    cv.rect(0, 800, 1024, 224, FLOOR)
    cv.rect(0, 800, 1024, 14, FLOOR_D)
    for x in range(-200, 1200, 190):                   # floor boards
        cv.capsule((x, 1024), (x + 90, 814), 3, FLOOR_D)
    # crooked picture frame, knocked askew by the blast
    frame = [(96, 84), (300, 58), (318, 212), (112, 240)]
    cv.shape(frame, (250, 244, 224), 6)
    inner = [(122, 106), (282, 86), (296, 196), (134, 218)]
    cv.poly(inner, (150, 198, 214))
    cv.disc(238, 128, 26, (250, 205, 84))              # sun in the picture
    cv.poly([(134, 218), (200, 150), (252, 196), (296, 160), (296, 196)],
            (96, 160, 110))
    # rug
    cv.ellipse(512, 946, 430, 66, (196, 84, 70))
    cv.ellipse(512, 946, 386, 52, (214, 110, 88))
    cv.ellipse(512, 946, 330, 40, (196, 84, 70))


def sofa(cv):
    # backrest
    cv.rrect(118, 318, 788, 330, 64, SOFA)
    cv.rrect(150, 348, 724, 270, 48, SOFA_L, 0)
    for x in (300, 512, 724):                          # back seams
        cv.capsule((x, 356), (x, 612), 3.5, SOFA_D)
    # side cushions still intact
    cv.rrect(150, 586, 238, 128, 34, CUSHION)
    cv.rrect(636, 586, 238, 128, 34, CUSHION)
    cv.capsule((176, 650), (362, 650), 3.5, CUSHION_D)
    cv.capsule((662, 650), (848, 650), 3.5, CUSHION_D)
    # seat base + arms
    cv.rrect(104, 690, 816, 128, 40, SOFA)
    cv.rrect(64, 508, 132, 316, 52, SOFA)
    cv.rrect(828, 508, 132, 316, 52, SOFA)
    cv.ellipse(130, 540, 58, 40, SOFA_L)
    cv.ellipse(894, 540, 58, 40, SOFA_L)
    for x in (170, 854):                               # feet
        cv.rect(x - 16, 812, 32, 40, INK)
    # the burst centre cushion: two torn flaps peeling apart
    left = [(392, 596), (486, 620), (452, 668), (498, 700), (430, 724),
            (388, 700)]
    right = [(632, 596), (540, 622), (576, 666), (530, 702), (598, 726),
             (638, 698)]
    cv.shape(left, CUSHION)
    cv.shape(right, CUSHION)
    cv.poly([(392, 596), (486, 620), (452, 668), (410, 640)], CUSHION_D)
    cv.poly([(632, 596), (540, 622), (576, 666), (618, 638)], CUSHION_D)
    # stitching sprung loose along the torn seams
    for i in range(6):
        t = i / 5
        cv.capsule((486 - 34 * t, 622 + 46 * t), (500 - 30 * t, 634 + 46 * t),
                   3, WHITE)
        cv.capsule((540 + 36 * t, 624 + 42 * t), (526 + 32 * t, 636 + 42 * t),
                   3, WHITE)
    # big jagged cushion shells flopped open either side of the dog,
    # stuffing spilling out of the rips -- the crime scene, unmissable
    shell_l = [(398, 578), (300, 596), (338, 640), (268, 656), (322, 706),
               (262, 736), (372, 748), (410, 676)]
    shell_r = [(626, 578), (724, 596), (686, 640), (756, 656), (702, 706),
               (762, 736), (652, 748), (614, 676)]
    cv.shape(shell_l, CUSHION)
    cv.shape(shell_r, CUSHION)
    cv.poly([(398, 578), (300, 596), (338, 640), (392, 636)], CUSHION_D)
    cv.poly([(626, 578), (724, 596), (686, 640), (632, 636)], CUSHION_D)
    for i in range(5):                                 # sprung stitches
        t = i / 4
        cv.capsule((330 - 40 * t, 612 + 96 * t), (346 - 38 * t, 624 + 96 * t),
                   3.5, WHITE)
        cv.capsule((694 + 40 * t, 612 + 96 * t), (678 + 38 * t, 624 + 96 * t),
                   3.5, WHITE)


def drifts(cv, big=False):
    # stuffing everywhere: seat, arms, floor, mid-air
    fluff(cv, 300, 700, 1.15, 1)
    fluff(cv, 724, 706, 1.2, 2)
    fluff(cv, 140, 500, 0.8, 3)
    fluff(cv, 892, 492, 0.85, 4)
    fluff(cv, 196, 884, 1.25, 5)
    fluff(cv, 838, 896, 1.35, 6)
    fluff(cv, 512, 928, 1.0, 0)
    fluff(cv, 96, 742, 0.9, 2)
    fluff(cv, 936, 756, 0.95, 1)
    if big:                                            # throne mound
        fluff(cv, 400, 790, 1.7, 3)
        fluff(cv, 630, 796, 1.75, 5)
        fluff(cv, 512, 826, 1.9, 1)
    # airborne puffs with motion ticks
    for x, y, sc, sd in ((238, 330, 0.62, 1), (806, 300, 0.7, 2),
                         (880, 150, 0.55, 3), (150, 330, 0.5, 4),
                         (700, 168, 0.5, 0)):
        fluff(cv, x, y, sc, sd)
        cv.arc(x - 66 * sc, y + 30 * sc, 34 * sc, 20 * sc,
               math.pi * 0.9, math.pi * 1.5, 3.5, FLUFF_OL)


def dog(cv, variant):
    cx = 512
    # tail thumping happily off the right haunch
    cv.bezier((640, 760), (790, 780), (830, 660), (884, 700), 32, 24, INK)
    cv.bezier((640, 760), (790, 780), (830, 660), (884, 700), 25, 17, GOLD)
    cv.ellipse(872, 696, 30, 19, GOLD_L, 0.5)          # feathered tail tip
    # haunches + seated body, chest puffed with pride
    cv.blob(cx - 148, 736, 104, 96, GOLD, 0.35)
    cv.blob(cx + 148, 736, 104, 96, GOLD, -0.35)
    body = [(cx - 128, 470), (cx + 128, 470), (cx + 168, 700),
            (cx + 120, 806), (cx - 120, 806), (cx - 168, 700)]
    cv.shape(body, GOLD, 5.5)
    chest = [(cx - 66, 492), (cx - 30, 478), (cx + 30, 478), (cx + 66, 492),
             (cx + 94, 640), (cx + 88, 730), (cx + 40, 792),
             (cx - 40, 792), (cx - 88, 730), (cx - 94, 640)]
    cv.poly(chest, CREAM)
    for dx in (-52, 0, 52):                            # neck ruff scallops
        cv.disc(cx + dx, 496, 30, CREAM)
    for i in range(5):                                 # chest feathering
        y = 560 + i * 46
        cv.arc(cx, y, 58 - i * 4, 26, math.pi * 0.15, math.pi * 0.85,
               3.5, GOLD_L)
    # hind paws peeking out
    cv.blob(cx - 196, 818, 62, 30, GOLD_L, 0.15)
    cv.blob(cx + 196, 818, 62, 30, GOLD_L, -0.15)
    for sx in (-1, 1):
        for t in (-22, 0, 22):
            cv.capsule((cx + sx * 196 + t, 800), (cx + sx * 196 + t, 820),
                       3, GOLD_D)
    # front legs
    if variant == 1:
        # left leg straight, right paw planted on the torn cushion trophy
        cv.capsule((cx - 78, 640), (cx - 88, 796), 40, INK)
        cv.capsule((cx - 78, 640), (cx - 88, 796), 33, GOLD)
        cv.blob(cx - 90, 812, 52, 28, GOLD_L)
        cv.capsule((cx + 80, 640), (cx + 196, 772), 40, INK)
        cv.capsule((cx + 80, 640), (cx + 196, 772), 33, GOLD)
    elif variant == 3:
        cv.capsule((cx - 78, 640), (cx - 88, 796), 40, INK)
        cv.capsule((cx - 78, 640), (cx - 88, 796), 33, GOLD)
        cv.blob(cx - 90, 812, 52, 28, GOLD_L)
        # raised dismissive wave: "talk to the paw"
        cv.capsule((cx + 84, 620), (cx + 214, 486), 40, INK)
        cv.capsule((cx + 84, 620), (cx + 214, 486), 33, GOLD)
        cv.blob(cx + 232, 462, 46, 52, GOLD_L, -0.3)
        for t in (-26, 0, 26):
            cv.capsule((cx + 232 + t, 424), (cx + 232 + t, 452), 3.5, GOLD_D)
        cv.disc(cx + 232, 470, 15, PINK)               # paw pad
    else:
        for sx in (-1, 1):                             # both paws neat
            cv.capsule((cx + sx * 78, 640), (cx + sx * 88, 796), 40, INK)
            cv.capsule((cx + sx * 78, 640), (cx + sx * 88, 796), 33, GOLD)
            cv.blob(cx + sx * 90, 812, 52, 28, GOLD_L)
    for t in (-20, 0, 20):
        cv.capsule((cx - 90 + t, 796), (cx - 90 + t, 816), 3, GOLD_D)

    # ---- head ----
    hx, hy = cx, 356
    if variant == 2:
        hx -= 16                                       # turned away
    # floppy retriever ears
    cv.blob(hx - 148, hy + 66, 56, 118, GOLD_D, 0.22)
    cv.blob(hx + 148, hy + 66, 56, 118, GOLD_D, -0.22)
    cv.ellipse(hx - 148, hy + 84, 34, 88, GOLD, 0.22)
    cv.ellipse(hx + 148, hy + 84, 34, 88, GOLD, -0.22)
    cv.blob(hx, hy, 152, 138, GOLD, 0, 6)
    cv.ellipse(hx, hy - 66, 104, 62, GOLD_L)           # forehead sheen
    # muzzle
    mx = hx + (-26 if variant == 2 else 0)
    cv.blob(mx, hy + 78, 88, 62, CREAM, 0, 5)
    cv.ellipse(mx, hy + 44, 46, 32, NOSE)              # nose
    cv.ellipse(mx - 14, hy + 34, 15, 9, (110, 96, 92))
    cv.capsule((mx, hy + 72), (mx, hy + 96), 4.5, INK)
    if variant == 1:
        # smug asymmetric smirk, one corner curled up
        cv.arc(mx - 8, hy + 88, 44, 26, math.pi * 0.12, math.pi * 0.72,
               5.5, INK)
        cv.capsule((mx + 34, hy + 102), (mx + 52, hy + 88), 5.5, INK)
        cv.disc(mx + 54, hy + 86, 6, INK)
    elif variant == 2:
        cv.ellipse(mx, hy + 108, 17, 20, INK)          # whistling "o"
        cv.ellipse(mx, hy + 108, 9, 12, (120, 60, 60))
    else:
        cv.arc(mx, hy + 84, 40, 24, math.pi * 0.18, math.pi * 0.82, 5.5, INK)
    # cheeks
    cv.ellipse(hx - 104, hy + 66, 30, 18, PINK)
    cv.ellipse(hx + 104, hy + 66, 30, 18, PINK)
    # eyes + brows: the denial lives here
    for sx in (-1, 1):
        ex = hx + sx * 66
        if variant == 3:
            # eyes serenely shut, chin high
            cv.arc(ex, hy - 6, 30, 20, math.pi * 0.08, math.pi * 0.92,
                   6.5, INK)
            cv.arc(ex, hy - 52, 34, 16, math.pi * 1.1, math.pi * 1.9,
                   6, GOLD_D)
        else:
            cv.blob(ex, hy - 14, 30, 34, WHITE, 0, 4.5)
            look = 15 if variant == 1 else -17         # side-eye / away
            cv.disc(ex + look, hy - 18, 13.5, INK)
            cv.disc(ex + look + 4, hy - 24, 4.5, WHITE)
            # raised innocent brows
            cv.arc(ex, hy - 58, 36, 18, math.pi * 1.08, math.pi * 1.92,
                   7, GOLD_D)
    # fluff crown: the evidence, worn as a hat
    fluff(cv, hx - 38, hy - 148, 0.78, 1)
    fluff(cv, hx + 52, hy - 138, 0.62, 3)
    if variant == 2:
        fluff(cv, mx + 30, hy + 30, 0.42, 2)           # fluff on the nose
    else:
        fluff(cv, hx - 118, hy - 96, 0.4, 5)
        fluff(cv, mx - 58, hy + 104, 0.34, 3)          # tuft in mouth corner


def trophy(cv):
    """Torn cushion half under the planted paw (variant 1)."""
    piece = [(612, 782), (772, 744), (828, 824), (752, 898), (628, 880)]
    cv.shape(piece, CUSHION)
    cv.poly([(612, 782), (772, 744), (736, 814), (652, 830)], CUSHION_D)
    for i in range(4):
        t = i / 3
        cv.capsule((660 + 90 * t, 792 + 66 * t), (676 + 88 * t, 804 + 66 * t),
                   3.5, WHITE)
    fluff(cv, 716, 790, 0.72, 4)
    # the paw itself, on top like a conqueror
    cv.blob(708, 782, 56, 32, GOLD_L, -0.12)
    for t in (-24, 0, 24):
        cv.capsule((708 + t, 762), (708 + t, 786), 3, GOLD_D)


def bubble(cv):
    cv.poly([(660, 210), (592, 306), (716, 248)], WHITE)
    cv.outline_poly([(660, 210), (592, 306), (716, 248)], 4)
    cv.blob(772, 122, 208, 96, WHITE, 0, 5.5)
    draw_text(cv, "NEVER", 772, 88, 56)
    draw_text(cv, "SEEN IT.", 772, 158, 56)


def notes(cv):
    for x, y, sc in ((196, 196, 1.0), (128, 268, 0.75)):
        cv.ellipse(x, y, 20 * sc, 15 * sc, INK, -0.3)
        cv.capsule((x + 18 * sc, y - 4), (x + 18 * sc, y - 66 * sc),
                   5 * sc, INK)
        cv.bezier((x + 18 * sc, y - 66 * sc), (x + 52 * sc, y - 58 * sc),
                  (x + 54 * sc, y - 30 * sc), (x + 34 * sc, y - 22 * sc),
                  7 * sc, 4 * sc, INK)


def render(variant):
    cv = Canvas()
    room(cv)
    sofa(cv)
    drifts(cv, big=(variant == 3))
    # stuffing spilling from the torn shells, in front of the sofa
    fluff(cv, 322, 688, 0.95, 2)
    fluff(cv, 702, 688, 0.95, 4)
    # a ripped-open cushion shell draped over the left armrest
    drape = [(78, 560), (176, 540), (196, 616), (150, 648), (182, 700),
             (96, 716), (66, 640)]
    cv.shape(drape, CUSHION)
    cv.poly([(78, 560), (176, 540), (168, 600), (96, 612)], CUSHION_D)
    fluff(cv, 132, 616, 0.62, 1)
    dog(cv, variant)
    if variant == 1:
        # throne drift under the proud sitter, trophy paw on top of it
        fluff(cv, 392, 842, 1.25, 3)
        fluff(cv, 560, 864, 1.15, 1)
        trophy(cv)
        bubble(cv)
    elif variant == 2:
        notes(cv)
    # a last drift in front of the paws sells the depth
    fluff(cv, 330, 862, 0.9, 2)
    fluff(cv, 660, 902, 0.8, 5)
    return cv


def downscale(cv):
    out = bytearray(1024 * 1024 * 3)
    px, stride = cv.px, W * 3
    for y in range(1024):
        r0 = (2 * y) * stride
        r1 = r0 + stride
        o = y * 1024 * 3
        for x in range(1024):
            i0 = r0 + x * 6
            i1 = r1 + x * 6
            out[o] = (px[i0] + px[i0 + 3] + px[i1] + px[i1 + 3] + 2) >> 2
            out[o + 1] = (px[i0 + 1] + px[i0 + 4] + px[i1 + 1] + px[i1 + 4] + 2) >> 2
            out[o + 2] = (px[i0 + 2] + px[i0 + 5] + px[i1 + 2] + px[i1 + 5] + 2) >> 2
            o += 3
    return out


def write_png(path, rgb):
    raw = bytearray()
    for y in range(1024):
        raw.append(0)
        raw += rgb[y * 3072:(y + 1) * 3072]

    def chunk(kind, data):
        c = struct.pack(">I", len(data)) + kind + data
        return c + struct.pack(">I", zlib.crc32(kind + data) & 0xFFFFFFFF)

    png = (b"\x89PNG\r\n\x1a\n"
           + chunk(b"IHDR", struct.pack(">IIBBBBB", 1024, 1024, 8, 2, 0, 0, 0))
           + chunk(b"IDAT", zlib.compress(bytes(raw), 9))
           + chunk(b"IEND", b""))
    with open(path, "wb") as f:
        f.write(png)
    return len(png)


def main():
    path = os.environ.get("OUTPUT_PATH", "/output/entry.png")
    folder = os.path.dirname(path)
    if folder:
        os.makedirs(folder, exist_ok=True)
    size = write_png(path, downscale(render(VARIANT)))
    print(f"wrote {path}: {size} bytes, 1024x1024, variant {VARIANT}")


if __name__ == "__main__":
    main()
