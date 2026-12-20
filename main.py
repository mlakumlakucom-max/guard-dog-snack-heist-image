#!/usr/bin/env python3
"""World's Worst Guard Dog: The Snack Heist.

A wordless, original cartoon rendered with a tiny pure-stdlib rasterizer.
No Pillow, no external assets: shapes are scanline-filled into an RGB
framebuffer (supersampled 2x, then box-downsampled) and encoded as PNG
with zlib + struct.
"""

import math
import os
import struct
import zlib

SIZE = 1024
SS = 2                      # supersampling factor for anti-aliasing
W = SIZE * SS
H = SIZE * SS

# ---------------------------------------------------------------- palette
INK = (58, 36, 28)          # warm dark-brown outline
WALL = (250, 222, 168)
WALL_SHADE = (243, 205, 140)
FLOOR = (176, 101, 66)
FLOOR_LINE = (146, 78, 50)
NIGHT = (38, 52, 96)
MOON = (253, 240, 178)
CURTAIN = (214, 84, 84)
COUNTER_TOP = (255, 243, 214)
CABINET = (38, 132, 128)
CABINET_DARK = (28, 104, 102)
HANDLE = (240, 200, 90)
DOG = (250, 214, 150)
DOG_SHADE = (238, 188, 116)
DOG_EAR = (146, 88, 52)
DOG_NOSE = (64, 40, 44)
TONGUE = (244, 120, 140)
CHEEK = (250, 160, 140)
COLLAR = (216, 54, 64)
GOLD = (252, 196, 64)
CAP = (52, 84, 160)
CAP_DARK = (38, 62, 124)
RACCOON = (138, 146, 158)
RACCOON_DARK = (74, 80, 94)
RACCOON_FACE = (232, 236, 240)
SQUIRREL = (232, 122, 54)
SQUIRREL_DARK = (196, 92, 38)
CREAM = (255, 246, 226)
COOKIE = (216, 150, 80)
COOKIE_DARK = (172, 108, 52)
CHOC = (96, 56, 36)
SACK = (120, 168, 92)
SACK_DARK = (92, 136, 68)
CHEESE = (252, 204, 72)
JAR = (168, 216, 228)
BEAM = (255, 226, 128)
WHITE = (255, 255, 255)

fb = bytearray(W * H * 3)


# ---------------------------------------------------------------- raster
def _span(y, x0, x1, color):
    if y < 0 or y >= H:
        return
    if x0 < 0:
        x0 = 0
    if x1 >= W:
        x1 = W - 1
    if x1 < x0:
        return
    i = (y * W + x0) * 3
    fb[i:i + (x1 - x0 + 1) * 3] = bytes(color) * (x1 - x0 + 1)


def rect(x, y, w, h, color):
    x, y, w, h = int(x * SS), int(y * SS), int(w * SS), int(h * SS)
    for yy in range(y, y + h):
        _span(yy, x, x + w - 1, color)


def ellipse(cx, cy, rx, ry, color):
    cx, cy, rx, ry = cx * SS, cy * SS, rx * SS, ry * SS
    y0, y1 = int(cy - ry), int(cy + ry)
    for yy in range(y0, y1 + 1):
        t = (yy - cy) / ry
        if abs(t) >= 1.0:
            continue
        dx = rx * math.sqrt(1.0 - t * t)
        _span(yy, int(cx - dx), int(cx + dx), color)


def ellipse_o(cx, cy, rx, ry, color, ow=5):
    ellipse(cx, cy, rx + ow, ry + ow, INK)
    ellipse(cx, cy, rx, ry, color)


def polygon(pts, color):
    pts = [(x * SS, y * SS) for x, y in pts]
    ys = [p[1] for p in pts]
    y0, y1 = int(min(ys)), int(max(ys))
    n = len(pts)
    for yy in range(y0, y1 + 1):
        nodes = []
        for i in range(n):
            x1, y1p = pts[i]
            x2, y2p = pts[(i + 1) % n]
            if (y1p <= yy < y2p) or (y2p <= yy < y1p):
                nodes.append(x1 + (yy - y1p) / (y2p - y1p) * (x2 - x1))
        nodes.sort()
        for i in range(0, len(nodes) - 1, 2):
            _span(yy, int(nodes[i]), int(nodes[i + 1]), color)


def thick_line(x1, y1, x2, y2, width, color):
    dist = math.hypot(x2 - x1, y2 - y1)
    steps = max(2, int(dist / 3))
    for i in range(steps + 1):
        t = i / steps
        ellipse(x1 + (x2 - x1) * t, y1 + (y2 - y1) * t,
                width / 2, width / 2, color)


def polyline(pts, width, color):
    for i in range(len(pts) - 1):
        thick_line(pts[i][0], pts[i][1], pts[i + 1][0], pts[i + 1][1],
                   width, color)


def polygon_o(pts, color, ow=9):
    polygon(pts, color)
    polyline(pts + [pts[0]], ow, INK)


def rot_ellipse_pts(cx, cy, rx, ry, deg, n=40):
    a = math.radians(deg)
    ca, sa = math.cos(a), math.sin(a)
    pts = []
    for i in range(n):
        t = 2 * math.pi * i / n
        ex, ey = rx * math.cos(t), ry * math.sin(t)
        pts.append((cx + ex * ca - ey * sa, cy + ex * sa + ey * ca))
    return pts


def rot_ellipse(cx, cy, rx, ry, deg, color, ow=0):
    if ow:
        polygon(rot_ellipse_pts(cx, cy, rx + ow, ry + ow, deg), INK)
    polygon(rot_ellipse_pts(cx, cy, rx, ry, deg), color)


def arc(cx, cy, rx, ry, start_deg, end_deg, width, color):
    pts = []
    steps = 28
    for i in range(steps + 1):
        a = math.radians(start_deg + (end_deg - start_deg) * i / steps)
        pts.append((cx + rx * math.cos(a), cy + ry * math.sin(a)))
    polyline(pts, width, color)


def star(cx, cy, r_out, r_in, color, ow=0):
    pts = []
    for i in range(10):
        r = r_out if i % 2 == 0 else r_in
        a = -math.pi / 2 + i * math.pi / 5
        pts.append((cx + r * math.cos(a), cy + r * math.sin(a)))
    if ow:
        polygon_o(pts, color, ow)
    else:
        polygon(pts, color)


def cookie(cx, cy, r, chips=((-.4, -.2), (.3, -.45), (.05, .25),
                              (-.35, .45), (.5, .3))):
    ellipse_o(cx, cy, r, r * 0.92, COOKIE, 4)
    for dx, dy in chips:
        ellipse(cx + dx * r, cy + dy * r, r * 0.16, r * 0.14, CHOC)


# ---------------------------------------------------------------- scene
def draw():
    # ---- kitchen backdrop
    rect(0, 0, SIZE, 760, WALL)
    rect(0, 760, SIZE, SIZE - 760, FLOOR)
    for i in range(6):                       # floor boards
        thick_line(0, 800 + i * 44, SIZE, 800 + i * 44, 4, FLOOR_LINE)
    for x in (120, 420, 700, 940):
        thick_line(x, 760, x - 60, SIZE, 4, FLOOR_LINE)
    rect(0, 748, SIZE, 14, WALL_SHADE)       # skirting

    # window with moon (night-time heist)
    rect(56, 56, 252, 300, INK)
    rect(68, 68, 228, 276, NIGHT)
    ellipse(202, 148, 38, 38, MOON)
    ellipse(186, 136, 32, 32, NIGHT)
    for sx, sy in ((110, 110), (150, 190), (96, 260), (262, 250),
                   (196, 300), (130, 318)):
        star(sx, sy, 9, 4, MOON)
    rect(174, 68, 12, 276, INK)
    rect(68, 196, 228, 12, INK)
    polygon_o([(56, 56), (128, 56), (104, 356), (56, 356)], CURTAIN, 7)
    polygon_o([(308, 56), (236, 56), (260, 356), (308, 356)], CURTAIN, 7)
    rect(44, 348, 276, 18, INK)

    # shelf with jars, top right
    rect(648, 150, 330, 16, DOG_EAR)
    rect(648, 150, 330, 6, INK)
    for jx, jc in ((700, JAR), (786, (250, 190, 120)), (872, JAR)):
        rect(jx - 30, 84, 60, 66, INK)
        rect(jx - 24, 90, 48, 54, jc)
        rect(jx - 32, 74, 64, 14, CURTAIN)
        cookie(jx, 118, 17)
    # hanging pan
    thick_line(560, 60, 560, 110, 8, INK)
    ellipse_o(560, 158, 46, 46, (110, 118, 130), 5)
    ellipse(560, 158, 30, 30, (86, 94, 106))

    # ---- counter (right), the target of the heist
    rect(596, 566, 428, 330, CABINET)
    rect(596, 566, 428, 330, CABINET)  # base
    polygon_o([(576, 536), (1024, 536), (1024, 584), (576, 584)],
              COUNTER_TOP, 8)
    for dx in (640, 790, 920):               # cabinet doors + handles
        rect(dx, 616, 118, 238, CABINET_DARK)
        rect(dx + 8, 624, 102, 222, CABINET)
        ellipse(dx + 59, 648, 26, 8, HANDLE)
    rect(596, 884, 428, 14, INK)

    # snacks on the counter: tipped cookie jar spilling cookies,
    # its lid knocked off beside it
    rot_ellipse(912, 476, 92, 62, -18, JAR, ow=5)
    rot_ellipse(912, 476, 92, 62, -18, JAR)
    polyline([(868, 424), (952, 452)], 7, (120, 184, 204))
    polyline([(856, 456), (940, 484)], 7, (120, 184, 204))
    rot_ellipse(842, 498, 32, 44, -18, (222, 244, 250), ow=5)
    rot_ellipse(842, 498, 18, 30, -18, (150, 200, 218))
    cookie(806, 512, 30)          # cookie halfway out of the jar mouth
    cookie(756, 524, 25)
    ellipse_o(968, 524, 40, 14, CURTAIN, 5)   # fallen lid
    ellipse(968, 518, 16, 8, (240, 130, 130))
    # cupcake the thieves have not reached yet
    for cxp, frost in ((985, (250, 140, 170)),):
        polygon_o([(cxp - 34, 536), (cxp + 34, 536), (cxp + 24, 492),
                   (cxp - 24, 492)], (240, 180, 90), 6)
        ellipse_o(cxp, 486, 36, 24, frost, 5)
        ellipse_o(cxp, 458, 11, 11, COLLAR, 3)

    # ---- flashlight beam: the dog helpfully lights the getaway route
    # across the cabinet front and floor (cast is drawn over it)
    polygon([(398, 692), (716, 796), (800, 976)], BEAM)

    # ================= THE DOG =================
    # tail wagging happily behind
    polyline([(196, 800), (110, 760), (84, 676)], 52, INK)
    polyline([(196, 800), (110, 760), (84, 676)], 38, DOG_SHADE)
    # sitting body
    ellipse_o(360, 700, 196, 218, DOG, 7)
    ellipse(372, 740, 128, 160, CREAM)       # belly
    # haunch + back foot
    ellipse_o(222, 846, 104, 66, DOG_SHADE, 6)
    ellipse_o(300, 912, 96, 34, DOG, 6)
    for tx in (258, 300, 342):
        thick_line(tx, 892, tx, 916, 6, INK)
    # front leg planted proudly
    polyline([(452, 760), (470, 892)], 76, INK)
    polyline([(452, 760), (470, 892)], 60, DOG)
    ellipse_o(486, 912, 74, 32, DOG, 6)
    for tx in (452, 492, 532):
        thick_line(tx, 894, tx, 918, 6, INK)

    # head
    ellipse_o(372, 372, 188, 168, DOG, 7)
    # floppy ears
    rot_ellipse(196, 392, 62, 138, 14, DOG_EAR, ow=6)
    rot_ellipse(548, 392, 62, 138, -14, DOG_EAR, ow=6)
    rot_ellipse(206, 410, 34, 96, 14, (172, 112, 68))
    rot_ellipse(538, 410, 34, 96, -14, (172, 112, 68))
    # muzzle
    ellipse_o(372, 452, 112, 84, CREAM, 6)
    ellipse_o(372, 414, 46, 34, DOG_NOSE, 4)
    ellipse(356, 402, 14, 9, (150, 120, 128))
    # huge dopey grin, tongue lolling out
    arc(372, 448, 78, 58, 15, 165, 11, INK)
    rot_ellipse(430, 522, 34, 58, -16, TONGUE, ow=5)
    thick_line(424, 486, 438, 548, 6, (214, 84, 110))
    # blissfully closed eyes + raised brows (pure clueless pride)
    arc(288, 348, 40, 30, 180, 360, 12, INK)
    arc(456, 348, 40, 30, 180, 360, 12, INK)
    arc(288, 300, 42, 24, 200, 340, 9, DOG_EAR)
    arc(456, 300, 42, 24, 200, 340, 9, DOG_EAR)
    ellipse(252, 440, 34, 20, CHEEK)
    ellipse(492, 440, 34, 20, CHEEK)
    # guard cap, tilted jauntily, with a star badge
    polygon_o([(252, 252), (492, 252), (462, 158), (282, 158)], CAP, 8)
    ellipse_o(372, 262, 158, 30, CAP_DARK, 6)
    star(372, 206, 30, 13, GOLD, ow=4)
    ellipse_o(372, 150, 20, 16, GOLD, 4)

    # collar with star badge (a guard dog, allegedly)
    arc(372, 512, 150, 92, 25, 155, 34, INK)
    arc(372, 512, 150, 92, 25, 155, 22, COLLAR)
    star(372, 612, 34, 15, GOLD, ow=5)

    # helping paw: stretched out, boosting the raccoon onto the counter
    polyline([(500, 640), (618, 540)], 78, INK)
    polyline([(500, 640), (618, 540)], 62, DOG)
    ellipse_o(640, 528, 58, 40, DOG, 6)
    for tx in (612, 648, 682):
        thick_line(tx, 500, tx + 6, 528, 6, INK)

    # other paw holds a flashlight aimed down the getaway route
    polyline([(250, 660), (322, 692)], 72, INK)
    polyline([(250, 660), (322, 692)], 56, DOG)
    polygon_o([(306, 646), (394, 676), (378, 738), (296, 712)],
              (90, 96, 110), 7)
    thick_line(330, 658, 318, 720, 8, (64, 70, 84))
    rot_ellipse(392, 708, 20, 34, 24, GOLD, ow=5)
    ellipse_o(322, 700, 44, 36, DOG, 6)

    # ================= THE RACCOON =================
    # big striped tail curling up on the side away from the loot sack,
    # so the rings stay visible against the wall
    polyline([(624, 462), (566, 402), (556, 312), (592, 244)], 74, INK)
    polyline([(624, 462), (566, 402), (556, 312), (592, 244)], 58, RACCOON)
    for tx, ty in ((574, 392), (558, 322), (578, 262)):
        ellipse(tx, ty, 28, 19, RACCOON_DARK)
    # body, standing on the dog's paw / counter edge
    ellipse_o(686, 420, 84, 96, RACCOON, 6)
    ellipse(676, 448, 52, 64, RACCOON_FACE)
    # feet
    ellipse_o(640, 516, 36, 18, RACCOON_DARK, 5)
    ellipse_o(724, 516, 36, 18, RACCOON_DARK, 5)
    # loot sack slung over the shoulder, bulging with cookies
    ellipse_o(772, 356, 74, 88, SACK, 6)
    ellipse(748, 318, 34, 44, SACK_DARK)
    cookie(742, 272, 30)
    cookie(796, 262, 26)
    thick_line(724, 300, 700, 380, 16, SACK_DARK)
    # head with bandit mask
    ellipse_o(672, 292, 78, 70, RACCOON, 6)
    polygon_o([(612, 252), (640, 196), (668, 240)], RACCOON, 6)
    polygon_o([(700, 240), (730, 196), (756, 254)], RACCOON, 6)
    polygon([(624, 238), (642, 214), (656, 238)], (250, 190, 190))
    polygon([(714, 238), (730, 214), (744, 240)], (250, 190, 190))
    ellipse(672, 316, 52, 40, RACCOON_FACE)
    rot_ellipse(672, 282, 74, 30, 0, RACCOON_DARK)   # mask band
    ellipse(640, 282, 15, 17, WHITE)
    ellipse(704, 282, 15, 17, WHITE)
    ellipse(646, 286, 8, 9, INK)
    ellipse(710, 286, 8, 9, INK)
    ellipse(648, 282, 3, 3, WHITE)
    ellipse(712, 282, 3, 3, WHITE)
    ellipse_o(672, 322, 16, 12, DOG_NOSE, 3)
    arc(672, 326, 34, 24, 20, 160, 8, INK)           # smug grin
    # arms: one hugging a giant cookie, one giving a thumbs-up
    polyline([(628, 400), (566, 448)], 44, INK)
    polyline([(628, 400), (566, 448)], 32, RACCOON)
    cookie(548, 470, 52)
    ellipse_o(592, 440, 24, 20, RACCOON_DARK, 4)
    polyline([(736, 392), (806, 330)], 44, INK)
    polyline([(736, 392), (806, 330)], 32, RACCOON)
    ellipse_o(816, 318, 26, 24, RACCOON_DARK, 4)
    thick_line(822, 300, 828, 268, 20, INK)
    thick_line(822, 300, 828, 268, 13, RACCOON_DARK)

    # ================= THE SQUIRREL (getaway) =================
    # huge tail
    rot_ellipse(918, 742, 66, 128, 24, SQUIRREL_DARK, ow=6)
    rot_ellipse(906, 756, 38, 92, 24, SQUIRREL)
    # body leaning into a run
    rot_ellipse(822, 838, 86, 62, -18, SQUIRREL, ow=6)
    ellipse(806, 856, 48, 36, CREAM)
    # legs mid-scamper: one reaching forward, one kicked back
    polyline([(788, 884), (736, 918)], 40, INK)
    polyline([(788, 884), (736, 918)], 28, SQUIRREL)
    ellipse_o(720, 926, 36, 18, SQUIRREL_DARK, 4)
    polyline([(866, 872), (928, 862)], 40, INK)
    polyline([(866, 872), (928, 862)], 28, SQUIRREL)
    rot_ellipse(946, 858, 36, 18, -12, SQUIRREL_DARK, ow=4)
    # head
    ellipse_o(748, 772, 58, 52, SQUIRREL, 6)
    polygon_o([(712, 736), (706, 680), (740, 722)], SQUIRREL, 6)
    polygon_o([(756, 724), (772, 672), (792, 726)], SQUIRREL, 6)
    ellipse(724, 796, 34, 26, CREAM)
    ellipse(730, 762, 13, 15, WHITE)
    ellipse(726, 766, 7, 8, INK)
    ellipse(728, 762, 3, 3, WHITE)
    ellipse_o(700, 790, 12, 9, DOG_NOSE, 3)
    arc(716, 792, 24, 18, 30, 150, 7, INK)
    ellipse(762, 800, 16, 11, CHEEK)
    # arms clutching a stack of stolen cookies
    cookie(664, 856, 40)
    cookie(664, 812, 40)
    cookie(664, 768, 40)
    polyline([(742, 822), (688, 838)], 36, INK)
    polyline([(742, 822), (688, 838)], 25, SQUIRREL)
    ellipse_o(684, 840, 20, 17, SQUIRREL_DARK, 4)

    # crumb trail across the floor
    for cxp, cyp, r in ((596, 936, 13), (648, 958, 10), (556, 972, 9),
                        (700, 930, 8), (618, 990, 8)):
        cookie(cxp, cyp, r, chips=((0, 0), (.4, .3)))
    # sparkle of a job well done
    star(88, 530, 22, 9, GOLD)
    star(540, 120, 18, 8, GOLD)
    star(120, 600, 15, 6, GOLD)


# ---------------------------------------------------------------- output
def downsample():
    out = bytearray(SIZE * SIZE * 3)
    row = W * 3
    for y in range(SIZE):
        r0 = (2 * y) * row
        r1 = r0 + row
        o = y * SIZE * 3
        for x in range(SIZE):
            i0 = r0 + x * 6
            i1 = r1 + x * 6
            out[o] = (fb[i0] + fb[i0 + 3] + fb[i1] + fb[i1 + 3]) >> 2
            out[o + 1] = (fb[i0 + 1] + fb[i0 + 4] + fb[i1 + 1] +
                          fb[i1 + 4]) >> 2
            out[o + 2] = (fb[i0 + 2] + fb[i0 + 5] + fb[i1 + 2] +
                          fb[i1 + 5]) >> 2
            o += 3
    return bytes(out)


def write_png(path, rgb):
    def chunk(tag, data):
        c = struct.pack(">I", len(data)) + tag + data
        return c + struct.pack(">I", zlib.crc32(tag + data) & 0xFFFFFFFF)

    raw = bytearray()
    stride = SIZE * 3
    for y in range(SIZE):
        raw.append(0)
        raw += rgb[y * stride:(y + 1) * stride]
    png = (b"\x89PNG\r\n\x1a\n"
           + chunk(b"IHDR", struct.pack(">IIBBBBB", SIZE, SIZE, 8, 2,
                                        0, 0, 0))
           + chunk(b"IDAT", zlib.compress(bytes(raw), 9))
           + chunk(b"IEND", b""))
    with open(path, "wb") as f:
        f.write(png)


def main():
    draw()
    out_dir = os.environ.get("MAKEFUN_OUTPUT_DIR") or os.path.join(
        os.path.dirname(os.path.abspath(__file__)), "out")
    os.makedirs(out_dir, exist_ok=True)
    write_png(os.path.join(out_dir, "entry.png"), downsample())


if __name__ == "__main__":
    main()
