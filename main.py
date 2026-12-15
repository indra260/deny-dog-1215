"""Deny Everything: a golden retriever, an exploded cushion, no regrets.

One editorial cartoon drawn from scratch with the standard library
only: flat bold shapes rasterised at twice size and averaged down to
a 1024x1024 PNG, so edges stay smooth without any image library. The
dog sits bolt upright in the exact middle of the burst cushion, fluff
in the air, on the floor, on his head and on his nose, wearing the
half-lidded sideways look of a dog who has never seen a cushion in
his life. Point ENTRY_OUTPUT somewhere else to test locally.
"""

import math
import os
import random
import struct
import zlib

SIZE = 1024
SS = 2  # supersample factor; final image is SIZE x SIZE
W = SIZE * SS

INK = (58, 38, 28)
WALL = (247, 231, 196)
WALL_SHADE = (238, 214, 166)
FLOOR = (196, 120, 82)
RUG = (226, 170, 112)
RUG_EDGE = (198, 132, 78)
TEAL = (31, 107, 110)
TEAL_DARK = (22, 80, 84)
TEAL_LIGHT = (56, 142, 144)
RUST = (208, 86, 52)
RUST_DARK = (168, 60, 36)
MUSTARD = (233, 178, 76)
HOLE = (74, 40, 30)
GOLD = (224, 166, 74)
GOLD_LIGHT = (244, 202, 122)
GOLD_DARK = (192, 126, 52)
CREAM = (250, 233, 191)
FLUFF = (255, 252, 246)
FLUFF_SHADE = (233, 224, 208)

canvas = [bytearray(W * 3) for _ in range(W)]


def span(y, x0, x1, color):
    """Fill one horizontal run, clipped to the canvas."""
    if y < 0 or y >= W:
        return
    x0 = max(0, x0)
    x1 = min(W - 1, x1)
    if x1 < x0:
        return
    row = canvas[y]
    row[x0 * 3:(x1 + 1) * 3] = bytes(color) * (x1 - x0 + 1)


def rect(x0, y0, x1, y1, color):
    for y in range(int(y0 * SS), int(y1 * SS) + 1):
        span(y, int(x0 * SS), int(x1 * SS), color)


def ellipse(cx, cy, rx, ry, color, outline=None, ow=5):
    if outline is not None:
        ellipse(cx, cy, rx, ry, outline)
        ellipse(cx, cy, rx - ow, ry - ow, color)
        return
    for yy in range(int((cy - ry) * SS), int((cy + ry) * SS) + 1):
        dy = (yy / SS - cy) / ry
        if abs(dy) > 1:
            continue
        dx = rx * math.sqrt(1 - dy * dy)
        span(yy, int((cx - dx) * SS), int((cx + dx) * SS), color)


def rrect(x0, y0, x1, y1, r, color, outline=None, ow=5):
    if outline is not None:
        rrect(x0, y0, x1, y1, r, outline)
        rrect(x0 + ow, y0 + ow, x1 - ow, y1 - ow, max(1, r - ow), color)
        return
    for yy in range(int(y0 * SS), int(y1 * SS) + 1):
        y = yy / SS
        inset = 0.0
        if y < y0 + r:
            d = (y0 + r - y) / r
            inset = r * (1 - math.sqrt(max(0.0, 1 - d * d)))
        elif y > y1 - r:
            d = (y - (y1 - r)) / r
            inset = r * (1 - math.sqrt(max(0.0, 1 - d * d)))
        span(yy, int((x0 + inset) * SS), int((x1 - inset) * SS), color)


def line(x0, y0, x1, y1, w, color):
    """Thick round-capped segment."""
    pad = w / 2 + 1
    for yy in range(int((min(y0, y1) - pad) * SS), int((max(y0, y1) + pad) * SS) + 1):
        y = yy / SS
        for xx in range(int((min(x0, x1) - pad) * SS), int((max(x0, x1) + pad) * SS) + 1):
            x = xx / SS
            vx, vy = x1 - x0, y1 - y0
            t = 0.0 if vx == vy == 0 else max(0.0, min(1.0, ((x - x0) * vx + (y - y0) * vy) / (vx * vx + vy * vy)))
            if math.hypot(x - (x0 + t * vx), y - (y0 + t * vy)) <= w / 2:
                span(yy, xx, xx, color)


def polyline(points, w, color):
    for (x0, y0), (x1, y1) in zip(points, points[1:]):
        line(x0, y0, x1, y1, w, color)


def poly(points, color, outline=None, ow=5):
    ys = [p[1] for p in points]
    for yy in range(int(min(ys) * SS), int(max(ys) * SS) + 1):
        y = yy / SS
        hits = []
        for (x0, y0), (x1, y1) in zip(points, points[1:] + points[:1]):
            if (y0 <= y < y1) or (y1 <= y < y0):
                hits.append(x0 + (y - y0) * (x1 - x0) / (y1 - y0))
        hits.sort()
        for a, b in zip(hits[::2], hits[1::2]):
            span(yy, int(a * SS), int(b * SS), color)
    if outline is not None:
        polyline(points + points[:1], ow, outline)


def cloud(cx, cy, scale, shade=True):
    """A puff of cushion stuffing: overlapping lobes, one outline."""
    lobes = [(-46, 8, 34), (-18, -16, 40), (16, -20, 44), (46, 4, 36), (0, 14, 42), (-30, 20, 30), (32, 20, 32)]
    for dx, dy, r in lobes:
        ellipse(cx + dx * scale, cy + dy * scale, r * scale, r * 0.82 * scale, INK)
    for dx, dy, r in lobes:
        ellipse(cx + dx * scale, cy + dy * scale, (r - 4) * scale, (r * 0.82 - 4) * scale, FLUFF)
    if shade:
        ellipse(cx + 6 * scale, cy + 22 * scale, 34 * scale, 12 * scale, FLUFF_SHADE)
        ellipse(cx - 8 * scale, cy + 16 * scale, 30 * scale, 11 * scale, FLUFF)


FONT = {
    "W": ["10001", "10001", "10001", "10101", "10101", "11011", "10001"],
    "H": ["10001", "10001", "10001", "11111", "10001", "10001", "10001"],
    "A": ["01110", "10001", "10001", "11111", "10001", "10001", "10001"],
    "T": ["11111", "00100", "00100", "00100", "00100", "00100", "00100"],
    "C": ["01110", "10001", "10000", "10000", "10000", "10001", "01110"],
    "U": ["10001", "10001", "10001", "10001", "10001", "10001", "01110"],
    "S": ["01111", "10000", "10000", "01110", "00001", "00001", "11110"],
    "I": ["01110", "00100", "00100", "00100", "00100", "00100", "01110"],
    "O": ["01110", "10001", "10001", "10001", "10001", "10001", "01110"],
    "N": ["10001", "11001", "10101", "10011", "10001", "10001", "10001"],
    "?": ["01110", "10001", "00001", "00110", "00100", "00000", "00100"],
    " ": ["00000"] * 7,
}


def text(cx, cy, words, unit=6):
    width = len(words) * 6 * unit - unit
    x = cx - width / 2
    for ch in words:
        for row_i, row in enumerate(FONT[ch]):
            for col_i, bit in enumerate(row):
                if bit == "1":
                    rect(x + col_i * unit, cy + row_i * unit,
                         x + (col_i + 1) * unit, cy + (row_i + 1) * unit, INK)
        x += 6 * unit


def draw():
    # Room: wall, floor, rug.
    rect(0, 0, SIZE, SIZE, WALL)
    for x in range(64, SIZE, 128):
        rect(x, 0, x + 10, 792, WALL_SHADE)
    rect(0, 792, SIZE, SIZE, FLOOR)
    rect(0, 784, SIZE, 796, INK)
    ellipse(512, 912, 448, 96, RUG_EDGE, INK, 5)
    ellipse(512, 912, 408, 78, RUG)
    # A crooked picture frame, knocked askew by the blast.
    poly([(96, 120), (268, 92), (292, 238), (120, 266)], TEAL_LIGHT, INK, 6)
    poly([(122, 140), (250, 118), (268, 222), (140, 244)], CREAM, INK, 4)
    ellipse(196, 196, 26, 20, GOLD_DARK)
    for dx, dy in ((-38, -26), (-13, -38), (14, -38), (38, -24)):
        ellipse(196 + dx, 196 + dy, 12, 16, GOLD_DARK)

    # Sofa back and the two innocent side cushions.
    rrect(105, 348, 919, 724, 72, TEAL, INK, 7)
    rrect(138, 384, 330, 646, 44, TEAL_LIGHT, INK, 6)
    rrect(694, 384, 886, 646, 44, TEAL_LIGHT, INK, 6)
    ellipse(222, 515, 14, 14, TEAL_DARK)
    ellipse(802, 515, 14, 14, TEAL_DARK)
    # The victim: centre cushion, burst wide open, wider than the dog
    # so the wreckage frames him on both sides.
    rrect(272, 330, 752, 692, 48, RUST, INK, 7)
    ellipse(512, 540, 212, 168, HOLE, INK, 6)
    # Torn flaps curling back from the hole.
    poly([(272, 440), (420, 496), (340, 584), (272, 588)], RUST_DARK, INK, 5)
    poly([(752, 440), (604, 496), (684, 584), (752, 588)], RUST_DARK, INK, 5)
    poly([(396, 692), (512, 604), (628, 692)], RUST_DARK, INK, 5)
    poly([(404, 330), (512, 436), (620, 330)], RUST_DARK, INK, 5)
    # Burst seam: white stitching ripped along both cushion edges.
    for y in range(372, 664, 34):
        line(296, y, 314, y + 16, 6, FLUFF)
        line(728, y, 710, y + 16, 6, FLUFF)
    # Stuffing erupting behind where the dog will sit.
    cloud(344, 478, 1.25)
    cloud(680, 478, 1.25)
    cloud(380, 352, 1.0)
    cloud(644, 352, 1.0)
    cloud(332, 616, 1.05)
    cloud(692, 616, 1.05)
    # Burst marks.
    for x0, y0, x1, y1 in ((300, 330, 262, 292), (724, 330, 762, 292),
                           (268, 470, 216, 458), (756, 470, 808, 458)):
        line(x0, y0, x1, y1, 9, INK)

    # Seat, arms, legs.
    rrect(196, 628, 828, 724, 36, TEAL_LIGHT, INK, 6)
    rrect(112, 682, 912, 806, 40, TEAL_DARK, INK, 7)
    rrect(72, 516, 216, 800, 56, TEAL, INK, 7)
    rrect(808, 516, 952, 800, 56, TEAL, INK, 7)
    ellipse(144, 540, 62, 34, TEAL_LIGHT, INK, 6)
    ellipse(880, 540, 62, 34, TEAL_LIGHT, INK, 6)
    rect(150, 806, 186, 852, INK)
    rect(838, 806, 874, 852, INK)
    # The seat cushion he is sitting in, torn open around him.
    rrect(288, 696, 736, 800, 42, RUST, INK, 7)
    ellipse(512, 752, 190, 52, HOLE, INK, 6)
    poly([(288, 716), (392, 748), (322, 792), (288, 788)], RUST_DARK, INK, 5)
    poly([(736, 716), (632, 748), (702, 792), (736, 788)], RUST_DARK, INK, 5)
    for x in range(322, 706, 36):
        line(x, 712, x + 16, 724, 6, FLUFF)

    # Tail thumping innocently off to the right.
    polyline([(620, 768), (700, 796), (772, 782), (812, 730)], 48, INK)
    polyline([(620, 768), (700, 796), (772, 782), (812, 730)], 34, GOLD)
    ellipse(814, 724, 22, 30, CREAM, INK, 5)

    # The accused, sitting proudly dead centre.
    ellipse(512, 648, 172, 196, GOLD, INK, 7)          # body
    ellipse(378, 752, 100, 84, GOLD, INK, 7)           # haunches
    ellipse(646, 752, 100, 84, GOLD, INK, 7)
    ellipse(512, 668, 98, 146, CREAM)                  # chest
    # Torn cushion flaps spilling in front of his haunches.
    poly([(262, 726), (372, 696), (356, 806), (276, 812)], RUST, INK, 6)
    poly([(762, 726), (652, 696), (668, 806), (748, 812)], RUST, INK, 6)
    poly([(262, 726), (372, 696), (330, 762), (282, 772)], RUST_DARK, INK, 5)
    poly([(762, 726), (652, 696), (694, 762), (742, 772)], RUST_DARK, INK, 5)
    for x, y in ((292, 736), (316, 724), (732, 736), (708, 724)):
        line(x, y, x + 14, y + 12, 6, FLUFF)
    for x in (438, 522):                               # front legs
        rrect(x, 648, x + 64, 822, 28, GOLD_LIGHT, INK, 6)
        ellipse(x + 32, 826, 44, 24, CREAM, INK, 6)    # paws
        line(x + 18, 818, x + 18, 836, 5, INK)
        line(x + 46, 818, x + 46, 836, 5, INK)
    # Ears, then head.
    ellipse(374, 404, 60, 106, GOLD_DARK, INK, 7)
    ellipse(650, 404, 60, 106, GOLD_DARK, INK, 7)
    ellipse(512, 368, 156, 140, GOLD, INK, 7)
    # Muzzle, nose, and the smirk.
    ellipse(512, 442, 86, 60, CREAM, INK, 6)
    ellipse(512, 414, 36, 25, INK)
    ellipse(498, 404, 12, 7, FLUFF)
    polyline([(512, 438), (512, 458), (490, 468), (472, 462)], 6, INK)
    polyline([(512, 458), (548, 466), (572, 448)], 7, INK)  # smug upturn
    # Half-lidded eyes, looking firmly elsewhere.
    for cx in (442, 582):
        ellipse(cx, 352, 33, 25, FLUFF, INK, 6)
        ellipse(cx - 15, 357, 12, 14, INK)             # pupils slid left
        ellipse(cx - 19, 351, 4, 5, FLUFF)
        ellipse(cx, 326, 36, 15, GOLD)                 # relaxed lids
        polyline([(cx - 34, 336), (cx, 327), (cx + 34, 336)], 6, INK)
    polyline([(410, 296), (442, 284), (474, 294)], 7, INK)  # raised brows
    polyline([(550, 294), (582, 284), (614, 296)], 7, INK)
    ellipse(408, 428, 26, 15, (240, 170, 130))         # cheeks
    ellipse(616, 428, 26, 15, (240, 170, 130))

    # Evidence: fluff on his head, his nose, his paw.
    cloud(462, 222, 0.62, shade=False)
    cloud(548, 398, 0.34, shade=False)
    cloud(596, 818, 0.5, shade=False)
    # Drifts of fluff at the base of the crime scene.
    cloud(300, 806, 1.25)
    cloud(724, 806, 1.25)
    cloud(512, 872, 1.05)
    cloud(176, 884, 0.95)
    cloud(852, 884, 0.95)
    cloud(356, 676, 0.85)
    cloud(668, 676, 0.85)
    # Airborne puffs, still settling.
    rng = random.Random(1215)
    for _ in range(26):
        x = rng.uniform(90, 934)
        y = rng.uniform(120, 700)
        if 330 < x < 694 and 200 < y < 560:
            continue  # keep the face clear
        r = rng.uniform(9, 24)
        ellipse(x, y, r, r * 0.8, INK)
        ellipse(x, y, r - 3.5, r * 0.8 - 3.5, FLUFF)

    # The denial itself.
    poly([(688, 196), (606, 292), (736, 224)], FLUFF, INK, 6)
    ellipse(786, 138, 196, 94, FLUFF, INK, 7)
    text(786, 84, "WHAT", unit=7)
    text(786, 140, "CUSHION?", unit=7)


def png_bytes():
    raw = bytearray()
    for y in range(SIZE):
        raw.append(0)
        top, bottom = canvas[2 * y], canvas[2 * y + 1]
        for x in range(SIZE):
            for c in range(3):
                i = 6 * x + c
                raw.append((top[i] + top[i + 3] + bottom[i] + bottom[i + 3]) // 4)

    def chunk(kind, data):
        return (struct.pack(">I", len(data)) + kind + data
                + struct.pack(">I", zlib.crc32(kind + data) & 0xFFFFFFFF))

    ihdr = struct.pack(">IIBBBBB", SIZE, SIZE, 8, 2, 0, 0, 0)
    return (b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", ihdr)
            + chunk(b"IDAT", zlib.compress(bytes(raw), 9)) + chunk(b"IEND", b""))


def main():
    draw()
    data = png_bytes()
    if len(data) > 1024 * 1024:
        raise ValueError(f"PNG is {len(data)} bytes, gate is at most 1 MiB")
    if data[:8] != b"\x89PNG\r\n\x1a\n":
        raise ValueError("output is not a PNG")
    destination = os.environ.get("ENTRY_OUTPUT", "/output/entry.png")
    parent = os.path.dirname(destination)
    if parent:
        os.makedirs(parent, exist_ok=True)
    with open(destination, "wb") as sink:
        sink.write(data)


if __name__ == "__main__":
    main()
