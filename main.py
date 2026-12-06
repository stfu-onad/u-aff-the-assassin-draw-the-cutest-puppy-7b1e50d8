#!/usr/bin/env python3
"""Draw the Cutest Puppy -- one 1024x1024 PNG, drawn entirely in code.

Pure Python 3.13 standard library only (math, os, struct, zlib): no Pillow,
no third-party imports, no network, no files read. A tiny span-fill
rasterizer draws a warm cartoon puppy -- big floppy ears, oversized round
eyes, tiny paws, red bandana -- on a sunny meadow, then a hand-rolled PNG
encoder writes /output/entry.png (MAKEFUN_OUTPUT_DIR when set).

Deterministic: fixed palette, fixed geometry, no randomness, so two runs
produce byte-identical output.
"""

import math
import os
import struct
import zlib

W, H = 1024, 1024

# ---------------------------------------------------------------- palette
CREAM = (255, 246, 232)      # puppy fur
CREAM_D = (247, 228, 199)    # fur shading
TAN = (232, 176, 106)        # ear patch / tuft
BROWN = (169, 116, 63)       # floppy ears
BROWN_D = (122, 79, 38)     # outlines / dark fur
INK = (43, 32, 24)           # eyes, nose outline
PINK = (244, 143, 158)       # nose, tongue, blush
PINK_L = (250, 183, 193)     # inner ear, tongue light
RED = (214, 69, 65)          # bandana
RED_D = (178, 48, 48)
WHITE = (255, 255, 255)
SKY_TOP = (255, 240, 214)
SKY_BOT = (255, 205, 168)
SUN = (255, 214, 92)
GRASS = (134, 199, 104)
GRASS_D = (106, 176, 84)
LEAF = (88, 158, 74)

# ---------------------------------------------------------------- canvas
# Flat RGB bytearray; spans are filled with slice assignment (fast in pure
# Python), edges get 2x2 supersampled coverage for smooth anti-aliasing.
buf = bytearray(W * H * 3)


def _set(x, y, rgb):
    if 0 <= x < W and 0 <= y < H:
        i = (y * W + x) * 3
        buf[i], buf[i + 1], buf[i + 2] = rgb


def _blend(x, y, rgb, a):
    """Blend rgb over the pixel at (x, y) with alpha a in [0, 1]."""
    if 0 <= x < W and 0 <= y < H and a > 0.0:
        i = (y * W + x) * 3
        if a >= 1.0:
            buf[i], buf[i + 1], buf[i + 2] = rgb
        else:
            buf[i] = int(buf[i] + (rgb[0] - buf[i]) * a + 0.5)
            buf[i + 1] = int(buf[i + 1] + (rgb[1] - buf[i + 1]) * a + 0.5)
            buf[i + 2] = int(buf[i + 2] + (rgb[2] - buf[i + 2]) * a + 0.5)


def _span(y, x0, x1, rgb):
    """Fill one horizontal run [x0, x1] on row y (clipped)."""
    if y < 0 or y >= H:
        return
    x0 = max(0, int(math.ceil(x0)))
    x1 = min(W - 1, int(math.floor(x1)))
    if x1 < x0:
        return
    i = (y * W + x0) * 3
    n = x1 - x0 + 1
    buf[i:i + n * 3] = bytes(rgb) * n


def _edge_aa(cx, cy, rx, ry, rgb):
    """Supersample the 1-2 px rim of an ellipse for a smooth edge."""
    x0 = int(cx - rx - 2)
    x1 = int(cx + rx + 2)
    y0 = int(cy - ry - 2)
    y1 = int(cy + ry + 2)
    for y in range(max(0, y0), min(H, y1 + 1)):
        for x in range(max(0, x0), min(W, x1 + 1)):
            inside = 0
            for sy in (y + 0.25, y + 0.75):
                for sx in (x + 0.25, x + 0.75):
                    dx = (sx - cx) / rx
                    dy = (sy - cy) / ry
                    if dx * dx + dy * dy <= 1.0:
                        inside += 1
            if 0 < inside < 4:
                _blend(x, y, rgb, inside / 4.0)


def ellipse(cx, cy, rx, ry, rgb, aa=True):
    """Filled ellipse, span-filled per row with an anti-aliased rim."""
    if rx <= 0 or ry <= 0:
        return
    y0 = max(0, int(math.ceil(cy - ry)))
    y1 = min(H - 1, int(math.floor(cy + ry)))
    for y in range(y0, y1 + 1):
        dy = (y + 0.5 - cy) / ry
        t = 1.0 - dy * dy
        if t <= 0.0:
            continue
        hw = rx * math.sqrt(t)
        _span(y, cx - hw, cx + hw, rgb)
    if aa:
        _edge_aa(cx, cy, rx, ry, rgb)


def circle(cx, cy, r, rgb, aa=True):
    ellipse(cx, cy, r, r, rgb, aa)


def polygon(points, rgb):
    """Filled polygon (scanline); points = [(x, y), ...]."""
    if len(points) < 3:
        return
    ys = [p[1] for p in points]
    y0 = max(0, int(math.ceil(min(ys))))
    y1 = min(H - 1, int(math.floor(max(ys))))
    n = len(points)
    for y in range(y0, y1 + 1):
        yc = y + 0.5
        xs = []
        for i in range(n):
            x0, y0p = points[i]
            x1, y1p = points[(i + 1) % n]
            if (y0p <= yc < y1p) or (y1p <= yc < y0p):
                xs.append(x0 + (yc - y0p) * (x1 - x0) / (y1p - y0p))
        xs.sort()
        for j in range(0, len(xs) - 1, 2):
            _span(y, xs[j], xs[j + 1], rgb)


def rotated_ellipse(cx, cy, rx, ry, angle_deg, rgb):
    """Filled ellipse rotated by angle_deg (clockwise), via 40-gon."""
    a = math.radians(angle_deg)
    ca, sa = math.cos(a), math.sin(a)
    pts = []
    for k in range(40):
        t = 2.0 * math.pi * k / 40.0
        px = rx * math.cos(t)
        py = ry * math.sin(t)
        pts.append((cx + px * ca - py * sa, cy + px * sa + py * ca))
    polygon(pts, rgb)


def disc_line(x0, y0, x1, y1, w, rgb):
    """Thick line drawn as a chain of discs (for mouth, tail, stems)."""
    dist = math.hypot(x1 - x0, y1 - y0)
    steps = max(1, int(dist / (w * 0.4)) + 1)
    r = w / 2.0
    for k in range(steps + 1):
        t = k / steps
        circle(x0 + (x1 - x0) * t, y0 + (y1 - y0) * t, r, rgb, aa=False)


def polyline(points, w, rgb):
    for i in range(len(points) - 1):
        disc_line(points[i][0], points[i][1],
                  points[i + 1][0], points[i + 1][1], w, rgb)


def heart(cx, cy, s, rgb):
    """Small heart: two discs + a downward triangle."""
    circle(cx - s * 0.45, cy - s * 0.25, s * 0.5, rgb)
    circle(cx + s * 0.45, cy - s * 0.25, s * 0.5, rgb)
    polygon([(cx - s * 0.9, cy - s * 0.05), (cx + s * 0.9, cy - s * 0.05),
             (cx, cy + s * 1.0)], rgb)


# ---------------------------------------------------------------- PNG out
def _chunk(tag, data):
    c = struct.pack(">I", len(data)) + tag + data
    return c + struct.pack(">I", zlib.crc32(tag + data) & 0xFFFFFFFF)


def write_png(path):
    raw = bytearray()
    for y in range(H):
        raw.append(0)  # filter: none
        raw += buf[y * W * 3:(y + 1) * W * 3]
    ihdr = struct.pack(">IIBBBBB", W, H, 8, 2, 0, 0, 0)
    png = (b"\x89PNG\r\n\x1a\n"
           + _chunk(b"IHDR", ihdr)
           + _chunk(b"IDAT", zlib.compress(bytes(raw), 9))
           + _chunk(b"IEND", b""))
    with open(path, "wb") as f:
        f.write(png)
    return len(png)

# ---------------------------------------------------------------- scene
def background():
    """Warm sky gradient, sun, clouds, grass hill, flowers, hearts."""
    for y in range(H):
        t = y / (H - 1)
        r = int(SKY_TOP[0] + (SKY_BOT[0] - SKY_TOP[0]) * t)
        g = int(SKY_TOP[1] + (SKY_BOT[1] - SKY_TOP[1]) * t)
        b = int(SKY_TOP[2] + (SKY_BOT[2] - SKY_TOP[2]) * t)
        _span(y, 0, W - 1, (r, g, b))
    # sun with soft rays
    for k in range(12):
        a = 2.0 * math.pi * k / 12.0
        x0 = 868 + 92 * math.cos(a)
        y0 = 118 + 92 * math.sin(a)
        x1 = 868 + 128 * math.cos(a)
        y1 = 118 + 128 * math.sin(a)
        disc_line(x0, y0, x1, y1, 10, (255, 226, 140))
    circle(868, 118, 72, SUN)
    circle(868, 118, 58, (255, 224, 122))
    # clouds
    for cx, cy, s in ((150, 150, 1.0), (830, 300, 0.8), (120, 330, 0.7)):
        ellipse(cx, cy, 90 * s, 30 * s, WHITE)
        ellipse(cx - 55 * s, cy + 8 * s, 55 * s, 22 * s, WHITE)
        ellipse(cx + 55 * s, cy + 8 * s, 55 * s, 22 * s, WHITE)
    # grass hill
    ellipse(512, 1180, 760, 300, GRASS)
    ellipse(512, 1210, 760, 300, GRASS_D)
    # flowers on the grass
    for fx, fy, col in ((150, 930, PINK), (880, 940, WHITE), (90, 990, (255, 214, 92)),
                        (950, 990, PINK), (230, 985, WHITE), (790, 985, (255, 214, 92))):
        for dx, dy in ((-9, 0), (9, 0), (0, -9), (0, 9)):
            circle(fx + dx, fy + dy, 7, col)
        circle(fx, fy, 6, (255, 190, 60))
        disc_line(fx, fy + 9, fx, fy + 26, 5, LEAF)
    # floating hearts (clear sky, away from the ears)
    heart(130, 600, 20, PINK)
    heart(895, 660, 18, PINK)
    heart(850, 430, 14, (250, 183, 193))
    heart(170, 420, 14, (250, 183, 193))


def puppy():
    """The puppy: body, tiny paws, tail, big head, floppy ears, huge eyes."""
    # tail: a happy wag, thick and curved, cream tip
    polyline([(690, 810), (745, 775), (775, 720)], 30, TAN)
    circle(775, 720, 26, CREAM)
    # body
    ellipse(512, 845, 215, 135, CREAM)
    ellipse(512, 875, 150, 95, (255, 251, 244))  # belly
    # back paw peeking out
    ellipse(690, 930, 52, 30, CREAM_D)
    # front paws with tiny toes
    for px in (425, 599):
        ellipse(px, 925, 58, 32, CREAM)
        for tx in (-18, 0, 18):
            disc_line(px + tx, 918, px + tx, 938, 4, BROWN_D)
    # ---- head outline + face
    ellipse(512, 470, 308, 278, BROWN_D)          # outline rim
    ellipse(512, 470, 298, 268, CREAM)            # face
    # forehead tuft
    polygon([(470, 215), (512, 175), (540, 215), (512, 200)], TAN)
    polygon([(500, 200), (530, 168), (556, 205), (528, 195)], TAN)
    # tan patch over the right eye
    ellipse(640, 395, 118, 100, TAN)
    ellipse(640, 395, 118, 100, TAN)  # solid fill over rim
    # ---- floppy ears (long, narrow, drooping beside the face)
    rotated_ellipse(218, 500, 76, 195, 28, BROWN)
    rotated_ellipse(806, 500, 76, 195, -28, BROWN)
    rotated_ellipse(238, 510, 48, 140, 28, BROWN_D)
    rotated_ellipse(786, 510, 48, 140, -28, BROWN_D)
    rotated_ellipse(242, 520, 26, 92, 28, PINK_L)
    rotated_ellipse(782, 520, 26, 92, -28, PINK_L)
    # ---- huge round eyes
    for ex in (392, 632):
        ellipse(ex, 440, 66, 76, WHITE)
    for ex in (392, 632):
        circle(ex, 448, 46, (94, 58, 32))        # iris
        circle(ex, 448, 30, INK)                 # pupil
        circle(ex - 18, 420, 14, WHITE)          # sparkle
        circle(ex + 16, 466, 7, WHITE)           # sparkle 2
    # eyebrows: gentle happy arches above the eyes
    polyline([(340, 352), (372, 334), (406, 350)], 10, BROWN_D)
    polyline([(618, 350), (652, 334), (684, 352)], 10, BROWN_D)
    # ---- blush + freckles
    for bx in (332, 692):
        ellipse(bx, 556, 42, 24, PINK)
    for fx, fy in ((300, 520), (330, 570), (700, 520), (724, 570)):
        circle(fx, fy, 4, BROWN_D)
    # ---- nose, muzzle, mouth, tongue
    ellipse(470, 575, 52, 34, (255, 251, 244))
    ellipse(554, 575, 52, 34, (255, 251, 244))
    polygon([(478, 545), (546, 545), (512, 588)], PINK)  # nose
    circle(496, 552, 8, (255, 255, 255))                   # nose shine
    disc_line(512, 588, 512, 612, 7, BROWN_D)              # philtrum
    polyline([(512, 612), (478, 640), (448, 622)], 8, BROWN_D)   # mouth L
    polyline([(512, 612), (546, 640), (576, 622)], 8, BROWN_D)   # mouth R
    polygon([(488, 640), (536, 640), (528, 668), (496, 668)], PINK)  # tongue
    ellipse(512, 640, 24, 10, PINK_L)
    # ---- red bandana with polka dots
    polygon([(380, 700), (644, 700), (512, 800)], RED)
    polygon([(380, 700), (644, 700), (512, 724)], RED_D)
    for dx, dy in ((-70, 736), (0, 756), (70, 736), (-35, 720), (35, 720)):
        circle(512 + dx, dy, 9, WHITE)
    circle(512, 700, 18, RED_D)  # knot


def main():
    background()
    puppy()
    out_dir = os.environ.get("MAKEFUN_OUTPUT_DIR", "/output")
    os.makedirs(out_dir, exist_ok=True)
    path = os.path.join(out_dir, "entry.png")
    size = write_png(path)
    print(f"wrote {path} ({size} bytes)")


if __name__ == "__main__":
    main()
