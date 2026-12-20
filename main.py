#!/usr/bin/env python3
"""Wordless scene: a reindeer draped over the sleigh rail like laundry,
Santa hat pulled down as an eye mask, one harness strap buckled and the
other dangling, while Santa waits with folded arms. Stdlib only."""
import math
import os
import struct
import zlib

W = H = 1024
OUT = os.path.join(os.environ.get("MAKEFUN_OUTPUT_DIR", "/output"), "entry.png")
px = bytearray(W * H * 3)

# palette
INK = (38, 28, 52)
NAVY = (24, 34, 84)
TEAL = (28, 82, 104)
MOON = (255, 238, 190)
SNOW = (238, 244, 255)
SNOW_SH = (178, 205, 240)
PINE = (18, 64, 70)
BROWN = (166, 102, 58)
BROWN_D = (122, 68, 38)
CREAM = (246, 214, 168)
TAN = (222, 178, 118)
RED = (205, 42, 48)
RED_D = (150, 26, 40)
GOLD = (246, 186, 62)
GREEN = (38, 132, 84)
PINK = (244, 138, 150)
WHITE = (255, 252, 244)
SKIN = (250, 196, 158)


def blend(x, y, col, a):
    if a <= 0 or x < 0 or y < 0 or x >= W or y >= H:
        return
    if a > 1:
        a = 1
    i = (y * W + x) * 3
    px[i] = int(px[i] * (1 - a) + col[0] * a)
    px[i + 1] = int(px[i + 1] * (1 - a) + col[1] * a)
    px[i + 2] = int(px[i + 2] * (1 - a) + col[2] * a)


def paint(bbox, sdf, col):
    x0, y0, x1, y1 = [int(v) for v in bbox]
    for y in range(max(0, y0), min(H, y1 + 1)):
        for x in range(max(0, x0), min(W, x1 + 1)):
            d = sdf(x + 0.5, y + 0.5)
            if d < 1.0:
                blend(x, y, col, 0.5 - d if d > -0.5 else 1.0)


def ellipse(cx, cy, rx, ry, col, ang=0.0, outline=0):
    if outline:
        ellipse(cx, cy, rx + outline, ry + outline, INK, ang)
    ca, sa = math.cos(ang), math.sin(ang)
    r = max(rx, ry) + 3

    def sdf(x, y):
        dx, dy = x - cx, y - cy
        u = (dx * ca + dy * sa) / rx
        v = (-dx * sa + dy * ca) / ry
        return (math.sqrt(u * u + v * v) - 1.0) * min(rx, ry)

    paint((cx - r, cy - r, cx + r, cy + r), sdf, col)


def circle(cx, cy, r, col, outline=0):
    ellipse(cx, cy, r, r, col, 0, outline)


def seg_dist(x, y, ax, ay, bx, by):
    vx, vy = bx - ax, by - ay
    t = max(0.0, min(1.0, ((x - ax) * vx + (y - ay) * vy) / (vx * vx + vy * vy)))
    return math.hypot(x - (ax + t * vx), y - (ay + t * vy))


def capsule(ax, ay, bx, by, w, col, outline=0):
    if outline:
        capsule(ax, ay, bx, by, w + outline * 2, INK)
    r = w / 2 + 3
    paint((min(ax, bx) - r, min(ay, by) - r, max(ax, bx) + r, max(ay, by) + r),
          lambda x, y: seg_dist(x, y, ax, ay, bx, by) - w / 2, col)


def polyline(pts, w, col, outline=0):
    if outline:
        for (ax, ay), (bx, by) in zip(pts, pts[1:]):
            capsule(ax, ay, bx, by, w + outline * 2, INK)
    for (ax, ay), (bx, by) in zip(pts, pts[1:]):
        capsule(ax, ay, bx, by, w, col)


def polygon(pts, col, outline=0):
    if outline:
        # fatten by stroking the closed outline first
        polyline(pts + [pts[0]], outline * 2, INK)
    xs = [p[0] for p in pts]
    ys = [p[1] for p in pts]

    def sdf(x, y):
        inside = False
        dmin = 1e9
        n = len(pts)
        for i in range(n):
            ax, ay = pts[i]
            bx, by = pts[(i + 1) % n]
            dmin = min(dmin, seg_dist(x, y, ax, ay, bx, by))
            if (ay > y) != (by > y) and x < (bx - ax) * (y - ay) / (by - ay) + ax:
                inside = not inside
        return -dmin if inside else dmin

    paint((min(xs) - 3, min(ys) - 3, max(xs) + 3, max(ys) + 3), sdf, col)


def arc(cx, cy, r, a0, a1, w, col):
    def sdf(x, y):
        ang = math.atan2(y - cy, x - cx)
        # distance to arc: radial if angle in range else to an endpoint
        lo, hi = a0, a1
        while ang < lo:
            ang += 2 * math.pi
        if lo <= ang <= hi:
            return abs(math.hypot(x - cx, y - cy) - r) - w / 2
        ex0, ey0 = cx + r * math.cos(a0), cy + r * math.sin(a0)
        ex1, ey1 = cx + r * math.cos(a1), cy + r * math.sin(a1)
        return min(math.hypot(x - ex0, y - ey0), math.hypot(x - ex1, y - ey1)) - w / 2

    paint((cx - r - w, cy - r - w, cx + r + w, cy + r + w), sdf, col)


def bez(p0, p1, p2, n=24):
    pts = []
    for i in range(n + 1):
        t = i / n
        pts.append(((1 - t) ** 2 * p0[0] + 2 * (1 - t) * t * p1[0] + t * t * p2[0],
                    (1 - t) ** 2 * p0[1] + 2 * (1 - t) * t * p1[1] + t * t * p2[1]))
    return pts


def background():
    for y in range(H):
        t = y / H
        if t < 0.72:
            k = t / 0.72
            col = tuple(int(NAVY[i] + (TEAL[i] - NAVY[i]) * k) for i in range(3))
        else:
            col = SNOW
        i = y * W * 3
        px[i:i + W * 3] = bytes(col) * W
    # stars
    for i in range(150):
        x = (i * 173 + 41) % W
        y = (i * 271 + 17) % 620
        r = 2 + (i % 3)
        if math.hypot(x - 852, y - 148) > 130:
            circle(x, y, r, (255, 246, 210))
            if i % 9 == 0:
                capsule(x - 9, y, x + 9, y, 3, (255, 246, 210))
                capsule(x, y - 9, x, y + 9, 3, (255, 246, 210))
    # moon with sleepy crescent shadow
    circle(852, 148, 92, MOON, outline=5)
    circle(818, 122, 16, (238, 214, 158))
    circle(884, 182, 12, (238, 214, 158))
    circle(868, 104, 9, (238, 214, 158))
    # pine silhouettes
    for bx, s in [(40, 1.0), (150, 0.7), (905, 0.85), (985, 1.1), (760, 0.55)]:
        polygon([(bx, 760), (bx + 55 * s, 560), (bx + 110 * s, 760)], PINE)
        polygon([(bx + 12 * s, 660), (bx + 55 * s, 500), (bx + 98 * s, 660)], PINE)
        capsule(bx + 55 * s, 750, bx + 55 * s, 800, 14 * s, (70, 44, 34))
    # snow mounds + shadows
    ellipse(512, 1010, 760, 300, SNOW)
    ellipse(470, 918, 430, 58, SNOW_SH)
    ellipse(880, 905, 150, 34, SNOW_SH)
    ellipse(180, 850, 210, 40, (214, 230, 252))


def sleigh():
    # runner
    polyline(bez((120, 892), (480, 930), (800, 884)) +
             bez((800, 884), (900, 868), (892, 782))[1:], 17, GOLD, outline=5)
    capsule(300, 822, 330, 898, 16, GOLD, outline=4)
    capsule(640, 812, 660, 892, 16, GOLD, outline=4)
    # gift sack + presents peeking above the reindeer's back
    ellipse(712, 420, 112, 126, GREEN, ang=0.25, outline=7)
    polygon([(648, 342), (724, 300), (758, 368), (672, 398)], (44, 154, 96), outline=6)
    polygon([(556, 360), (652, 332), (668, 422), (578, 448)], (232, 84, 96), outline=6)
    capsule(612, 346, 626, 436, 14, GOLD)
    polygon([(726, 328), (806, 352), (786, 434), (708, 408)], (70, 120, 210), outline=6)
    capsule(766, 340, 748, 422, 13, GOLD)
    # sleigh body: big red hull with curled prow (right)
    polygon([(196, 648), (760, 612), (724, 812), (300, 838), (214, 764)], RED, outline=8)
    ellipse(478, 640, 292, 62, RED_D, ang=-0.04)
    ellipse(478, 626, 292, 54, (232, 76, 76), ang=-0.04)
    arc(786, 648, 74, -2.4, 1.15, 44, RED)
    arc(786, 648, 74, -2.4, 1.15, 44, RED)
    circle(800, 586, 30, GOLD, outline=6)
    # gold trim + holly dots on hull
    polyline(bez((240, 760), (480, 806), (700, 748)), 13, GOLD)
    for hx, hy in [(330, 742), (470, 772), (600, 756)]:
        circle(hx, hy, 15, GREEN, outline=4)
        circle(hx + 20, hy - 8, 10, (226, 52, 60), outline=3)
    # lantern hanging at prow, clear of Santa
    capsule(736, 612, 752, 662, 8, INK)
    ellipse(756, 704, 50, 50, (255, 214, 110))  # glow
    polygon([(732, 670), (780, 670), (772, 742), (740, 742)], GOLD, outline=6)
    ellipse(756, 706, 16, 23, (255, 240, 180))


def santa():
    # waiting at right: folded arms, one boot tapping
    capsule(902, 742, 898, 862, 44, RED_D, outline=6)      # legs
    capsule(946, 742, 972, 838, 44, RED_D, outline=6)
    ellipse(884, 876, 42, 20, INK)                          # planted boot
    ellipse(986, 842, 42, 20, INK, ang=-0.5)                # tapping boot raised
    arc(972, 892, 52, 0.25, 1.25, 8, (120, 150, 205))      # tap motion
    arc(972, 892, 82, 0.35, 1.1, 8, (120, 150, 205))
    ellipse(924, 646, 86, 128, RED, outline=8)              # coat
    capsule(924, 560, 924, 742, 26, WHITE)                  # coat trim
    capsule(856, 700, 952, 700, 30, INK)                    # belt
    polygon([(908, 684), (942, 684), (942, 716), (908, 716)], GOLD, outline=4)
    capsule(862, 606, 966, 660, 42, RED, outline=6)         # folded arms
    capsule(966, 606, 862, 660, 42, RED_D, outline=6)
    circle(862, 662, 22, WHITE, outline=5)
    circle(966, 662, 22, WHITE, outline=5)
    circle(924, 492, 66, SKIN, outline=7)                   # head
    ellipse(924, 552, 66, 58, WHITE)                        # beard
    ellipse(924, 522, 52, 30, SKIN)
    circle(900, 500, 9, INK)                                # eyes, unimpressed
    circle(948, 500, 9, INK)
    capsule(884, 478, 912, 486, 9, WHITE)                   # brows angled
    capsule(964, 478, 936, 486, 9, WHITE)
    circle(924, 524, 13, PINK, outline=3)                   # nose
    arc(924, 566, 24, 3.5, 5.9, 8, (150, 90, 80))           # flat mouth in beard
    # no hat: the reindeer is wearing it as an eye mask. Bald head, hair puffs.
    circle(866, 478, 21, WHITE, outline=5)
    circle(982, 478, 21, WHITE, outline=5)
    arc(924, 486, 62, 3.6, 5.8, 10, WHITE)


def antler(base, pts, w=26):
    polyline(pts, w, TAN, outline=6)
    # tines
    for (ax, ay), (bx, by) in [((pts[1]), (pts[1][0] - 52, pts[1][1] - 66)),
                               ((pts[2]), (pts[2][0] - 18, pts[2][1] - 84)),
                               ((pts[2]), (pts[2][0] + 62, pts[2][1] - 58))]:
        capsule(ax, ay, bx, by, w - 7, TAN, outline=5)


def reindeer():
    # hind leg dangling behind hull first
    polyline([(648, 640), (668, 760), (646, 852)], 56, BROWN_D, outline=7)
    ellipse(642, 866, 40, 24, INK, ang=0.3)
    # body draped horizontally over the rail, filling the frame
    ellipse(486, 532, 318, 140, BROWN, ang=-0.07, outline=9)
    ellipse(486, 612, 250, 72, CREAM, ang=-0.07)              # belly spilling over rail
    ellipse(430, 470, 220, 62, (188, 122, 72), ang=-0.07)    # back highlight
    # spots
    for sx, sy, sr in [(560, 492, 20), (650, 530, 15), (478, 512, 13)]:
        ellipse(sx, sy, sr, sr * 0.7, CREAM, ang=-0.2)
    # fluffy tail up at the right end, clear of Santa
    circle(764, 440, 36, CREAM, outline=7)
    circle(788, 472, 25, WHITE, outline=6)
    # front legs dangling limp over the hull, hooves swinging
    polyline([(316, 640), (296, 768), (322, 856)], 60, BROWN, outline=7)
    ellipse(330, 872, 44, 25, INK, ang=0.25)
    polyline([(428, 656), (452, 776), (430, 858)], 60, BROWN_D, outline=7)
    ellipse(428, 874, 44, 25, INK, ang=-0.2)
    arc(322, 872, 66, 0.4, 1.35, 8, (120, 150, 205))        # sway motion
    arc(428, 874, 66, 1.8, 2.7, 8, (120, 150, 205))
    # neck drooping down-left to the huge hanging head
    capsule(268, 566, 238, 690, 132, BROWN, outline=8)
    # antlers drooping (drawn before head so bases tuck in)
    antler((210, 600), [(210, 600), (150, 492), (118, 386), (150, 300)])
    antler((316, 588), [(316, 588), (330, 470), (392, 382), (468, 352)])
    # ear flopped sideways
    ellipse(368, 646, 66, 30, BROWN_D, ang=0.75, outline=6)
    ellipse(372, 650, 38, 16, PINK, ang=0.75)
    # huge head, tilted, muzzle down-left
    ellipse(238, 712, 158, 126, BROWN, ang=0.42, outline=9)
    ellipse(150, 796, 96, 70, CREAM, ang=0.42, outline=7)   # muzzle
    circle(92, 828, 38, (226, 44, 56), outline=7)           # glowing nose, dimmed by sleep
    circle(80, 814, 12, (255, 150, 150))
    ellipse(150, 856, 26, 17, (90, 44, 44), ang=0.3)        # open snoring mouth
    ellipse(168, 884, 20, 30, PINK, ang=0.25, outline=4)    # tongue lolling out
    circle(286, 776, 30, (244, 160, 140))                   # blush
    # Santa hat pulled down as an eye mask
    capsule(128, 672, 352, 602, 92, RED, outline=8)
    capsule(140, 700, 356, 632, 34, WHITE, outline=5)       # white trim under mask
    polygon([(296, 572), (388, 538), (376, 624), (306, 640)], RED_D, outline=6)  # floppy hat tip
    circle(392, 546, 29, WHITE, outline=6)                  # pompom on the tip
    # closed eyelid peeking below the trim + lashes
    arc(214, 716, 40, 0.25, 2.85, 11, INK)
    capsule(182, 740, 168, 762, 8, INK)
    capsule(214, 752, 210, 776, 8, INK)
    capsule(246, 740, 256, 762, 8, INK)
    # harness: one strap buckled round the chest...
    polyline(bez((372, 408), (322, 548), (392, 682)), 42, RED, outline=6)
    for bx, by in [(352, 452), (336, 548), (362, 640)]:
        circle(bx, by, 19, GOLD, outline=5)                 # bells on the buckled strap
        capsule(bx - 10, by + 6, bx + 10, by + 6, 5, INK)
    polygon([(384, 676), (438, 664), (446, 716), (392, 728)], GOLD, outline=6)  # buckle
    polygon([(400, 686), (424, 682), (428, 706), (404, 710)], RED_D)
    # ...the other strap unbuckled, dangling and swinging free
    polyline(bez((560, 640), (612, 760), (556, 856)), 34, RED, outline=6)
    polygon([(522, 848), (590, 848), (590, 912), (522, 912)], GOLD, outline=6)  # loose buckle
    polygon([(540, 864), (572, 864), (572, 896), (540, 896)], SNOW)
    circle(596, 742, 18, GOLD, outline=5)
    arc(556, 880, 84, 0.5, 1.5, 8, (120, 150, 205))
    # collar bells at the neck
    for bx, by in [(300, 636), (338, 612)]:
        circle(bx, by, 17, GOLD, outline=5)
    # snore puffs drifting up from the muzzle (filled clouds, no letters)
    for cx, cy, r in [(56, 712, 22), (48, 620, 30), (64, 514, 40)]:
        circle(cx, cy, r, (222, 238, 255), outline=4)
        circle(cx + r * 0.8, cy + r * 0.35, r * 0.62, (222, 238, 255), outline=4)
        circle(cx + r * 0.8, cy + r * 0.35, r * 0.62, (222, 238, 255))
    # dream bubble with a carrot, clear of the antlers
    circle(118, 238, 64, (240, 248, 255), outline=5)
    circle(66, 322, 19, (240, 248, 255), outline=4)
    circle(92, 290, 12, (240, 248, 255), outline=4)
    polygon([(94, 202), (128, 202), (111, 284)], (240, 128, 44), outline=5)
    capsule(111, 202, 94, 172, 11, GREEN)
    capsule(111, 202, 114, 168, 11, GREEN)
    capsule(111, 202, 134, 176, 11, GREEN)


def write_png(path):
    raw = b"".join(b"\x00" + bytes(px[y * W * 3:(y + 1) * W * 3]) for y in range(H))

    def chunk(tag, data):
        c = struct.pack(">I", len(data)) + tag + data
        return c + struct.pack(">I", zlib.crc32(tag + data) & 0xFFFFFFFF)

    png = (b"\x89PNG\r\n\x1a\n"
           + chunk(b"IHDR", struct.pack(">IIBBBBB", W, H, 8, 2, 0, 0, 0))
           + chunk(b"IDAT", zlib.compress(raw, 9))
           + chunk(b"IEND", b""))
    os.makedirs(os.path.dirname(path) or ".", exist_ok=True)
    with open(path, "wb") as f:
        f.write(png)


def main():
    background()
    sleigh()
    santa()
    reindeer()
    write_png(OUT)


if __name__ == "__main__":
    main()
