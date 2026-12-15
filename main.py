#!/usr/bin/env python3
"""Editorial cartoon: a golden retriever denies exploding the sofa cushion.

Pure standard library. Draws at 2x and box-downsamples for anti-aliasing,
then writes a deterministic 1024x1024 PNG to /output/entry.png
(or to a path given as the first argument, for local checks).
"""
import math
import os
import struct
import sys
import zlib

S = 2                      # supersample factor
W = H = 1024 * S
OUT_W = OUT_H = 1024

# Limited, punchy palette (R, G, B)
INK    = (59, 36, 22)      # warm dark brown outline
WALL   = (246, 231, 200)
WALL_D = (238, 214, 170)
FLOOR  = (198, 139, 94)
FLOOR_D= (178, 118, 76)
TEAL   = (22, 122, 122)
TEAL_D = (13, 86, 94)
TEAL_L = (45, 150, 148)
GOLD   = (232, 163, 61)
GOLD_D = (199, 122, 36)
GOLD_L = (247, 197, 110)
CREAM  = (253, 240, 214)
FLUFF  = (255, 253, 245)
FLUFF_S= (211, 222, 230)
RED    = (198, 52, 48)
PINK   = (244, 164, 150)

canvas = bytearray(W * H * 3)


def put(x, y, color):
    if 0 <= x < W and 0 <= y < H:
        i = (y * W + x) * 3
        canvas[i:i + 3] = bytes(color)


def fill_rect(x0, y0, x1, y1, color):
    x0, y0 = max(0, int(x0 * S)), max(0, int(y0 * S))
    x1, y1 = min(W, int(x1 * S)), min(H, int(y1 * S))
    row = bytes(color) * (x1 - x0)
    for y in range(y0, y1):
        i = (y * W + x0) * 3
        canvas[i:i + len(row)] = row


def ellipse(cx, cy, rx, ry, color, angle=0.0):
    cx, cy, rx, ry = cx * S, cy * S, rx * S, ry * S
    ca, sa = math.cos(angle), math.sin(angle)
    ext_x = math.hypot(rx * ca, ry * sa) + 2
    ext_y = math.hypot(rx * sa, ry * ca) + 2
    for y in range(int(cy - ext_y), int(cy + ext_y) + 1):
        for x in range(int(cx - ext_x), int(cx + ext_x) + 1):
            dx, dy = x - cx, y - cy
            u = (dx * ca + dy * sa) / rx
            v = (-dx * sa + dy * ca) / ry
            if u * u + v * v <= 1.0:
                put(x, y, color)


def outlined_ellipse(cx, cy, rx, ry, color, ow=5, angle=0.0, ink=INK):
    ellipse(cx, cy, rx + ow, ry + ow, ink, angle)
    ellipse(cx, cy, rx, ry, color, angle)


def polygon(points, color):
    pts = [(x * S, y * S) for x, y in points]
    xs = [p[0] for p in pts]; ys = [p[1] for p in pts]
    for y in range(int(min(ys)), int(max(ys)) + 1):
        for x in range(int(min(xs)), int(max(xs)) + 1):
            inside = False
            j = len(pts) - 1
            for i in range(len(pts)):
                xi, yi = pts[i]; xj, yj = pts[j]
                if (yi > y) != (yj > y) and x < (xj - xi) * (y - yi) / (yj - yi) + xi:
                    inside = not inside
                j = i
            if inside:
                put(x, y, color)


def line(x0, y0, x1, y1, color, width=5):
    x0, y0, x1, y1, r = x0 * S, y0 * S, x1 * S, y1 * S, width * S / 2
    lo_x, hi_x = int(min(x0, x1) - r - 1), int(max(x0, x1) + r + 2)
    lo_y, hi_y = int(min(y0, y1) - r - 1), int(max(y0, y1) + r + 2)
    dx, dy = x1 - x0, y1 - y0
    length2 = dx * dx + dy * dy or 1
    for y in range(lo_y, hi_y):
        for x in range(lo_x, hi_x):
            t = max(0.0, min(1.0, ((x - x0) * dx + (y - y0) * dy) / length2))
            if math.hypot(x - (x0 + t * dx), y - (y0 + t * dy)) <= r:
                put(x, y, color)


def polyline(points, color, width=5, close=False):
    pts = list(points) + ([points[0]] if close else [])
    for a, b in zip(pts, pts[1:]):
        line(a[0], a[1], b[0], b[1], color, width)


def arc(cx, cy, rx, ry, a0, a1, color, width=5):
    steps = max(8, int(abs(a1 - a0) * 40))
    pts = [(cx + rx * math.cos(a0 + (a1 - a0) * i / steps),
            cy + ry * math.sin(a0 + (a1 - a0) * i / steps)) for i in range(steps + 1)]
    polyline(pts, color, width)


def rounded_rect(x0, y0, x1, y1, r, color):
    fill_rect(x0 + r, y0, x1 - r, y1, color)
    fill_rect(x0, y0 + r, x1, y1 - r, color)
    for cx, cy in ((x0 + r, y0 + r), (x1 - r, y0 + r), (x0 + r, y1 - r), (x1 - r, y1 - r)):
        ellipse(cx, cy, r, r, color)


def outlined_rrect(x0, y0, x1, y1, r, color, ow=5):
    rounded_rect(x0 - ow, y0 - ow, x1 + ow, y1 + ow, r + ow, INK)
    rounded_rect(x0, y0, x1, y1, r, color)


def puff(cx, cy, r, shade=True):
    """One cloud-like wad of cushion stuffing."""
    if shade:
        ellipse(cx, cy + r * 0.22, r * 1.02, r * 0.72, FLUFF_S)
    for dx, dy, rr in ((-0.55, 0.12, 0.62), (0.0, -0.28, 0.78), (0.58, 0.10, 0.60), (0.05, 0.22, 0.72)):
        ellipse(cx + dx * r, cy + dy * r, rr * r, rr * r * 0.86, FLUFF)
    arc(cx - r * 0.35, cy + r * 0.05, r * 0.34, r * 0.24, 0.15 * math.pi, 0.85 * math.pi, FLUFF_S, 4)
    arc(cx + r * 0.38, cy - r * 0.18, r * 0.28, r * 0.20, 0.1 * math.pi, 0.8 * math.pi, FLUFF_S, 4)


# Tiny 5x7 bitmap font (only what the speech bubble needs, plus spares).
FONT = {
    'A': "01110 10001 10001 11111 10001 10001 10001",
    'E': "11111 10000 10000 11110 10000 10000 11111",
    'G': "01110 10001 10000 10111 10001 10001 01111",
    'H': "10001 10001 10001 11111 10001 10001 10001",
    'I': "01110 00100 00100 00100 00100 00100 01110",
    'K': "10001 10010 10100 11000 10100 10010 10001",
    'L': "10000 10000 10000 10000 10000 10000 11111",
    'N': "10001 11001 10101 10011 10001 10001 10001",
    'O': "01110 10001 10001 10001 10001 10001 01110",
    'R': "11110 10001 10001 11110 10100 10010 10001",
    'S': "01111 10000 10000 01110 00001 00001 11110",
    'T': "11111 00100 00100 00100 00100 00100 00100",
    'W': "10001 10001 10001 10101 10101 11011 10001",
    '.': "00000 00000 00000 00000 00000 01100 01100",
    ' ': "00000 00000 00000 00000 00000 00000 00000",
}


def text(cx, cy, s, scale, color):
    w = len(s) * 6 * scale - scale
    x = cx - w / 2
    for ch in s:
        rows = FONT[ch].split()
        for r, row in enumerate(rows):
            for c, bit in enumerate(row):
                if bit == '1':
                    fill_rect(x + c * scale, cy + r * scale,
                              x + (c + 1) * scale, cy + (r + 1) * scale, color)
        x += 6 * scale


def scene():
    # --- room -------------------------------------------------------------
    fill_rect(0, 0, 1024, 760, WALL)
    for x in range(40, 1024, 128):                     # wallpaper stripes
        fill_rect(x, 0, x + 26, 760, WALL_D)
    fill_rect(0, 760, 1024, 1024, FLOOR)
    for y in (820, 890, 962):                          # floor boards
        line(0, y, 1024, y, FLOOR_D, 4)
    line(0, 760, 1024, 760, INK, 6)
    # crooked picture frame, knocked askew by the blast
    polygon([(96, 96), (268, 66), (292, 224), (118, 252)], INK)
    polygon([(112, 108), (256, 84), (276, 210), (130, 232)], CREAM)
    ellipse(196, 146, 30, 30, GOLD)                    # little sun in the picture
    polygon([(128, 228), (196, 168), (244, 214), (268, 196), (274, 210), (132, 232)], TEAL)

    # --- sofa -------------------------------------------------------------
    outlined_rrect(120, 350, 904, 700, 70, TEAL, 6)    # back
    for x in (300, 512, 724):                          # back-cushion seams
        line(x, 386, x, 560, TEAL_D, 6)
    outlined_rrect(88, 520, 232, 790, 56, TEAL_D, 6)   # left arm
    outlined_rrect(792, 520, 936, 790, 56, TEAL_D, 6)  # right arm
    ellipse(160, 548, 66, 34, TEAL_L)
    ellipse(864, 548, 66, 34, TEAL_L)
    outlined_rrect(150, 640, 874, 830, 34, TEAL, 6)    # base
    # intact side seat cushions
    outlined_rrect(196, 596, 372, 700, 30, TEAL_L, 5)
    outlined_rrect(652, 596, 828, 700, 30, TEAL_L, 5)
    line(214, 622, 354, 622, TEAL_D, 5)
    line(670, 622, 812, 622, TEAL_D, 5)
    # the exploded middle cushion: dark crater + torn fabric flaps
    ellipse(512, 668, 196, 74, INK)
    ellipse(512, 660, 182, 64, (36, 52, 54))
    for flap in ([(330, 640), (420, 596), (398, 668), (348, 690)],
                 [(694, 640), (604, 596), (626, 668), (676, 690)],
                 [(452, 716), (512, 664), (560, 718), (512, 742)],
                 [(356, 700), (430, 676), (414, 730), (366, 736)],
                 [(668, 700), (594, 676), (610, 730), (658, 736)]):
        polygon(flap, TEAL_D)
        polyline(flap, INK, 5, close=True)
    for x in (196, 828):                               # sofa feet
        polygon([(x - 18, 828), (x + 18, 828), (x + 10, 872), (x - 10, 872)], INK)

    # stuffing already escaping behind / beside the dog
    puff(318, 612, 62); puff(706, 612, 62); puff(512, 580, 70)

    # --- the dog, planted proudly in the crater ---------------------------
    # tail sweeping out to the right, mid innocent wag
    arc(650, 700, 168, 118, -0.9, 0.9, GOLD_D, 58)
    arc(650, 700, 168, 118, -0.9, 0.9, GOLD, 44)
    # haunches and body
    outlined_ellipse(382, 668, 92, 104, GOLD, 6, angle=0.35)
    outlined_ellipse(642, 668, 92, 104, GOLD, 6, angle=-0.35)
    outlined_ellipse(512, 596, 158, 168, GOLD, 6)
    ellipse(512, 640, 104, 122, CREAM)                 # chest
    for i in range(5):                                 # chest feathering
        arc(462 + i * 25, 700, 20, 30, 0.1 * math.pi, 0.9 * math.pi, GOLD_L, 7)
    # front legs, paws resting on the fluff like a throne
    outlined_ellipse(438, 720, 40, 86, GOLD, 6, angle=0.10)
    outlined_ellipse(586, 720, 40, 86, GOLD, 6, angle=-0.10)
    outlined_ellipse(430, 800, 56, 30, GOLD_L, 5)
    outlined_ellipse(594, 800, 56, 30, GOLD_L, 5)
    for x in (414, 440, 578, 604):                     # toes
        line(x, 788, x, 812, INK, 5)

    # collar
    arc(512, 452, 108, 66, 0.15 * math.pi, 0.85 * math.pi, RED, 30)
    outlined_ellipse(512, 522, 20, 24, GOLD_L, 4)      # tag

    # head: chin up, ears flopped, eyes sliding sideways
    outlined_ellipse(372, 372, 56, 128, GOLD_D, 6, angle=0.28)   # left ear
    outlined_ellipse(652, 372, 56, 128, GOLD_D, 6, angle=-0.28)  # right ear
    outlined_ellipse(512, 336, 158, 142, GOLD, 6)                # skull
    ellipse(512, 262, 120, 74, GOLD_L)                           # forehead light
    outlined_ellipse(512, 416, 92, 66, CREAM, 5)                 # muzzle
    outlined_ellipse(512, 386, 40, 28, INK, 3)                   # nose
    ellipse(498, 378, 13, 8, (120, 96, 84))                      # nose shine
    line(512, 412, 512, 436, INK, 6)
    arc(512, 430, 52, 30, 0.08 * math.pi, 0.62 * math.pi, INK, 7)   # smug half-smile
    arc(512, 430, 52, 30, 0.62 * math.pi, 0.92 * math.pi, INK, 7)
    ellipse(578, 452, 16, 22, PINK, angle=0.4)                   # tongue tip, unbothered
    # half-lidded eyes, pupils glancing hard left, away from the evidence
    for cx in (446, 578):
        outlined_ellipse(cx, 330, 30, 24, FLUFF, 5)
        ellipse(cx - 16, 332, 11, 13, INK)
        ellipse(cx - 20, 327, 4, 4, FLUFF)
        arc(cx, 322, 32, 22, 1.05 * math.pi, 1.95 * math.pi, GOLD_D, 16)  # heavy lid
        arc(cx, 292, 34, 18, 1.12 * math.pi, 1.88 * math.pi, INK, 8)      # raised brow
    ellipse(398, 398, 26, 15, PINK)                              # cheek blush
    ellipse(626, 398, 26, 15, PINK)
    puff(512, 196, 52)                                           # fluff wig on his head
    puff(668, 300, 30)                                           # fluff stuck to one ear
    puff(430, 812, 34, shade=False)                              # fluff on a paw

    # --- fluff absolutely everywhere --------------------------------------
    for cx, cy, r in ((512, 756, 118), (356, 752, 84), (668, 752, 84),
                      (452, 796, 76), (580, 796, 76), (262, 712, 56), (762, 712, 56)):
        puff(cx, cy, r)
    # torn cushion-cover flaps bursting out of the mound, springs exposed
    for flap in ([(348, 668), (258, 622), (292, 678), (244, 690), (300, 726),
                  (262, 758), (350, 764)],
                 [(676, 668), (766, 622), (732, 678), (780, 690), (724, 726),
                  (762, 758), (674, 764)],
                 [(462, 806), (512, 742), (562, 806), (530, 782), (512, 816), (494, 782)]):
        polygon(flap, TEAL_L)
        polyline(flap, INK, 5, close=True)
    for sx, sy in ((282, 640), (742, 640)):            # escaped sofa springs
        coil = [(sx + (18 if k % 2 else -18), sy - k * 13) for k in range(6)]
        polyline(coil, (120, 128, 136), 6)
    # front legs planted ON the evidence, paws over the fluff
    outlined_ellipse(440, 748, 27, 66, GOLD, 6, angle=0.05)
    outlined_ellipse(584, 748, 27, 66, GOLD, 6, angle=-0.05)
    puff(440, 694, 40, shade=False)                    # fluff swallowing the leg tops
    puff(584, 694, 40, shade=False)
    outlined_ellipse(436, 808, 50, 27, GOLD_L, 5)
    outlined_ellipse(588, 808, 50, 27, GOLD_L, 5)
    for x in (418, 444, 574, 600):
        line(x, 796, x, 820, INK, 5)
    puff(512, 830, 40, shade=False)
    # airborne + floor drift
    for cx, cy, r in ((196, 420, 40), (838, 392, 46), (150, 640, 34), (884, 620, 38),
                      (300, 262, 30), (742, 238, 34), (120, 880, 62), (300, 922, 76),
                      (512, 946, 84), (724, 922, 76), (908, 884, 60), (196, 800, 48),
                      (836, 806, 48), (640, 872, 44), (392, 872, 44)):
        puff(cx, cy, r)
    # a few stuffing strands still in the air
    for x, y in ((250, 500), (790, 500), (360, 170), (700, 150)):
        arc(x, y, 26, 14, 0, 1.6 * math.pi, FLUFF_S, 6)

    # --- the denial ---------------------------------------------------------
    polygon([(700, 196), (640, 268), (742, 214)], FLUFF)         # bubble tail
    polyline([(700, 196), (640, 268)], INK, 6)
    polyline([(742, 214), (700, 196)], INK, 6)
    outlined_rrect(628, 52, 982, 208, 40, FLUFF, 6)
    text(805, 76, "IT WAS LIKE", 5, INK)
    text(805, 122, "THAT WHEN", 5, INK)
    text(805, 168, "I GOT HERE.", 5, INK)


def write_png(path):
    # box downsample 2x -> 1024x1024
    raw = bytearray()
    for y in range(OUT_H):
        raw.append(0)
        for x in range(OUT_W):
            r = g = b = 0
            for dy in (0, 1):
                base = ((2 * y + dy) * W + 2 * x) * 3
                r += canvas[base] + canvas[base + 3]
                g += canvas[base + 1] + canvas[base + 4]
                b += canvas[base + 2] + canvas[base + 5]
            raw += bytes((r // 4, g // 4, b // 4))

    def chunk(tag, data):
        return (struct.pack(">I", len(data)) + tag + data
                + struct.pack(">I", zlib.crc32(tag + data) & 0xFFFFFFFF))

    png = (b"\x89PNG\r\n\x1a\n"
           + chunk(b"IHDR", struct.pack(">IIBBBBB", OUT_W, OUT_H, 8, 2, 0, 0, 0))
           + chunk(b"IDAT", zlib.compress(bytes(raw), 9))
           + chunk(b"IEND", b""))
    parent = os.path.dirname(os.path.abspath(path))
    os.makedirs(parent, exist_ok=True)
    with open(path, "wb") as fh:
        fh.write(png)
    return len(png)


def main(argv):
    scene()
    dest = argv[1] if len(argv) > 1 else "/output/entry.png"
    size = write_png(dest)
    assert 0 < size <= 1024 * 1024, size          # gate self-check
    print(f"wrote {dest}: {OUT_W}x{OUT_H} PNG, {size} bytes")


if __name__ == "__main__":
    main(sys.argv)
