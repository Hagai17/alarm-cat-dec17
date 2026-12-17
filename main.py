#!/usr/bin/env python3
"""World's worst alarm clock vs an impossibly sleepy orange cat.

Stdlib-only cartoon renderer: own raster buffer, 2x supersampling,
zlib PNG encoder. No text anywhere in the picture.
"""
import math
import os
import struct
import zlib

W = H = 1000
SS = 2
OUT = os.environ.get("ENTRY_OUTPUT", "/output/entry.png")

INK = (74, 44, 36)
CREAM = (255, 243, 214)
WALL_T, WALL_B = (255, 226, 182), (255, 201, 150)
FLOOR = (198, 130, 86)
FLOOR_D = (172, 106, 68)
RUG, RUG2 = (92, 156, 158), (242, 203, 122)
CAT, CAT_D, CAT_L = (247, 150, 62), (212, 102, 36), (255, 206, 142)
PINK = (244, 130, 140)
RED, RED_D = (226, 74, 62), (176, 44, 42)
GOLD, GOLD_D = (250, 190, 64), (212, 142, 32)
TEAL = (44, 136, 150)
SKY, SUN = (166, 219, 240), (255, 214, 84)
WHITE = (255, 252, 244)
SWEAT = (104, 188, 236)
SHADOW = (78, 128, 130)


class Canvas:
    def __init__(self):
        self.w, self.h = W * SS, H * SS
        self.px = bytearray(self.w * self.h * 3)

    def put(self, x, y, c):
        if 0 <= x < self.w and 0 <= y < self.h:
            i = (y * self.w + x) * 3
            self.px[i:i + 3] = bytes(c)

    def span(self, y, xa, xb, c):
        if 0 <= y < self.h:
            xa = max(0, xa); xb = min(self.w - 1, xb)
            if xb >= xa:
                i = (y * self.w + xa) * 3
                self.px[i:i + (xb - xa + 1) * 3] = bytes(c) * (xb - xa + 1)

    def rect(self, x0, y0, x1, y1, c):
        for y in range(int(y0 * SS), int(y1 * SS)):
            self.span(y, int(x0 * SS), int(x1 * SS) - 1, c)

    def vgrad(self, x0, y0, x1, y1, top, bot):
        for yi in range(int(y0 * SS), int(y1 * SS)):
            t = (yi / SS - y0) / max(1, y1 - y0)
            c = tuple(int(top[k] + (bot[k] - top[k]) * t) for k in range(3))
            for x in range(int(x0 * SS), int(x1 * SS)):
                self.put(x, yi, c)

    def ellipse(self, cx, cy, rx, ry, c, rot=0.0):
        # row spans: solve (u/rx)^2+(v/ry)^2<=1 as a quadratic in dx per row
        ca, sa = math.cos(rot), math.sin(rot)
        r = max(rx, ry) + 2
        A = (ca / rx) ** 2 + (sa / ry) ** 2
        for yi in range(int((cy - r) * SS), int((cy + r) * SS) + 1):
            dy = yi / SS - cy
            B = 2 * dy * (ca * sa / rx ** 2 - sa * ca / ry ** 2)
            C = (dy * sa / rx) ** 2 + (dy * ca / ry) ** 2 - 1
            disc = B * B - 4 * A * C
            if disc < 0:
                continue
            sq = math.sqrt(disc)
            xa = cx + (-B - sq) / (2 * A)
            xb = cx + (-B + sq) / (2 * A)
            self.span(yi, int(xa * SS), int(xb * SS), c)

    def disc(self, cx, cy, r, c):
        self.ellipse(cx, cy, r, r, c)

    def poly(self, pts, c):
        ys = [p[1] for p in pts]
        for yi in range(int(min(ys) * SS), int(max(ys) * SS) + 1):
            y = yi / SS
            nodes = []
            for i in range(len(pts)):
                x1, y1 = pts[i]
                x2, y2 = pts[(i + 1) % len(pts)]
                if (y1 <= y < y2) or (y2 <= y < y1):
                    nodes.append(x1 + (y - y1) / (y2 - y1) * (x2 - x1))
            nodes.sort()
            for i in range(0, len(nodes) - 1, 2):
                for xi in range(int(nodes[i] * SS), int(nodes[i + 1] * SS) + 1):
                    self.put(xi, yi, c)

    def line(self, x1, y1, x2, y2, c, wdt):
        r = wdt / 2
        steps = max(1, int(math.hypot(x2 - x1, y2 - y1) / max(1.5, r * 0.55)))
        for i in range(steps + 1):
            t = i / steps
            self.disc(x1 + (x2 - x1) * t, y1 + (y2 - y1) * t, r, c)

    def arc(self, cx, cy, r, a0, a1, c, wdt, ry=None):
        ry = r if ry is None else ry
        steps = max(24, int(abs(a1 - a0) * max(r, ry) / 3))
        prev = None
        for i in range(steps + 1):
            a = a0 + (a1 - a0) * i / steps
            p = (cx + math.cos(a) * r, cy + math.sin(a) * ry)
            if prev:
                self.line(prev[0], prev[1], p[0], p[1], c, wdt)
            prev = p

    def bez(self, p0, p1, p2, p3, c, wdt):
        prev = None
        for i in range(61):
            t = i / 60
            mt = 1 - t
            x = (mt ** 3 * p0[0] + 3 * mt * mt * t * p1[0]
                 + 3 * mt * t * t * p2[0] + t ** 3 * p3[0])
            y = (mt ** 3 * p0[1] + 3 * mt * mt * t * p1[1]
                 + 3 * mt * t * t * p2[1] + t ** 3 * p3[1])
            if prev:
                self.line(prev[0], prev[1], x, y, c, wdt)
            prev = (x, y)

    def outlined_ellipse(self, cx, cy, rx, ry, fill, rot=0.0, ow=7):
        self.ellipse(cx, cy, rx + ow, ry + ow, INK, rot)
        self.ellipse(cx, cy, rx, ry, fill, rot)

    def rrect(self, x0, y0, x1, y1, r, c):
        self.rect(x0 + r, y0, x1 - r, y1, c)
        self.rect(x0, y0 + r, x1, y1 - r, c)
        for cx, cy in ((x0 + r, y0 + r), (x1 - r, y0 + r),
                       (x0 + r, y1 - r), (x1 - r, y1 - r)):
            self.disc(cx, cy, r, c)

    def drop(self, cx, cy, s, c):
        self.poly([(cx, cy - s * 1.7), (cx - s * 0.75, cy + s * 0.3),
                   (cx + s * 0.75, cy + s * 0.3)], c)
        self.disc(cx, cy + s * 0.35, s * 0.78, c)
        self.disc(cx - s * 0.28, cy + s * 0.1, s * 0.22, WHITE)

    def save(self, path):
        raw = bytearray()
        for y in range(H):
            raw.append(0)
            for x in range(W):
                acc = [0, 0, 0]
                for dy in range(SS):
                    base = ((y * SS + dy) * self.w + x * SS) * 3
                    for dx in range(SS):
                        i = base + dx * 3
                        acc[0] += self.px[i]
                        acc[1] += self.px[i + 1]
                        acc[2] += self.px[i + 2]
                raw += bytes(v // (SS * SS) for v in acc)

        def chunk(tag, data):
            return (struct.pack(">I", len(data)) + tag + data
                    + struct.pack(">I", zlib.crc32(tag + data) & 0xFFFFFFFF))

        png = (b"\x89PNG\r\n\x1a\n"
               + chunk(b"IHDR", struct.pack(">IIBBBBB", W, H, 8, 2, 0, 0, 0))
               + chunk(b"IDAT", zlib.compress(bytes(raw), 9))
               + chunk(b"IEND", b""))
        os.makedirs(os.path.dirname(os.path.abspath(path)), exist_ok=True)
        with open(path, "wb") as f:
            f.write(png)


def background(cv):
    cv.vgrad(0, 0, W, 760, WALL_T, WALL_B)
    cv.rect(0, 760, W, H, FLOOR)
    for x in range(-200, 1200, 170):            # floor boards
        cv.line(x, 1000, x + 130, 760, FLOOR_D, 5)
    cv.line(0, 760, W, 760, INK, 6)
    # window with morning sun, top right
    cv.rrect(700, 56, 952, 330, 26, INK)
    cv.rrect(714, 70, 938, 316, 18, SKY)
    for a in range(8):                          # sun rays
        ang = a * math.pi / 4
        cv.line(856 + math.cos(ang) * 58, 150 + math.sin(ang) * 58,
                856 + math.cos(ang) * 82, 150 + math.sin(ang) * 82, GOLD, 11)
    cv.disc(856, 150, 52, SUN)
    cv.disc(856, 150, 52, SUN)
    cv.arc(856, 150, 52, 0, math.tau, GOLD_D, 5)
    cv.ellipse(772, 262, 58, 24, WHITE)         # cloud
    cv.ellipse(812, 246, 42, 26, WHITE)
    cv.line(826, 70, 826, 316, INK, 9)          # frame cross
    cv.line(714, 196, 938, 196, INK, 9)
    cv.poly([(700, 56), (762, 56), (742, 330), (700, 330)], TEAL)   # curtains
    cv.poly([(952, 56), (900, 56), (916, 330), (952, 330)], TEAL)
    cv.line(742, 330, 762, 56, INK, 5)
    cv.line(916, 330, 900, 56, INK, 5)
    # rug
    cv.ellipse(560, 872, 452, 104, INK)
    cv.ellipse(560, 866, 446, 100, RUG)
    cv.ellipse(560, 866, 372, 76, RUG2)
    cv.ellipse(560, 866, 296, 56, RUG)


def cat(cv):
    # ground shadow
    cv.ellipse(700, 876, 255, 24, SHADOW)
    # tail curling round the front, striped
    cv.bez((918, 760), (980, 850), (880, 930), (742, 916), INK, 62)
    cv.bez((918, 760), (980, 850), (880, 930), (742, 916), CAT, 48)
    for (x, y, a) in ((948, 822, 0.7), (906, 884, 0.2), (830, 916, -0.1)):
        cv.line(x - 20 * math.cos(a), y - 20 * math.sin(a) - 16,
                x + 20 * math.cos(a), y + 20 * math.sin(a) + 16, CAT_D, 13)
    cv.disc(736, 914, 30, CAT_L)                # tail tip
    cv.arc(736, 914, 30, 0, math.tau, INK, 6)
    cv.line(720, 892, 728, 934, CAT_D, 10)
    # big curled body
    cv.outlined_ellipse(700, 700, 262, 176, CAT, rot=-0.06, ow=8)
    cv.ellipse(736, 772, 164, 86, CAT_L, rot=-0.06)   # belly light
    # back stripes
    for (cx, cy, r) in ((626, 610, 58), (716, 582, 72), (812, 592, 68),
                        (886, 640, 52)):
        cv.arc(cx, cy, r, math.pi * 1.08, math.pi * 1.62, CAT_D, 17, ry=r * 0.72)
    # hind paw stretched out in front
    cv.outlined_ellipse(838, 842, 96, 42, CAT, rot=0.10, ow=7)
    for dx in (-34, 0, 34):
        cv.line(884 + dx, 818, 888 + dx, 846, CAT_D, 7)
    # head resting on the body, left side, facing viewer
    cv.poly([(446, 520), (458, 382), (552, 470)], INK)  # far ear outline
    cv.poly([(458, 506), (468, 404), (538, 472)], CAT)
    cv.poly([(476, 488), (482, 430), (518, 472)], PINK)
    cv.poly([(594, 472), (668, 362), (686, 512)], INK)  # near ear
    cv.poly([(606, 468), (660, 386), (672, 500)], CAT)
    cv.poly([(622, 462), (652, 412), (656, 484)], PINK)
    cv.outlined_ellipse(566, 590, 142, 122, CAT, rot=0.05, ow=8)
    cv.ellipse(566, 648, 96, 62, CAT_L)                 # muzzle light
    for (cx, cy) in ((516, 492), (566, 482), (616, 492)):   # forehead stripes
        cv.line(cx, cy, cx, cy + 34, CAT_D, 13)
    # blissfully closed eyes: happy downward arcs
    cv.arc(502, 576, 34, math.pi * 0.12, math.pi * 0.88, INK, 11, ry=26)
    cv.arc(632, 576, 34, math.pi * 0.12, math.pi * 0.88, INK, 11, ry=26)
    cv.ellipse(462, 630, 30, 17, PINK)                  # blush
    cv.ellipse(672, 630, 30, 17, PINK)
    cv.poly([(548, 622), (586, 622), (567, 644)], PINK)  # nose
    cv.arc(548, 640, 20, math.pi * 0.05, math.pi * 0.95, INK, 8, ry=16)
    cv.arc(586, 640, 20, math.pi * 0.05, math.pi * 0.95, INK, 8, ry=16)
    for (x1, y1, x2, y2) in ((452, 626, 386, 610), (454, 648, 392, 652),
                             (680, 626, 744, 610), (678, 648, 740, 652)):
        cv.line(x1, y1, x2, y2, INK, 6)                 # whiskers
    # front paw draped over the near ear: blocking the noise out
    cv.bez((640, 716), (700, 640), (700, 540), (652, 470), INK, 74)
    cv.bez((640, 716), (700, 640), (700, 540), (652, 470), CAT, 58)
    cv.outlined_ellipse(648, 456, 52, 40, CAT, rot=-0.5, ow=7)
    for dx in (-20, 4, 26):
        cv.line(636 + dx, 430, 628 + dx, 456, CAT_D, 7)
    # other front paw tucked under chin
    cv.outlined_ellipse(520, 742, 76, 36, CAT, rot=-0.12, ow=7)
    for dx in (-30, 2, 32):
        cv.line(486 + dx, 722, 490 + dx, 748, CAT_D, 7)
    # dream bubble: blissfully dreaming of fish (no letters!)
    for (x, y, r) in ((596, 372, 15), (612, 318, 23)):
        cv.disc(x, y, r, (214, 238, 250))
        cv.arc(x, y, r, 0, math.tau, TEAL, 6)
        cv.disc(x - r * 0.35, y - r * 0.35, max(4, r * 0.22), WHITE)
    cv.disc(618, 218, 78, (224, 243, 252))
    cv.ellipse(612, 218, 48, 28, TEAL)                  # dream fish
    cv.poly([(654, 218), (684, 192), (684, 244)], TEAL)
    cv.disc(592, 210, 7, WHITE)
    cv.disc(592, 210, 3, INK)
    cv.arc(618, 218, 78, 0, math.tau, TEAL, 7)
    cv.disc(590, 174, 12, WHITE)


def clock(cv):
    cx, cy = 262, 512
    cv.ellipse(262, 874, 155, 22, SHADOW)
    # frantic running legs + shoes (blurred doubles behind)
    cv.line(cx - 60, cy + 150, cx - 128, cy + 268, (150, 110, 90), 30)
    cv.line(cx + 66, cy + 150, cx + 150, cy + 252, (150, 110, 90), 30)
    cv.line(cx - 52, cy + 148, cx - 118, cy + 228, INK, 34)
    cv.line(cx - 118, cy + 228, cx - 104, cy + 296, INK, 32)
    cv.line(cx + 58, cy + 148, cx + 140, cy + 214, INK, 34)
    cv.line(cx + 140, cy + 214, cx + 138, cy + 284, INK, 32)
    cv.outlined_ellipse(cx - 116, cy + 308, 56, 27, TEAL, rot=-0.18, ow=6)
    cv.outlined_ellipse(cx + 152, cy + 296, 56, 27, TEAL, rot=0.22, ow=6)
    cv.ellipse(cx - 132, cy + 298, 30, 13, WHITE, rot=-0.18)
    cv.ellipse(cx + 136, cy + 286, 30, 13, WHITE, rot=0.22)
    # left arm banging a cymbal overhead
    cv.bez((cx - 132, cy - 30), (cx - 226, cy - 96), (cx - 234, cy - 214),
           (cx - 196, cy - 292), INK, 40)
    cv.bez((cx - 132, cy - 30), (cx - 226, cy - 96), (cx - 234, cy - 214),
           (cx - 196, cy - 292), RED, 28)
    cv.outlined_ellipse(cx - 172, cy - 324, 78, 27, GOLD, rot=-0.38, ow=6)
    cv.ellipse(cx - 172, cy - 332, 36, 13, GOLD_D, rot=-0.38)
    cv.disc(cx - 196, cy - 292, 21, WHITE)
    cv.arc(cx - 196, cy - 292, 21, 0, math.tau, INK, 5)
    for r in (88, 112):                         # cymbal clang arcs
        cv.arc(cx - 172, cy - 324, r, math.pi * 1.02, math.pi * 1.48, GOLD_D, 9)
    # right arm thrusting a megaphone at the cat
    cv.bez((cx + 128, cy + 26), (cx + 196, cy + 6), (cx + 216, cy - 44),
           (cx + 232, cy - 84), INK, 40)
    cv.bez((cx + 128, cy + 26), (cx + 196, cy + 6), (cx + 216, cy - 44),
           (cx + 232, cy - 84), RED, 28)
    # megaphone cone pointing right-up at the cat's head
    cv.poly([(cx + 222, cy - 122), (cx + 330, cy - 132), (cx + 386, cy - 18),
             (cx + 252, cy - 38)], INK)
    cv.poly([(cx + 230, cy - 114), (cx + 328, cy - 122), (cx + 376, cy - 26),
             (cx + 254, cy - 48)], TEAL)
    cv.outlined_ellipse(cx + 356, cy - 76, 27, 60, (255, 214, 120),
                        rot=-0.46, ow=6)
    cv.ellipse(cx + 356, cy - 76, 13, 40, (196, 120, 60), rot=-0.46)
    cv.disc(cx + 236, cy - 82, 22, WHITE)       # gripping glove
    cv.arc(cx + 236, cy - 82, 22, 0, math.tau, INK, 5)
    # sound waves blasting from megaphone toward cat
    for r in (48, 84, 120):
        cv.arc(cx + 362, cy - 70, r, -0.15, 1.05, RED, 13)
    # bells + hammer on top, mid-rattle
    cv.line(cx - 84, cy - 138, cx - 128, cy - 196, INK, 20)
    cv.line(cx + 84, cy - 138, cx + 134, cy - 190, INK, 20)
    cv.outlined_ellipse(cx - 148, cy - 216, 74, 48, GOLD, rot=-0.55, ow=7)
    cv.outlined_ellipse(cx + 156, cy - 208, 74, 48, GOLD, rot=0.55, ow=7)
    cv.ellipse(cx - 168, cy - 232, 34, 17, (255, 228, 150), rot=-0.55)
    cv.ellipse(cx + 136, cy - 224, 34, 17, (255, 228, 150), rot=0.55)
    cv.line(cx, cy - 158, cx + 26, cy - 226, INK, 16)   # hammer stem
    cv.disc(cx + 32, cy - 234, 24, RED)
    cv.arc(cx + 32, cy - 234, 24, 0, math.tau, INK, 6)
    for (bx, by, flip) in ((cx - 148, cy - 216, -1), (cx + 156, cy - 208, 1)):
        for r in (96, 128):                     # bell vibration arcs
            a0 = math.pi * 0.72 if flip < 0 else math.pi * -0.28
            cv.arc(bx, by, r, a0, a0 + math.pi * 0.56, GOLD_D, 9)
    # body, leaning toward the cat
    cv.outlined_ellipse(cx, cy, 158, 168, RED, rot=0.10, ow=9)
    cv.ellipse(cx - 122, cy - 66, 26, 66, (240, 116, 100), rot=0.30)
    cv.outlined_ellipse(cx, cy, 128, 138, CREAM, rot=0.10, ow=7)
    # hour dots (no numerals) + hands pointing at wake-up o'clock
    for i in range(12):
        a = i * math.pi / 6
        big = i % 3 == 0
        cv.disc(cx + math.cos(a) * 104, cy + math.sin(a) * 114,
                10 if big else 6, INK)
    cv.line(cx, cy + 44, cx + 58, cy - 6, INK, 15)      # hour hand
    cv.line(cx, cy + 44, cx - 8, cy - 62, INK, 11)      # minute hand
    cv.disc(cx, cy + 44, 13, RED_D)
    # bulging eyes straining toward the cat
    for ex in (cx - 52, cx + 48):
        cv.outlined_ellipse(ex, cy - 74, 34, 40, WHITE, ow=6)
        cv.disc(ex + 15, cy - 68, 13, INK)
        cv.disc(ex + 19, cy - 74, 5, WHITE)
    cv.line(cx - 92, cy - 108, cx - 26, cy - 130, INK, 15)   # desperate brows
    cv.line(cx + 88, cy - 108, cx + 24, cy - 130, INK, 15)
    # wide shouting mouth
    cv.outlined_ellipse(cx + 6, cy + 96, 40, 34, (120, 36, 40), ow=6)
    cv.ellipse(cx + 6, cy + 112, 26, 16, PINK)
    cv.ellipse(cx - 92, cy + 52, 24, 14, (244, 150, 130))    # effort flush
    cv.ellipse(cx + 104, cy + 52, 24, 14, (244, 150, 130))
    # sweat flying off
    for (x, y, s) in ((cx - 196, cy - 96, 17), (cx - 226, cy + 6, 14),
                      (cx + 196, cy - 262, 15), (cx - 120, cy - 300, 13),
                      (cx - 238, cy + 110, 13)):
        cv.drop(x, y, s, SWEAT)
    # motion streaks behind the clock
    for (y, ln) in ((cy - 60, 66), (cy + 10, 88), (cy + 84, 60)):
        cv.line(cx - 176 - ln, y, cx - 176, y, TEAL, 10)


def main():
    cv = Canvas()
    background(cv)
    cat(cv)
    clock(cv)
    cv.save(OUT)
    print("wrote", OUT, os.path.getsize(OUT), "bytes")


if __name__ == "__main__":
    main()
