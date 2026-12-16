#!/usr/bin/env python3
"""Deny Everything v2 - "Under Oath".

One editorial cartoon drawn from scratch with the Python standard
library only: a golden retriever sits proudly in the crater of a sofa
cushion that has exploded, wearing a judge's wig made of the cushion's
own white fluff, one paw raised in a solemn oath. His statement:
"UNDER OATH: NOTHING HAPPENED."

Shapes are rasterised at twice the output size and averaged down for
smooth edges, then encoded as a PNG with zlib, so every run writes the
identical 1024x1024 image (well under the 1 MiB gate) to
/output/entry.png (or $ENTRY_OUTPUT when set).
"""

import math
import os
import struct
import zlib

SIZE = 1024
SS = 2
W = SIZE * SS

# Limited punchy palette: cream wall, teal sofa, rust cushion, gold dog.
CREAM = (243, 229, 200)
WALL_LINE = (222, 203, 164)
FLOOR = (176, 122, 78)
FLOOR_LINE = (150, 100, 62)
RUG = (154, 62, 52)
RUG_RING = (196, 116, 84)
TEAL_DARK = (24, 92, 96)
TEAL = (34, 122, 126)
TEAL_LIGHT = (62, 152, 152)
RUST = (190, 84, 48)
RUST_DARK = (150, 60, 36)
GOLD = (232, 168, 76)
GOLD_DARK = (196, 126, 48)
GOLD_PALE = (250, 222, 168)
INK = (58, 38, 26)
FLUFF = (255, 253, 248)
FLUFF_SHADE = (226, 220, 208)
WHITE = (255, 255, 255)

buf = bytearray(W * W * 3)


def _set(x, y, color):
    if 0 <= x < W and 0 <= y < W:
        i = (y * W + x) * 3
        buf[i:i + 3] = bytes(color)


def span(y, x0, x1, color):
    y = int(round(y * SS))
    x0 = max(0, int(round(x0 * SS)))
    x1 = min(W - 1, int(round(x1 * SS)))
    if x1 < x0:
        return
    row = bytes(color) * (x1 - x0 + 1)
    for dy in range(SS):
        yy = y + dy
        if 0 <= yy < W:
            i = (yy * W + x0) * 3
            buf[i:i + len(row)] = row


def rect(x0, y0, x1, y1, color):
    for y in range(int(y0), int(y1) + 1):
        span(y, x0, x1, color)


def ellipse(cx, cy, rx, ry, color, outline=None, ow=5):
    if outline is not None:
        ellipse(cx, cy, rx + ow, ry + ow, outline)
    for dy in range(-int(ry) - 1, int(ry) + 2):
        t = 1.0 - (dy / ry) ** 2
        if t < 0:
            continue
        dx = rx * math.sqrt(t)
        span(cy + dy, cx - dx, cx + dx, color)


def rrect(x0, y0, x1, y1, r, color, outline=None, ow=5):
    if outline is not None:
        rrect(x0 - ow, y0 - ow, x1 + ow, y1 + ow, r + ow, outline)
    rect(x0 + r, y0, x1 - r, y1, color)
    rect(x0, y0 + r, x1, y1 - r, color)
    for cx, cy in ((x0 + r, y0 + r), (x1 - r, y0 + r),
                   (x0 + r, y1 - r), (x1 - r, y1 - r)):
        ellipse(cx, cy, r, r, color)


def poly(points, color, outline=None, ow=5):
    if outline is not None:
        for i in range(len(points)):
            line(points[i], points[(i + 1) % len(points)], ow * 2, outline)
    ys = [p[1] for p in points]
    for y in range(int(min(ys)), int(max(ys)) + 1):
        nodes = []
        for i in range(len(points)):
            x1, y1 = points[i]
            x2, y2 = points[(i + 1) % len(points)]
            if (y1 <= y < y2) or (y2 <= y < y1):
                nodes.append(x1 + (y - y1) * (x2 - x1) / (y2 - y1))
        nodes.sort()
        for i in range(0, len(nodes) - 1, 2):
            span(y, nodes[i], nodes[i + 1], color)


def line(p, q, w, color):
    steps = max(2, int(math.hypot(q[0] - p[0], q[1] - p[1]) / 3))
    for i in range(steps + 1):
        t = i / steps
        ellipse(p[0] + (q[0] - p[0]) * t, p[1] + (q[1] - p[1]) * t,
                w / 2, w / 2, color)


def cloud(cx, cy, scale, shade=True):
    """A puff of cushion fluff: outlined lobes, soft shade underneath."""
    lobes = [(-0.9, 0.15, 0.55), (-0.45, -0.25, 0.7), (0.1, -0.4, 0.8),
             (0.65, -0.2, 0.65), (1.0, 0.2, 0.5), (0.2, 0.25, 0.75)]
    if shade:
        for dx, dy, r in lobes:
            ellipse(cx + dx * scale, cy + dy * scale + scale * 0.22,
                    r * scale, r * scale * 0.8, FLUFF_SHADE)
    for dx, dy, r in lobes:
        ellipse(cx + dx * scale, cy + dy * scale + 3,
                r * scale + 3, r * scale * 0.8 + 3, INK)
    for dx, dy, r in lobes:
        ellipse(cx + dx * scale, cy + dy * scale,
                r * scale, r * scale * 0.8, FLUFF)


# Tiny 5x7 bitmap font, only the glyphs the statement needs.
GLYPHS = {
    "U": ["10001", "10001", "10001", "10001", "10001", "10001", "01110"],
    "N": ["10001", "11001", "10101", "10011", "10001", "10001", "10001"],
    "D": ["11110", "10001", "10001", "10001", "10001", "10001", "11110"],
    "E": ["11111", "10000", "10000", "11110", "10000", "10000", "11111"],
    "R": ["11110", "10001", "10001", "11110", "10100", "10010", "10001"],
    "O": ["01110", "10001", "10001", "10001", "10001", "10001", "01110"],
    "A": ["01110", "10001", "10001", "11111", "10001", "10001", "10001"],
    "T": ["11111", "00100", "00100", "00100", "00100", "00100", "00100"],
    "H": ["10001", "10001", "10001", "11111", "10001", "10001", "10001"],
    "I": ["01110", "00100", "00100", "00100", "00100", "00100", "01110"],
    "G": ["01110", "10001", "10000", "10111", "10001", "10001", "01111"],
    "P": ["11110", "10001", "10001", "11110", "10000", "10000", "10000"],
    ":": ["00000", "01100", "01100", "00000", "01100", "01100", "00000"],
    ".": ["00000", "00000", "00000", "00000", "00000", "01100", "01100"],
    " ": ["00000"] * 7,
}


def text(cx, cy, words, unit=6):
    width = len(words) * 6 * unit - unit
    x = cx - width / 2
    for ch in words:
        glyph = GLYPHS[ch]
        for row in range(7):
            for col in range(5):
                if glyph[row][col] == "1":
                    rect(x + col * unit, cy + row * unit,
                         x + (col + 1) * unit - 1, cy + (row + 1) * unit - 1,
                         INK)
        x += 6 * unit


def paw_print(cx, cy, s, color):
    ellipse(cx, cy + s * 0.5, s * 0.75, s * 0.6, color)
    for dx, dy in ((-0.85, -0.35), (-0.3, -0.75), (0.3, -0.75), (0.85, -0.35)):
        ellipse(cx + dx * s, cy + dy * s, s * 0.34, s * 0.44, color)


def draw():
    # Room: cream wall, plank floor, oval rug.
    rect(0, 0, 1023, 1023, CREAM)
    for x in range(0, 1024, 128):
        rect(x, 0, x + 3, 800, WALL_LINE)
    rect(0, 800, 1023, 1023, FLOOR)
    for y in (856, 916, 976):
        rect(0, y, 1023, y + 4, FLOOR_LINE)
    ellipse(512, 940, 470, 92, RUG, outline=INK, ow=4)
    ellipse(512, 940, 400, 70, RUG_RING)
    ellipse(512, 940, 330, 52, RUG)

    # Crooked paw-print picture, knocked askew by the blast.
    frame = [(96, 120), (292, 84), (322, 252), (126, 292)]
    poly(frame, GOLD_PALE, outline=INK, ow=5)
    paw_print(210, 182, 42, RUST)

    # Sofa: teal back, arms, base, stubby legs.
    rrect(96, 330, 928, 660, 56, TEAL, outline=INK, ow=6)
    for x in (300, 512, 724):
        line((x, 356), (x, 640), 6, TEAL_DARK)
    rect(150, 800, 196, 872, INK)
    rect(828, 800, 874, 872, INK)
    rrect(110, 640, 914, 824, 40, TEAL_DARK, outline=INK, ow=6)
    # Intact side seat cushions - only the middle one exploded.
    rrect(150, 612, 356, 742, 34, TEAL_LIGHT, outline=INK, ow=5)
    rrect(668, 612, 874, 742, 34, TEAL_LIGHT, outline=INK, ow=5)
    rrect(64, 466, 216, 806, 58, TEAL, outline=INK, ow=6)
    rrect(808, 466, 960, 806, 58, TEAL, outline=INK, ow=6)
    ellipse(140, 500, 66, 40, TEAL_LIGHT)
    ellipse(884, 500, 66, 40, TEAL_LIGHT)

    # The exploded rust cushion: two peeled flaps, jagged burst seam.
    poly([(238, 780), (262, 560), (326, 640), (356, 540), (420, 646),
          (452, 780)], RUST, outline=INK, ow=6)
    poly([(572, 780), (604, 646), (668, 540), (698, 640), (762, 560),
          (786, 780)], RUST, outline=INK, ow=6)
    poly([(262, 560), (326, 640), (356, 540), (398, 624), (330, 720),
          (272, 692)], RUST_DARK)
    poly([(762, 560), (698, 640), (668, 540), (626, 624), (694, 720),
          (752, 692)], RUST_DARK)
    # Torn stitching along the burst seams sells "cushion", not "mountain".
    for i in range(7):
        t = i / 6
        line((292 + 84 * t, 606 + 118 * t), (306 + 84 * t, 622 + 118 * t),
             6, GOLD_PALE)
        line((732 - 84 * t, 606 + 118 * t), (718 - 84 * t, 622 + 118 * t),
             6, GOLD_PALE)
    ellipse(316, 700, 13, 13, RUST_DARK, outline=INK, ow=3)
    ellipse(708, 700, 13, 13, RUST_DARK, outline=INK, ow=3)
    cloud(512, 716, 150)
    cloud(392, 742, 84)
    cloud(640, 742, 84)

    # Tail curling out of the fluff, tip held high and innocent.
    line((660, 756), (782, 742), 48, GOLD_DARK)
    ellipse(796, 738, 42, 30, GOLD_PALE, outline=INK, ow=4)

    # Body planted proudly in the crater.
    ellipse(512, 648, 196, 176, GOLD, outline=INK, ow=6)
    ellipse(512, 676, 122, 140, GOLD_PALE)
    ellipse(386, 748, 84, 52, GOLD, outline=INK, ow=5)
    ellipse(638, 748, 84, 52, GOLD, outline=INK, ow=5)
    # Right front paw pressed to his heart: the full oath pose.
    line((660, 584), (624, 656), 58, GOLD)
    ellipse(660, 584, 30, 30, GOLD)
    ellipse(612, 668, 50, 42, GOLD_PALE, outline=INK, ow=5)
    for dx in (-24, 0, 24):
        line((612 + dx, 640), (612 + dx, 666), 5, INK)
    for cx in (386, 638):
        for dx in (-30, 0, 30):
            line((cx + dx, 724), (cx + dx, 752), 5, INK)
    # Left front leg raised in a solemn oath.
    poly([(448, 648), (352, 520), (292, 548), (380, 692)], GOLD,
         outline=INK, ow=5)
    ellipse(272, 500, 54, 64, GOLD_PALE, outline=INK, ow=6)
    for dx, dy in ((-36, -40), (-12, -56), (14, -56), (38, -38)):
        ellipse(272 + dx, 500 + dy, 17, 25, GOLD_PALE, outline=INK, ow=4)
    ellipse(272, 516, 26, 20, GOLD)

    # Head: big, calm, absolutely certain nothing happened.
    ellipse(368, 392, 62, 128, GOLD_DARK, outline=INK, ow=6)
    ellipse(656, 392, 62, 128, GOLD_DARK, outline=INK, ow=6)
    ellipse(512, 368, 168, 156, GOLD, outline=INK, ow=6)
    ellipse(512, 442, 102, 70, GOLD_PALE)
    # Judge's wig, fashioned from the cushion's own fluff.
    for cx, cy, r in ((392, 262, 44), (452, 228, 50), (520, 216, 54),
                      (588, 228, 50), (640, 264, 44)):
        ellipse(cx, cy + 4, r + 4, r * 0.88 + 4, INK)
        ellipse(cx, cy, r, r * 0.88, FLUFF)
    for side in (-1, 1):
        for i, cy in enumerate((316, 384, 452, 516)):
            cx = 512 + side * (158 - i * 6)
            ellipse(cx, cy + 4, 42, 38, INK)
            ellipse(cx, cy, 38, 34, FLUFF)
    cloud(512, 206, 56, shade=False)
    # Face: half-lidded eyes looking firmly elsewhere, one brow raised.
    for cx in (448, 576):
        ellipse(cx, 368, 30, 26, WHITE, outline=INK, ow=4)
        ellipse(cx - 13, 374, 13, 15, INK)
        ellipse(cx - 17, 368, 4, 5, WHITE)
        poly([(cx - 32, 344), (cx + 32, 344), (cx + 30, 362),
              (cx - 30, 362)], GOLD)
        line((cx - 32, 360), (cx + 32, 356), 7, INK)
    line((412, 312), (484, 318), 10, INK)
    line((542, 306), (614, 300), 10, INK)
    ellipse(512, 424, 34, 25, INK)
    ellipse(500, 416, 11, 7, WHITE)
    line((512, 448), (512, 472), 6, INK)
    # Smirk: the whole defence in one curve.
    pts = []
    for i in range(13):
        t = i / 12
        x = (1 - t) ** 2 * 460 + 2 * (1 - t) * t * 524 + t ** 2 * 584
        y = (1 - t) ** 2 * 482 + 2 * (1 - t) * t * 498 + t ** 2 * 460
        pts.append((x, y))
    for i in range(len(pts) - 1):
        line(pts[i], pts[i + 1], 8, INK)
    # A single puff of fluff perched on the nose. Exhibit A.
    cloud(560, 404, 26, shade=False)
    cloud(272, 420, 24, shade=False)

    # Burst seam rim across the front of the crater, stuffing spilling.
    poly([(300, 824), (356, 764), (420, 812), (486, 758), (552, 812),
          (618, 758), (682, 812), (724, 824), (700, 862), (330, 862)],
         RUST, outline=INK, ow=5)
    cloud(420, 818, 52, shade=False)
    cloud(612, 818, 52, shade=False)

    # Fluff everywhere: drifts on the rug, paw prints, airborne puffs.
    cloud(196, 884, 92)
    cloud(826, 884, 92)
    cloud(512, 918, 88)
    paw_print(300, 918, 26, FLUFF_SHADE)
    paw_print(724, 918, 26, FLUFF_SHADE)
    cloud(150, 540, 40, shade=False)
    cloud(884, 404, 44, shade=False)
    cloud(238, 330, 34, shade=False)
    cloud(790, 760, 48, shade=False)
    cloud(128, 716, 44, shade=False)

    # His only statement, entered into the record.
    poly([(668, 196), (612, 268), (712, 214)], WHITE, outline=INK, ow=5)
    rrect(596, 48, 988, 212, 36, WHITE, outline=INK, ow=6)
    text(792, 68, "UNDER OATH:", unit=6)
    text(792, 122, "NOTHING", unit=6)
    text(792, 162, "HAPPENED.", unit=6)


def png_bytes():
    draw()
    raw = bytearray()
    for y in range(SIZE):
        raw.append(0)
        for x in range(SIZE):
            acc = [0, 0, 0]
            for dy in range(SS):
                base = ((y * SS + dy) * W + x * SS) * 3
                for dx in range(SS):
                    i = base + dx * 3
                    acc[0] += buf[i]
                    acc[1] += buf[i + 1]
                    acc[2] += buf[i + 2]
            n = SS * SS
            raw += bytes((acc[0] // n, acc[1] // n, acc[2] // n))

    def chunk(kind, data):
        return (struct.pack(">I", len(data)) + kind + data
                + struct.pack(">I", zlib.crc32(kind + data) & 0xFFFFFFFF))

    ihdr = struct.pack(">IIBBBBB", SIZE, SIZE, 8, 2, 0, 0, 0)
    return (b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", ihdr)
            + chunk(b"IDAT", zlib.compress(bytes(raw), 9))
            + chunk(b"IEND", b""))


def main():
    data = png_bytes()
    if len(data) > 1024 * 1024:
        raise SystemExit("entry.png exceeds the 1 MiB gate")
    destination = os.environ.get("ENTRY_OUTPUT", "/output/entry.png")
    folder = os.path.dirname(destination)
    if folder:
        os.makedirs(folder, exist_ok=True)
    with open(destination, "wb") as fh:
        fh.write(data)


if __name__ == "__main__":
    main()
