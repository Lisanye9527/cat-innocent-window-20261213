#!/usr/bin/env python3
"""The Cat Is Innocent.

A serene black cat sits on a windowsill beside white venetian blinds that
have been forced apart into a cat-shaped hole full of blue sky.  One clue,
no text.  Pure standard library: the picture is rasterised by hand into an
RGB buffer and encoded as a PNG with zlib + struct.
"""

import math
import os
import struct
import zlib

W = 1024
H = 1024

# Palette: sage wall, white slats, saturated sky, black cat, warm wood.
WALL_TOP = (172, 194, 176)
WALL_BOT = (138, 163, 146)
FRAME = (74, 47, 35)
FRAME_DARK = (56, 35, 26)
TRIM = (238, 228, 208)
SKY_TOP = (86, 178, 238)
SKY_BOT = (150, 214, 246)
HOLE_SKY = (30, 162, 240)
HOLE_SHEEN = (96, 196, 250)
HOLE_SHADOW = (44, 104, 146)
SLAT = (250, 248, 240)
SLAT_SHADE = (216, 211, 197)
SLAT_EDGE = (188, 182, 166)
CORD = (196, 190, 172)
CAT = (17, 17, 22)
CAT_SOFT = (40, 40, 48)
CREAM = (246, 232, 202)
ROSE = (198, 112, 120)
WOOD_TOP = (204, 144, 86)
WOOD = (178, 116, 64)
WOOD_DARK = (142, 88, 46)
WOOD_GRAIN = (152, 96, 52)


class Canvas:
    def __init__(self, width, height):
        self.w = width
        self.h = height
        self.dy = 0
        self.px = bytearray(width * height * 3)

    def span(self, y, x0, x1, colour):
        y += self.dy
        if y < 0 or y >= self.h:
            return
        x0 = max(0, int(round(x0)))
        x1 = min(self.w - 1, int(round(x1)))
        if x1 < x0:
            return
        start = (y * self.w + x0) * 3
        self.px[start:start + (x1 - x0 + 1) * 3] = bytes(colour) * (x1 - x0 + 1)

    def rect(self, x0, y0, x1, y1, colour):
        for y in range(int(y0), int(y1) + 1):
            self.span(y, x0, x1, colour)

    def vgradient(self, x0, y0, x1, y1, top, bottom):
        span_y = max(1, y1 - y0)
        for y in range(int(y0), int(y1) + 1):
            t = (y - y0) / span_y
            colour = tuple(round(top[i] + (bottom[i] - top[i]) * t)
                           for i in range(3))
            self.span(y, x0, x1, colour)

    def ellipse(self, cx, cy, rx, ry, colour):
        for y in range(int(cy - ry), int(cy + ry) + 1):
            dy = (y - cy) / ry
            if abs(dy) > 1:
                continue
            dx = rx * math.sqrt(1.0 - dy * dy)
            self.span(y, cx - dx, cx + dx, colour)

    def polygon(self, points, colour):
        ys = [p[1] for p in points]
        n = len(points)
        for y in range(int(min(ys)), int(max(ys)) + 1):
            nodes = []
            for i in range(n):
                x_a, y_a = points[i]
                x_b, y_b = points[(i + 1) % n]
                if y_a == y_b:
                    continue
                if min(y_a, y_b) <= y < max(y_a, y_b):
                    t = (y - y_a) / (y_b - y_a)
                    nodes.append(x_a + t * (x_b - x_a))
            nodes.sort()
            for i in range(0, len(nodes) - 1, 2):
                self.span(y, nodes[i], nodes[i + 1], colour)

    def disc(self, cx, cy, r, colour):
        self.ellipse(cx, cy, r, r, colour)

    def line(self, x0, y0, x1, y1, width, colour):
        dist = math.hypot(x1 - x0, y1 - y0)
        steps = max(1, int(dist / max(1.0, width * 0.35)))
        for i in range(steps + 1):
            t = i / steps
            self.disc(x0 + (x1 - x0) * t, y0 + (y1 - y0) * t,
                      width / 2.0, colour)

    def arc(self, cx, cy, rx, ry, start_deg, end_deg, width, colour):
        steps = 48
        prev = None
        for i in range(steps + 1):
            a = math.radians(start_deg + (end_deg - start_deg) * i / steps)
            point = (cx + rx * math.cos(a), cy + ry * math.sin(a))
            if prev is not None:
                self.line(prev[0], prev[1], point[0], point[1], width, colour)
            prev = point

    def bezier(self, p0, p1, p2, width, colour):
        prev = p0
        for i in range(1, 65):
            t = i / 64.0
            x = ((1 - t) ** 2 * p0[0] + 2 * (1 - t) * t * p1[0]
                 + t ** 2 * p2[0])
            y = ((1 - t) ** 2 * p0[1] + 2 * (1 - t) * t * p1[1]
                 + t ** 2 * p2[1])
            self.line(prev[0], prev[1], x, y, width, colour)
            prev = (x, y)

    def rounded_rect(self, x0, y0, x1, y1, r, colour):
        self.rect(x0 + r, y0, x1 - r, y1, colour)
        self.rect(x0, y0 + r, x1, y1 - r, colour)
        for cx, cy in ((x0 + r, y0 + r), (x1 - r, y0 + r),
                       (x0 + r, y1 - r), (x1 - r, y1 - r)):
            self.disc(cx, cy, r, colour)


def cat_silhouette(cv, dx, dy, colour):
    """The cat-shaped hole: two ears, a round head, a plump body."""
    cv.polygon([(268 + dx, 306 + dy), (290 + dx, 166 + dy),
                (372 + dx, 252 + dy)], colour)
    cv.polygon([(404 + dx, 252 + dy), (488 + dx, 162 + dy),
                (510 + dx, 308 + dy)], colour)
    cv.ellipse(388 + dx, 334 + dy, 130, 114, colour)
    cv.ellipse(388 + dx, 452 + dy, 102, 112, colour)
    cv.ellipse(388 + dx, 566 + dy, 160, 172, colour)


def bent_flap(cv, points, crease_from, crease_to):
    """One slat end bent out of shape at the edge of the hole.

    points run root-top, tip-top, tip-bottom, root-bottom: a strip the
    height of a slat, rooted in its row and folded at the crease.
    """
    shadow = [(x + 6, y + 9) for x, y in points]
    cv.polygon(shadow, (148, 156, 150))
    cv.polygon(points, SLAT)
    # Shaded lower edge, like the underside of every intact slat.
    cv.line(points[3][0], points[3][1] - 7, points[2][0], points[2][1] - 7,
            13, SLAT_SHADE)
    cv.line(points[0][0], points[0][1] + 4, points[1][0], points[1][1] + 4,
            7, (255, 254, 250))
    # The fold itself, near the root.
    cv.line(crease_from[0], crease_from[1], crease_to[0], crease_to[1],
            6, SLAT_EDGE)


def draw(cv):
    # Wall.  Everything after it sits 52px lower so the window is
    # centred in the frame instead of riding high with empty wall below.
    cv.vgradient(0, 0, W - 1, H - 1, WALL_TOP, WALL_BOT)
    cv.dy = 52

    # Window frame and trim.
    cv.rect(96, 54, 928, 818, FRAME)
    cv.rect(96, 54, 928, 78, FRAME_DARK)
    cv.rect(122, 80, 902, 796, TRIM)

    # Sky behind the blinds, seen through the gaps.
    cv.vgradient(140, 98, 884, 778, SKY_TOP, SKY_BOT)

    # Seven broad white slats.
    slat_y = 116
    for _ in range(7):
        cv.rect(140, slat_y, 884, slat_y + 74, SLAT)
        cv.rect(140, slat_y, 884, slat_y + 8, (255, 254, 250))
        cv.rect(140, slat_y + 58, 884, slat_y + 74, SLAT_SHADE)
        cv.rect(140, slat_y + 74, 884, slat_y + 78, SLAT_EDGE)
        slat_y += 92
    # Headrail and bottom rail.
    cv.rounded_rect(132, 92, 892, 130, 10, (232, 226, 210))
    cv.rect(132, 124, 892, 132, SLAT_EDGE)
    cv.rounded_rect(150, 750, 874, 780, 8, (236, 231, 216))
    cv.rect(150, 772, 874, 780, SLAT_SHADE)

    # Ladder cords near the edges.
    for cord_x in (198, 826):
        cv.rect(cord_x, 130, cord_x + 6, 752, CORD)
        for rung_y in range(150, 752, 92):
            cv.disc(cord_x + 3, rung_y, 7, CORD)

    # The evidence: a cat-shaped hole punched through the slats.
    cat_silhouette(cv, 11, 13, HOLE_SHADOW)
    cat_silhouette(cv, 0, 0, HOLE_SKY)

    # Slat ends bent aside where the cat squeezed through: strips the
    # height of a slat, still rooted in their rows, each folded a
    # different way so the damage looks forced rather than cut out.
    bent_flap(cv, [(224, 302), (332, 346), (326, 406), (224, 366)],
              (256, 312), (250, 372))
    bent_flap(cv, [(210, 500), (318, 460), (324, 520), (210, 564)],
              (242, 492), (248, 556))
    bent_flap(cv, [(240, 672), (326, 694), (322, 744), (240, 728)],
              (268, 678), (264, 730))
    bent_flap(cv, [(554, 394), (450, 360), (444, 420), (554, 458)],
              (522, 388), (528, 452))
    bent_flap(cv, [(556, 580), (458, 642), (464, 700), (556, 644)],
              (524, 592), (530, 652))

    # Wooden sill the cat sits on.
    cv.rect(60, 852, 964, 884, (120, 140, 124))
    cv.rect(60, 796, 964, 856, WOOD)
    cv.rect(60, 796, 964, 822, WOOD_TOP)
    cv.rect(60, 846, 964, 856, WOOD_DARK)
    cv.bezier((84, 812), (420, 804), (940, 814), 4, WOOD_GRAIN)
    cv.bezier((84, 836), (500, 844), (940, 834), 4, WOOD_GRAIN)

    # Soft shadow under the cat.
    cv.ellipse(718, 818, 148, 20, (156, 100, 56))

    # The innocent party: upright, composed, tail wrapped round its paws.
    cat_x = 718
    cv.ellipse(cat_x, 708, 128, 106, CAT)                 # haunches
    cv.polygon([(648, 584), (788, 584), (812, 806), (624, 806)], CAT)
    cv.ellipse(cat_x, 646, 96, 104, CAT)                  # chest
    cv.polygon([(644, 492), (656, 416), (718, 466)], CAT)  # left ear
    cv.polygon([(718, 466), (782, 416), (792, 494)], CAT)  # right ear
    cv.polygon([(662, 478), (668, 442), (700, 468)], ROSE)
    cv.polygon([(736, 468), (770, 442), (776, 480)], ROSE)
    cv.ellipse(cat_x, 544, 96, 88, CAT)                   # head

    # Front legs, a shade lighter so they read against the body.
    cv.rounded_rect(668, 656, 706, 806, 18, CAT_SOFT)
    cv.rounded_rect(730, 656, 768, 806, 18, CAT_SOFT)

    # Tail curled neatly around the front.
    cv.bezier((836, 748), (852, 838), (700, 842), 36, CAT)
    cv.bezier((700, 842), (606, 840), (598, 796), 36, CAT)
    cv.ellipse(600, 792, 24, 20, CAT)

    # Paws resting on the tail, toes just suggested.
    cv.ellipse(687, 810, 36, 19, CAT)
    cv.ellipse(749, 810, 36, 19, CAT)
    for toe_x in (676, 698, 738, 760):
        cv.line(toe_x, 800, toe_x, 818, 5, CAT_SOFT)

    # Serene face: closed eyes, small nose, quiet mouth, whiskers.
    cv.arc(676, 540, 30, 17, 18, 162, 10, CREAM)
    cv.arc(760, 540, 30, 17, 18, 162, 10, CREAM)
    cv.polygon([(704, 576), (732, 576), (718, 592)], ROSE)
    cv.arc(704, 592, 15, 11, 20, 150, 6, CREAM)
    cv.arc(732, 592, 15, 11, 30, 160, 6, CREAM)
    for sign in (-1, 1):
        base_x = cat_x + sign * 34
        cv.line(base_x, 580, cat_x + sign * 118, 562, 5, CREAM)
        cv.line(base_x, 592, cat_x + sign * 120, 594, 5, CREAM)
        cv.line(base_x, 604, cat_x + sign * 112, 622, 5, CREAM)


def png_bytes(cv):
    raw = bytearray()
    row = cv.w * 3
    for y in range(cv.h):
        raw.append(0)
        raw.extend(cv.px[y * row:(y + 1) * row])

    def chunk(kind, data):
        return (struct.pack(">I", len(data)) + kind + data
                + struct.pack(">I", zlib.crc32(kind + data) & 0xFFFFFFFF))

    ihdr = struct.pack(">IIBBBBB", cv.w, cv.h, 8, 2, 0, 0, 0)
    return (b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", ihdr)
            + chunk(b"IDAT", zlib.compress(bytes(raw), 9))
            + chunk(b"IEND", b""))


def main():
    cv = Canvas(W, H)
    draw(cv)
    data = png_bytes(cv)
    if os.path.isdir("/output"):
        path = "/output/entry.png"
    else:
        os.makedirs("output", exist_ok=True)
        path = os.path.join("output", "entry.png")
    with open(path, "wb") as fh:
        fh.write(data)
    print(path, len(data))


if __name__ == "__main__":
    main()
