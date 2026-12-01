#!/usr/bin/env python3
"""Tiny Robot Coffee Buddy — make.fun art-jam entry (program/v1).

Draws one square PNG (1024x1024, <=1 MiB) of the cutest tiny robot buddy
holding a cup of coffee, and writes it to /output/entry.png.

Pure Python standard library only (math, os, struct, zlib) so the program
runs identically in the grader sandbox (python3.13, no network, 60 s/run)
and is fully deterministic: same input, same bytes, every run.

Rendering: a tiny software rasterizer. Shapes are drawn at 2x
supersampling (2048x2048) with per-row interval fills, then box-downsampled
to 1024x1024 for clean, tidy edges. Every shape is a flat colour with a
warm cocoa outline, so the picture reads as a game icon at small size.
"""

import math
import os
import struct
import zlib

W = 1024            # final image size (square)
SS = 2              # supersampling factor
CW = W * SS         # canvas width in samples
CH = W * SS         # canvas height in samples

OUT_PATH = os.environ.get("ENTRY_PNG", "/output/entry.png")

# ---------------------------------------------------------------- palette
COCOA    = (74, 46, 31)     # warm dark-brown outline
CREAM    = (255, 248, 236)  # robot head / hands
BELLY    = (255, 246, 230)  # belly panel
SAGE     = (169, 214, 165)  # robot body
CORAL    = (255, 138, 101)  # ears / feet / buttons
CORAL_D  = (232, 106, 74)   # darker coral
TERRA    = (232, 112, 74)   # coffee mug
COFFEE   = (74, 44, 26)     # coffee surface
EYE      = (58, 42, 30)     # eyes
WHITE    = (255, 255, 255)
AMBER    = (255, 181, 71)   # antenna bulb
AMBER_G  = (255, 217, 138)  # antenna glow
TONGUE   = (255, 158, 158)
STEAM    = (255, 253, 247)
SPARKLE  = (255, 196, 107)
BEAN     = (200, 155, 106)
BEAN_L   = (168, 123, 79)
BG_TOP   = (255, 247, 230)
BG_BOT   = (255, 217, 166)
GLOW     = (255, 231, 190)
SHADOW   = (231, 186, 132)

# ---------------------------------------------------------------- canvas
buf = bytearray(CW * CH * 3)


def _row_bytes(color, n):
    return bytes(color) * n


def _fill_row(y, x0, x1, color):
    """Fill canvas row y over sample columns [x0, x1) with a solid colour."""
    if x1 <= x0 or y < 0 or y >= CH:
        return
    x0 = max(0, x0)
    x1 = min(CW, x1)
    if x1 <= x0:
        return
    i = (y * CW + x0) * 3
    buf[i:i + (x1 - x0) * 3] = _row_bytes(color, x1 - x0)


def mix(c1, c2, t):
    """Linear blend of two RGB colours; t=0 -> c1, t=1 -> c2."""
    return (round(c1[0] + (c2[0] - c1[0]) * t),
            round(c1[1] + (c2[1] - c1[1]) * t),
            round(c1[2] + (c2[2] - c1[2]) * t))


def _sx(v):
    return int(round(v * SS))


def fill_ellipse(cx, cy, rx, ry, color):
    """Filled ellipse; coordinates in 1024-space, rx/ry are radii."""
    cx, cy, rx, ry = _sx(cx), _sx(cy), _sx(rx), _sx(ry)
    if rx <= 0 or ry <= 0:
        return
    for y in range(max(0, cy - ry), min(CH, cy + ry + 1)):
        dy = (y - cy) / ry
        dx = rx * math.sqrt(max(0.0, 1.0 - dy * dy))
        _fill_row(y, int(cx - dx), int(cx + dx) + 1, color)


def fill_circle(cx, cy, r, color):
    fill_ellipse(cx, cy, r, r, color)


def outline_ellipse(cx, cy, rx, ry, ow, fill, line=COCOA):
    fill_ellipse(cx, cy, rx + ow, ry + ow, line)
    fill_ellipse(cx, cy, rx, ry, fill)


def outline_circle(cx, cy, r, ow, fill, line=COCOA):
    outline_ellipse(cx, cy, r, r, ow, fill, line)


def fill_rrect(x0, y0, x1, y1, r, color):
    """Filled rounded rectangle; coordinates in 1024-space."""
    x0, y0, x1, y1, r = _sx(x0), _sx(y0), _sx(x1), _sx(y1), _sx(r)
    for y in range(max(0, y0), min(CH, y1 + 1)):
        if y < y0 + r:
            dy = (y0 + r) - y
        elif y > y1 - r:
            dy = y - (y1 - r)
        else:
            dy = 0
        if dy:
            dx = r - math.sqrt(max(0.0, r * r - dy * dy))
        else:
            dx = 0
        _fill_row(y, int(x0 + dx), int(x1 - dx) + 1, color)


def outline_rrect(x0, y0, x1, y1, r, ow, fill, line=COCOA):
    fill_rrect(x0 - ow, y0 - ow, x1 + ow, y1 + ow, r + ow, line)
    fill_rrect(x0, y0, x1, y1, r, fill)


def fill_polygon(pts, color):
    """Scanline-filled polygon; pts are (x, y) in 1024-space."""
    pts = [(_sx(x), _sx(y)) for x, y in pts]
    ys = [p[1] for p in pts]
    y_lo, y_hi = max(0, min(ys)), min(CH - 1, max(ys))
    n = len(pts)
    for y in range(y_lo, y_hi + 1):
        yc = y + 0.5
        xs = []
        for i in range(n):
            x1, y1 = pts[i]
            x2, y2 = pts[(i + 1) % n]
            if (y1 <= yc < y2) or (y2 <= yc < y1):
                t = (yc - y1) / (y2 - y1)
                xs.append(x1 + t * (x2 - x1))
        xs.sort()
        for i in range(0, len(xs) - 1, 2):
            _fill_row(y, int(xs[i]), int(xs[i + 1]) + 1, color)


def stroke_polygon(pts, width, color):
    """Thick outline of a polygon: stamps circles along every edge."""
    closed = pts + [pts[0]]
    for a, b in zip(closed, closed[1:]):
        _stroke_segment(a, b, width, color)


def _stroke_segment(a, b, width, color):
    ax, ay = _sx(a[0]), _sx(a[1])
    bx, by = _sx(b[0]), _sx(b[1])
    length = math.hypot(bx - ax, by - ay)
    steps = max(1, int(length / max(1.0, width * SS * 0.35)))
    r = width * SS / 2.0
    for i in range(steps + 1):
        t = i / steps
        x = ax + (bx - ax) * t
        y = ay + (by - ay) * t
        # stamp a disc centred on (x, y) in canvas samples
        ri = int(math.ceil(r))
        cy = int(round(y))
        for yy in range(max(0, cy - ri), min(CH, cy + ri + 1)):
            dy = (yy - y) / r
            if abs(dy) > 1:
                continue
            dx = r * math.sqrt(max(0.0, 1.0 - dy * dy))
            _fill_row(yy, int(x - dx), int(x + dx) + 1, color)


def stroke_polyline(pts, width, color):
    for a, b in zip(pts, pts[1:]):
        _stroke_segment(a, b, width, color)


def fill_half_ellipse_down(cx, cy, rx, ry, color):
    """Filled lower half of an ellipse (an open smile)."""
    cx, cy, rx, ry = _sx(cx), _sx(cy), _sx(rx), _sx(ry)
    for y in range(max(0, cy), min(CH, cy + ry + 1)):
        dy = (y - cy) / ry
        dx = rx * math.sqrt(max(0.0, 1.0 - dy * dy))
        _fill_row(y, int(cx - dx), int(cx + dx) + 1, color)


def sparkle(cx, cy, s, color):
    k = 0.22
    pts = [(cx, cy - s), (cx + s * k, cy - s * k), (cx + s, cy),
           (cx + s * k, cy + s * k), (cx, cy + s), (cx - s * k, cy + s * k),
           (cx - s, cy), (cx - s * k, cy - s * k)]
    fill_polygon(pts, color)


def bean(cx, cy, rx, ry, lean):
    """A small coffee bean: ellipse plus a curved centre line."""
    fill_ellipse(cx, cy, rx, ry, BEAN)
    pts = [(cx - lean, cy - ry * 0.75), (cx + lean, cy - ry * 0.2),
           (cx - lean, cy + ry * 0.25), (cx + lean, cy + ry * 0.75)]
    stroke_polyline(pts, 5, BEAN_L)


# ---------------------------------------------------------------- scene
def draw_background():
    # vertical gradient, warm cream to soft peach
    for y in range(CH):
        t = y / (CH - 1)
        c = mix(BG_TOP, BG_BOT, t)
        _fill_row(y, 0, CW, c)
    # soft radial glow behind the robot
    for i, r in enumerate(range(440, 40, -40)):
        t = 1.0 - r / 440.0
        fill_ellipse(512, 470, r, r, mix(BG_BOT, GLOW, t * 0.55))
    # quiet background details
    bean(150, 240, 24, 34, 7)
    bean(872, 300, 20, 28, 6)
    bean(846, 780, 18, 26, 5)
    sparkle(196, 620, 26, SPARKLE)
    sparkle(836, 500, 22, SPARKLE)
    sparkle(716, 168, 18, SPARKLE)


def draw_robot():
    # ground shadow
    fill_ellipse(512, 888, 250, 30, SHADOW)

    # feet
    outline_ellipse(438, 848, 58, 28, 7, CORAL)
    outline_ellipse(586, 848, 58, 28, 7, CORAL)

    # body
    outline_rrect(398, 600, 626, 850, 55, 7, SAGE)
    # belly panel
    fill_rrect(438, 660, 586, 820, 40, BELLY)
    # two buttons
    outline_circle(512, 712, 13, 5, CORAL)
    outline_circle(512, 768, 13, 5, CORAL)

    # arms reaching in to hold the mug (drawn before the mug)
    stroke_polyline([(412, 690), (452, 700), (470, 706)], 46, COCOA)
    stroke_polyline([(412, 690), (452, 700), (470, 706)], 32, SAGE)
    stroke_polyline([(612, 690), (572, 700), (554, 706)], 46, COCOA)
    stroke_polyline([(612, 690), (572, 700), (554, 706)], 32, SAGE)

    # mug handle (behind the mug body)
    handle = [(580, 688), (612, 686), (634, 700), (640, 716),
              (634, 734), (612, 746), (580, 742)]
    stroke_polyline(handle, 29, COCOA)
    stroke_polyline(handle, 17, TERRA)

    # mug body
    mug = [(444, 660), (580, 660), (574, 764), (450, 764)]
    stroke_polygon(mug, 14, COCOA)
    fill_polygon(mug, TERRA)
    # coffee surface
    fill_ellipse(512, 662, 64, 13, COFFEE)
    # cream band
    fill_polygon([(448, 694), (576, 694), (574, 710), (450, 710)], BELLY)
    # little cream heart on the mug
    fill_circle(504, 734, 8, BELLY)
    fill_circle(520, 734, 8, BELLY)
    fill_polygon([(496, 738), (528, 738), (512, 754)], BELLY)

    # hands gripping the mug's sides (sage, like the arms: white discs on
    # the mug front read as eyes, so the hands sit at the edges instead)
    outline_circle(452, 708, 20, 6, SAGE)
    outline_circle(572, 708, 20, 6, SAGE)

    # steam curls rising from the coffee (behind the head's chin):
    # wide slow S-curves, warm tan so they read against body and head
    def steam(x0, phase):
        pts = []
        for y in range(652, 588, -4):
            t = (652 - y) / 64.0
            x = x0 + 14 * math.sin(t * math.pi * 1.6 + phase)
            pts.append((x, y))
        stroke_polyline(pts, 12, (246, 227, 198))

    steam(484, 0.0)
    steam(540, 1.4)

    # head
    outline_ellipse(512, 400, 225, 200, 8, CREAM)

    # headphone ears
    outline_circle(282, 410, 48, 7, CORAL)
    fill_circle(282, 410, 24, CORAL_D)
    outline_circle(742, 410, 48, 7, CORAL)
    fill_circle(742, 410, 24, CORAL_D)

    # antenna with glowing bulb
    fill_circle(512, 140, 52, AMBER_G)
    fill_circle(512, 140, 40, mix(AMBER_G, BG_TOP, 0.45))
    stroke_polyline([(512, 212), (512, 156)], 10, COCOA)
    outline_circle(512, 140, 28, 6, AMBER)
    fill_circle(504, 130, 8, WHITE)

    # face: big glossy eyes
    for ex in (428, 596):
        fill_ellipse(ex, 400, 32, 46, EYE)
        fill_circle(ex - 10, 382, 11, WHITE)
        fill_circle(ex + 9, 416, 5, WHITE)
    # happy raised brows
    stroke_polyline([(400, 332), (428, 324), (456, 332)], 8, COCOA)
    stroke_polyline([(568, 332), (596, 324), (624, 332)], 8, COCOA)
    # open smile with tongue
    fill_half_ellipse_down(512, 478, 34, 26, EYE)
    fill_ellipse(512, 494, 16, 9, TONGUE)
    # blush
    blush = mix(CREAM, CORAL, 0.55)
    fill_ellipse(372, 470, 30, 18, blush)
    fill_ellipse(652, 470, 30, 18, blush)


# ---------------------------------------------------------------- output
def downsample():
    """Box-average the 2x canvas down to 1024x1024 RGB bytes."""
    out = bytearray(W * W * 3)
    for y in range(W):
        r0 = (y * 2) * CW * 3
        r1 = r0 + CW * 3
        for x in range(W):
            i0 = r0 + x * 6
            i1 = r1 + x * 6
            o = (y * W + x) * 3
            out[o] = (buf[i0] + buf[i0 + 3] + buf[i1] + buf[i1 + 3]) >> 2
            out[o + 1] = (buf[i0 + 1] + buf[i0 + 4] + buf[i1 + 1] + buf[i1 + 4]) >> 2
            out[o + 2] = (buf[i0 + 2] + buf[i0 + 5] + buf[i1 + 2] + buf[i1 + 5]) >> 2
    return bytes(out)


def _chunk(kind, data):
    c = struct.pack(">I", len(data)) + kind + data
    return c + struct.pack(">I", zlib.crc32(kind + data) & 0xFFFFFFFF)


def write_png(path, rgb):
    raw = b"".join(b"\x00" + rgb[y * W * 3:(y + 1) * W * 3] for y in range(W))
    ihdr = struct.pack(">IIBBBBB", W, W, 8, 2, 0, 0, 0)
    png = (b"\x89PNG\r\n\x1a\n"
           + _chunk(b"IHDR", ihdr)
           + _chunk(b"IDAT", zlib.compress(raw, 9))
           + _chunk(b"IEND", b""))
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "wb") as f:
        f.write(png)
    return len(png)


def main():
    draw_background()
    draw_robot()
    rgb = downsample()
    n = write_png(OUT_PATH, rgb)
    print("wrote %s (%d bytes, %dx%d)" % (OUT_PATH, n, W, W))


if __name__ == "__main__":
    main()
