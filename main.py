#!/usr/bin/env python3
"""Sum up Saturday 28 November 2026's world news in one image.

A pure-stdlib (Python 3.13) program: it draws a newspaper front page for
28 November 2026 -- masthead, a lead story with an illustrated globe, a
"day in numbers" strip, six regional story cards and an "also today" band --
and writes it to /output/entry.png (or $MAKEFUN_OUTPUT_DIR/entry.png).

No network, no randomness, no clock: two runs write identical bytes.
The image is 1024 x 1024 PNG, well under 1 MiB.

All news items are dated 28 November 2026, as reported by the wires
(AP, Reuters, AFP, Anadolu, SCMP, The Hindu, Dawn) on that day:
  - Ukraine/Russia: a record night of drone warfare; Kyiv proposes a
    Black Sea ceasefire.
  - Taiwan: local elections in 22 cities and counties, plus a nuclear
    referendum, as China sends 33 warplanes and 8 warships around it.
  - United States: a severe Thanksgiving storm leaves 400,000+ customers
    without power; the Macy's parade moves to Saturday.
  - Afghanistan: a depot blast beside a Kunar middle school kills
    seven pupils and injures more than 90.
  - Middle East: Saudi defences intercept a Houthi cruise missile aimed
    at Riyadh; an Israeli strike kills two MSF staff in Gaza.
  - Australia: conservatives win a landslide in Victoria, ending
    12 years of Labor government.
"""

import os
import struct
import sys
import zlib

WIDTH = 1024
HEIGHT = 1024

# ---------------------------------------------------------------- palette
PAPER = (246, 241, 227)   # warm newsprint
CARD = (255, 253, 247)    # story-card white
INK = (24, 24, 28)        # headline ink
NAVY = (18, 32, 60)       # masthead band
NAVY_LT = (38, 56, 92)    # masthead inner line
RED = (178, 34, 34)       # accent red
GOLD = (198, 158, 40)     # masthead gold
OCEAN = (72, 118, 168)    # globe sea
OCEAN_DK = (52, 92, 138)  # globe sea shade
LAND = (96, 142, 96)      # globe land
LAND_LT = (126, 168, 110) # globe land highlight
SAND = (216, 198, 152)    # globe desert tint
BODY = (58, 56, 50)       # deck text
MUTED = (110, 104, 90)    # small print
RULE = (24, 24, 28)       # rules and borders
WHITE = (255, 255, 255)
PIN = (200, 40, 40)       # map pins

# ------------------------------------------------------- 5x7 bitmap font
# Each glyph is 7 rows of 5 bits ("1" = ink). Uppercase, digits, lowercase
# and punctuation are all hand-drawn here; nothing is loaded from disk.
FONT = {
    "A": ("01110", "10001", "10001", "11111", "10001", "10001", "10001"),
    "B": ("11110", "10001", "10001", "11110", "10001", "10001", "11110"),
    "C": ("01110", "10001", "10000", "10000", "10000", "10001", "01110"),
    "D": ("11110", "10001", "10001", "10001", "10001", "10001", "11110"),
    "E": ("11111", "10000", "10000", "11110", "10000", "10000", "11111"),
    "F": ("11111", "10000", "10000", "11110", "10000", "10000", "10000"),
    "G": ("01110", "10001", "10000", "10111", "10001", "10001", "01111"),
    "H": ("10001", "10001", "10001", "11111", "10001", "10001", "10001"),
    "I": ("01110", "00100", "00100", "00100", "00100", "00100", "01110"),
    "J": ("00111", "00010", "00010", "00010", "00010", "10010", "01100"),
    "K": ("10001", "10010", "10100", "11000", "10100", "10010", "10001"),
    "L": ("10000", "10000", "10000", "10000", "10000", "10000", "11111"),
    "M": ("10001", "11011", "10101", "10101", "10001", "10001", "10001"),
    "N": ("10001", "11001", "10101", "10011", "10001", "10001", "10001"),
    "O": ("01110", "10001", "10001", "10001", "10001", "10001", "01110"),
    "P": ("11110", "10001", "10001", "11110", "10000", "10000", "10000"),
    "Q": ("01110", "10001", "10001", "10001", "10101", "10010", "01101"),
    "R": ("11110", "10001", "10001", "11110", "10100", "10010", "10001"),
    "S": ("01111", "10000", "10000", "01110", "00001", "00001", "11110"),
    "T": ("11111", "00100", "00100", "00100", "00100", "00100", "00100"),
    "U": ("10001", "10001", "10001", "10001", "10001", "10001", "01110"),
    "V": ("10001", "10001", "10001", "10001", "10001", "01010", "00100"),
    "W": ("10001", "10001", "10001", "10101", "10101", "11011", "10001"),
    "X": ("10001", "10001", "01010", "00100", "01010", "10001", "10001"),
    "Y": ("10001", "10001", "01010", "00100", "00100", "00100", "00100"),
    "Z": ("11111", "00001", "00010", "00100", "01000", "10000", "11111"),
    "0": ("01110", "10001", "10011", "10101", "11001", "10001", "01110"),
    "1": ("00100", "01100", "00100", "00100", "00100", "00100", "01110"),
    "2": ("01110", "10001", "00001", "00110", "01000", "10000", "11111"),
    "3": ("11111", "00010", "00100", "00010", "00001", "10001", "01110"),
    "4": ("00010", "00110", "01010", "10010", "11111", "00010", "00010"),
    "5": ("11111", "10000", "11110", "00001", "00001", "10001", "01110"),
    "6": ("00110", "01000", "10000", "11110", "10001", "10001", "01110"),
    "7": ("11111", "00001", "00010", "00100", "01000", "01000", "01000"),
    "8": ("01110", "10001", "10001", "01110", "10001", "10001", "01110"),
    "9": ("01110", "10001", "10001", "01111", "00001", "00010", "01100"),
}

FONT.update({
    "a": ("00000", "00000", "01110", "00001", "01111", "10001", "01111"),
    "b": ("10000", "10000", "11110", "10001", "10001", "10001", "11110"),
    "c": ("00000", "00000", "01110", "10001", "10000", "10001", "01110"),
    "d": ("00001", "00001", "01111", "10001", "10001", "10001", "01111"),
    "e": ("00000", "00000", "01110", "10001", "11111", "10000", "01110"),
    "f": ("00110", "01001", "01000", "11110", "01000", "01000", "01000"),
    "g": ("00000", "01111", "10001", "10001", "01111", "00001", "01110"),
    "h": ("10000", "10000", "11110", "10001", "10001", "10001", "10001"),
    "i": ("00100", "00000", "01100", "00100", "00100", "00100", "01110"),
    "j": ("00010", "00000", "00110", "00010", "00010", "10010", "01100"),
    "k": ("10000", "10000", "10010", "10100", "11000", "10100", "10010"),
    "l": ("01100", "00100", "00100", "00100", "00100", "00100", "01110"),
    "m": ("00000", "00000", "11010", "10101", "10101", "10101", "10101"),
    "n": ("00000", "00000", "11110", "10001", "10001", "10001", "10001"),
    "o": ("00000", "00000", "01110", "10001", "10001", "10001", "01110"),
    "p": ("00000", "11110", "10001", "10001", "11110", "10000", "10000"),
    "q": ("00000", "01111", "10001", "10001", "01111", "00001", "00001"),
    "r": ("00000", "00000", "10110", "11001", "10000", "10000", "10000"),
    "s": ("00000", "00000", "01111", "10000", "01110", "00001", "11110"),
    "t": ("01000", "01000", "11110", "01000", "01000", "01000", "00110"),
    "u": ("00000", "00000", "10001", "10001", "10001", "10011", "01101"),
    "v": ("00000", "00000", "10001", "10001", "10001", "01010", "00100"),
    "w": ("00000", "00000", "10001", "10101", "10101", "10101", "01010"),
    "x": ("00000", "00000", "10001", "01010", "00100", "01010", "10001"),
    "y": ("00000", "00000", "10001", "10001", "01111", "00001", "01110"),
    "z": ("00000", "00000", "11111", "00010", "00100", "01000", "11111"),
    " ": ("00000", "00000", "00000", "00000", "00000", "00000", "00000"),
    ".": ("00000", "00000", "00000", "00000", "00000", "01100", "01100"),
    ",": ("00000", "00000", "00000", "00000", "01100", "00100", "01000"),
    "!": ("00100", "00100", "00100", "00100", "00100", "00000", "00100"),
    "?": ("01110", "10001", "00001", "00110", "00100", "00000", "00100"),
    "-": ("00000", "00000", "00000", "01110", "00000", "00000", "00000"),
    "\u2014": ("00000", "00000", "00000", "11111", "00000", "00000", "00000"),
    "\u00b7": ("00000", "00000", "00000", "01100", "01100", "00000", "00000"),
    "'": ("00100", "00100", "01000", "00000", "00000", "00000", "00000"),
    '"': ("01010", "01010", "01010", "00000", "00000", "00000", "00000"),
    "(": ("00010", "00100", "01000", "01000", "01000", "00100", "00010"),
    ")": ("01000", "00100", "00010", "00010", "00010", "00100", "01000"),
    "%": ("11001", "11010", "00010", "00100", "01000", "01011", "10011"),
    "/": ("00001", "00010", "00010", "00100", "01000", "01000", "10000"),
    "&": ("01100", "10010", "10100", "01000", "10101", "10010", "01101"),
    "+": ("00000", "00100", "00100", "11111", "00100", "00100", "00000"),
    "=": ("00000", "00000", "11111", "00000", "11111", "00000", "00000"),
    "$": ("00100", "01111", "10100", "01110", "00101", "11110", "00100"),
    ":": ("00000", "01100", "00000", "00000", "00000", "01100", "00000"),
    ";": ("00000", "01100", "00000", "00000", "01100", "00100", "01000"),
    "_": ("00000", "00000", "00000", "00000", "00000", "00000", "11111"),
    "*": ("00000", "10101", "01110", "11111", "01110", "10101", "00000"),
    "#": ("01010", "01010", "11111", "01010", "11111", "01010", "01010"),
    "@": ("01110", "10001", "10111", "10101", "10110", "10000", "01110"),
    "<": ("00001", "00010", "00100", "01000", "00100", "00010", "00001"),
    ">": ("10000", "01000", "00100", "00010", "00100", "01000", "10000"),
    "[": ("01110", "01000", "01000", "01000", "01000", "01000", "01110"),
    "]": ("01110", "00010", "00010", "00010", "00010", "00010", "01110"),
})

# Characters the font does not carry are folded to these before drawing.
FOLD = {"\u2019": "'", "\u2018": "'", "\u201c": '"', "\u201d": '"',
        "\u2013": "-", "\u00e9": "e", "\u00fc": "u", "\u00f6": "o"}


def text_width(text, scale):
    """Pixel width of text at the given integer scale."""
    return len(text) * 6 * scale


def wrap_text(text, scale, max_width):
    """Greedy word wrap; returns a list of lines fitting max_width."""
    words = text.split(" ")
    lines = []
    current = ""
    for word in words:
        trial = word if not current else current + " " + word
        if text_width(trial, scale) <= max_width or not current:
            current = trial
        else:
            lines.append(current)
            current = word
    if current:
        lines.append(current)
    return lines


# ------------------------------------------------------------------ canvas
class Canvas:
    """An RGB raster canvas with slice-fast fills and a PNG writer."""

    def __init__(self, width, height, colour):
        self.w = width
        self.h = height
        r, g, b = colour
        self.px = bytearray(bytes((r, g, b)) * (width * height))

    def _idx(self, x, y):
        return (y * self.w + x) * 3

    def set_px(self, x, y, colour):
        if 0 <= x < self.w and 0 <= y < self.h:
            i = self._idx(x, y)
            self.px[i], self.px[i + 1], self.px[i + 2] = colour

    def fill_rect(self, x, y, w, h, colour):
        x0 = max(0, x)
        y0 = max(0, y)
        x1 = min(self.w, x + w)
        y1 = min(self.h, y + h)
        if x1 <= x0 or y1 <= y0:
            return
        row = bytes(colour) * (x1 - x0)
        for yy in range(y0, y1):
            i = self._idx(x0, yy)
            self.px[i:i + len(row)] = row

    def hline(self, x0, x1, y, colour):
        if x0 > x1:
            x0, x1 = x1, x0
        self.fill_rect(x0, y, x1 - x0 + 1, 1, colour)

    def vline(self, x, y0, y1, colour):
        if y0 > y1:
            y0, y1 = y1, y0
        self.fill_rect(x, y0, 1, y1 - y0 + 1, colour)

    def line(self, x0, y0, x1, y1, colour):
        """Bresenham line."""
        dx = abs(x1 - x0)
        dy = -abs(y1 - y0)
        sx = 1 if x0 < x1 else -1
        sy = 1 if y0 < y1 else -1
        err = dx + dy
        while True:
            self.set_px(x0, y0, colour)
            if x0 == x1 and y0 == y1:
                return
            e2 = 2 * err
            if e2 >= dy:
                err += dy
                x0 += sx
            if e2 <= dx:
                err += dx
                y0 += sy

    def fill_circle(self, cx, cy, r, colour):
        for dy in range(-r, r + 1):
            half = int((r * r - dy * dy) ** 0.5)
            self.hline(cx - half, cx + half, cy + dy, colour)

    def ring(self, cx, cy, r, colour, thickness=2):
        for t in range(thickness):
            rr = r - t
            for dy in range(-rr, rr + 1):
                half = int((rr * rr - dy * dy) ** 0.5)
                self.set_px(cx - half, cy + dy, colour)
                self.set_px(cx + half, cy + dy, colour)

    def fill_polygon(self, points, colour):
        """Scanline fill of a simple polygon given as [(x, y), ...]."""
        if len(points) < 3:
            return
        ys = [p[1] for p in points]
        for y in range(min(ys), max(ys) + 1):
            xs = []
            n = len(points)
            for i in range(n):
                x0, y0 = points[i]
                x1, y1 = points[(i + 1) % n]
                if (y0 <= y < y1) or (y1 <= y < y0):
                    t = (y - y0) / (y1 - y0)
                    xs.append(x0 + t * (x1 - x0))
            if len(xs) >= 2:
                xs.sort()
                for k in range(0, len(xs) - 1, 2):
                    self.hline(int(xs[k]), int(xs[k + 1]), y, colour)

    def draw_glyph(self, ch, x, y, scale, colour):
        glyph = FONT.get(ch)
        if glyph is None:
            return
        for row, bits in enumerate(glyph):
            for col, bit in enumerate(bits):
                if bit == "1":
                    self.fill_rect(x + col * scale, y + row * scale,
                                   scale, scale, colour)

    def draw_text(self, text, x, y, scale, colour, bold=False):
        """Draw text; returns the x position just past the last glyph."""
        cx = x
        for ch in text:
            ch = FOLD.get(ch, ch)
            if ch in FONT:
                self.draw_glyph(ch, cx, y, scale, colour)
                if bold:
                    self.draw_glyph(ch, cx + 1, y, scale, colour)
            cx += 6 * scale
        return cx

    def draw_text_centred(self, text, cx, y, scale, colour, bold=False):
        w = text_width(text, scale) + (scale if bold else 0)
        self.draw_text(text, cx - w // 2, y, scale, colour, bold=bold)

    def to_png(self):
        """Encode the canvas as a deterministic PNG (filter 0 rows)."""
        raw = bytearray()
        stride = self.w * 3
        for y in range(self.h):
            raw.append(0)
            raw += self.px[y * stride:(y + 1) * stride]
        comp = zlib.compress(bytes(raw), 9)

        def chunk(kind, data):
            out = struct.pack(">I", len(data)) + kind + data
            out += struct.pack(">I", zlib.crc32(kind + data) & 0xFFFFFFFF)
            return out

        ihdr = struct.pack(">IIBBBBB", self.w, self.h, 8, 2, 0, 0, 0)
        return (b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", ihdr)
                + chunk(b"IDAT", comp) + chunk(b"IEND", b""))


# ------------------------------------------------------------- pictograms
def draw_drone(cv, x, y, s, colour):
    """Quadcopter drone: body, four arms, four rotors."""
    cv.fill_rect(x + 8 * s, y + 8 * s, 12 * s, 7 * s, colour)
    cv.fill_rect(x + 12 * s, y + 10 * s, 4 * s, 3 * s, WHITE)
    for ax, ay in ((0, 0), (24, 0), (0, 16), (24, 16)):
        cv.line(x + 14 * s, y + 11 * s, x + (ax + 3) * s, y + (ay + 3) * s, colour)
        cv.fill_circle(x + (ax + 3) * s, y + (ay + 3) * s, 2 * s, colour)
        cv.hline(x + ax * s, x + (ax + 7) * s, y + (ay + 3) * s, colour)


def draw_ballot(cv, x, y, s, colour):
    """Ballot box with a ticked paper slip."""
    cv.fill_rect(x + 4 * s, y + 12 * s, 20 * s, 12 * s, colour)
    cv.fill_rect(x + 6 * s, y + 14 * s, 16 * s, 2 * s, WHITE)
    cv.fill_rect(x + 10 * s, y + 2 * s, 8 * s, 9 * s, WHITE)
    cv.line(x + 11 * s, y + 6 * s, x + 13 * s, y + 9 * s, colour)
    cv.line(x + 13 * s, y + 9 * s, x + 17 * s, y + 3 * s, colour)
    cv.fill_rect(x + 4 * s, y + 24 * s, 20 * s, 2 * s, colour)


def draw_storm(cv, x, y, s, colour):
    """Storm cloud with a lightning bolt."""
    cv.fill_circle(x + 9 * s, y + 10 * s, 6 * s, colour)
    cv.fill_circle(x + 17 * s, y + 8 * s, 7 * s, colour)
    cv.fill_circle(x + 23 * s, y + 11 * s, 5 * s, colour)
    cv.fill_rect(x + 4 * s, y + 10 * s, 24 * s, 7 * s, colour)
    bolt = [(x + 16 * s, y + 16 * s), (x + 11 * s, y + 26 * s),
            (x + 15 * s, y + 26 * s), (x + 12 * s, y + 34 * s),
            (x + 20 * s, y + 21 * s), (x + 16 * s, y + 21 * s)]
    cv.fill_polygon(bolt, GOLD)


def draw_blast(cv, x, y, s, colour):
    """Explosion starburst."""
    import math
    cx, cy = x + 14 * s, y + 14 * s
    pts = []
    for i in range(16):
        ang = math.pi * i / 8.0
        r = (13 if i % 2 == 0 else 5) * s
        pts.append((int(cx + r * math.cos(ang)), int(cy + r * math.sin(ang))))
    cv.fill_polygon(pts, colour)
    cv.fill_circle(cx, cy, 3 * s, WHITE)


def draw_missile(cv, x, y, s, colour):
    """Cruise missile climbing, with flame."""
    body = [(x + 14 * s, y + 1 * s), (x + 19 * s, y + 8 * s),
            (x + 19 * s, y + 20 * s), (x + 14 * s, y + 24 * s),
            (x + 9 * s, y + 20 * s), (x + 9 * s, y + 8 * s)]
    cv.fill_polygon(body, colour)
    cv.fill_rect(x + 6 * s, y + 16 * s, 4 * s, 8 * s, colour)
    cv.fill_rect(x + 18 * s, y + 16 * s, 4 * s, 8 * s, colour)
    flame = [(x + 11 * s, y + 24 * s), (x + 14 * s, y + 33 * s),
             (x + 17 * s, y + 24 * s)]
    cv.fill_polygon(flame, GOLD)
    cv.fill_rect(x + 12 * s, y + 10 * s, 4 * s, 8 * s, WHITE)


def draw_flag(cv, x, y, s, colour):
    """Flag on a pole, waving."""
    cv.fill_rect(x + 4 * s, y + 2 * s, 2 * s, 30 * s, colour)
    wave = [(x + 6 * s, y + 3 * s), (x + 26 * s, y + 6 * s),
            (x + 26 * s, y + 16 * s), (x + 6 * s, y + 13 * s)]
    cv.fill_polygon(wave, colour)
    cv.fill_circle(x + 5 * s, y + 2 * s, 2 * s, GOLD)


ICONS = {"drone": draw_drone, "ballot": draw_ballot, "storm": draw_storm,
         "blast": draw_blast, "missile": draw_missile, "flag": draw_flag}


# ------------------------------------------------------------------- globe
def draw_globe(cv, cx, cy, r):
    """Stylised world globe with numbered story pins.

    Continents are loose abstract shapes, not a survey map; the six red
    pins mark the six card stories, numbered to match them.
    """
    cv.fill_circle(cx, cy, r, OCEAN)
    # latitude chords
    for dy, half in ((-r // 2, 0), (0, 0), (r // 2, 0)):
        w = int((r * r - dy * dy) ** 0.5)
        cv.hline(cx - w, cx + w, cy + dy, OCEAN_DK)
    # meridian chords (vertical ellipses approximated by chords)
    for dx in (-r // 2, 0, r // 2):
        h = int((r * r - dx * dx) ** 0.5)
        for yy in range(cy - h, cy + h + 1, 3):
            cv.set_px(cx + dx, yy, OCEAN_DK)
    cv.ring(cx, cy, r, INK, 3)
    # abstract landmasses (west to east)
    cv.fill_polygon([(cx - 78, cy - 42), (cx - 52, cy - 58), (cx - 38, cy - 40),
                     (cx - 46, cy - 8), (cx - 66, cy + 6), (cx - 80, cy - 14)],
                    LAND)                                   # Americas
    cv.fill_polygon([(cx - 34, cy + 26), (cx - 22, cy + 18), (cx - 12, cy + 30),
                     (cx - 24, cy + 44), (cx - 38, cy + 40)], LAND_LT)
    cv.fill_polygon([(cx - 8, cy - 46), (cx + 16, cy - 52), (cx + 26, cy - 34),
                     (cx + 10, cy - 22), (cx - 6, cy - 28)], LAND)  # Eurasia
    cv.fill_polygon([(cx + 2, cy - 6), (cx + 18, cy - 12), (cx + 26, cy + 2),
                     (cx + 12, cy + 16), (cx - 2, cy + 8)], LAND_LT)  # Africa
    cv.fill_polygon([(cx + 34, cy - 30), (cx + 62, cy - 38), (cx + 74, cy - 18),
                     (cx + 58, cy - 2), (cx + 36, cy - 8)], LAND)    # Asia
    cv.fill_polygon([(cx + 52, cy + 34), (cx + 68, cy + 30), (cx + 70, cy + 44),
                     (cx + 56, cy + 48)], SAND)                       # Australia
    # pins: (dx, dy, story number) -- spread so no two pins touch
    pins = [(-58, -28, "3"), (-2, -44, "1"), (16, -6, "5"),
            (40, -16, "4"), (64, -28, "2"), (58, 40, "6")]
    for dx, dy, num in pins:
        px, py = cx + dx, cy + dy
        cv.fill_circle(px, py, 9, PIN)
        cv.ring(px, py, 9, WHITE, 2)
        cv.draw_text(num, px - 3, py - 7, 2, WHITE, bold=True)


def draw_card(cv, x, y, w, h, number, region, colour, headline, deck, icon):
    """One story card: number badge, region kicker, headline, deck, icon."""
    cv.fill_rect(x, y, w, h, CARD)
    cv.fill_rect(x, y, w, 5, colour)
    # thin ink frame
    cv.fill_rect(x, y, w, 2, RULE)
    cv.fill_rect(x, y + h - 2, w, 2, RULE)
    cv.fill_rect(x, y, 2, h, RULE)
    cv.fill_rect(x + w - 2, y, 2, h, RULE)
    # number badge
    bx, by = x + 14, y + 16
    cv.fill_circle(bx + 11, by + 11, 11, colour)
    cv.ring(bx + 11, by + 11, 11, RULE, 1)
    cv.draw_text(str(number), bx + 8, by + 4, 2, WHITE, bold=True)
    # region kicker
    cv.draw_text(region, bx + 30, by + 5, 2, RED, bold=True)
    # headline, up to two lines
    lines = wrap_text(headline, 3, w - 28)
    hy = y + 48
    for line in lines[:2]:
        cv.draw_text(line, x + 14, hy, 3, INK, bold=True)
        hy += 23
    # deck, up to four lines
    dy = hy + 6
    for line in wrap_text(deck, 2, w - 28)[:4]:
        cv.draw_text(line, x + 14, dy, 2, BODY)
        dy += 15
    # pictogram, top right (clear of the kicker and headline)
    ICONS[icon](cv, x + w - 46, y + 10, 1, colour)


# ------------------------------------------------------------------ content
# All items are dated 28 November 2026, as reported that day.
LEAD_KICKER = "THE LEAD STORY \u00b7 UKRAINE"
LEAD_HEADLINE = "1,246 DRONES IN ONE NIGHT"
LEAD_DECK = (
    "Russia said its air defences shot down 1,246 Ukrainian drones "
    "overnight \u2014 more than 400 of them headed for Moscow \u2014 in what "
    "it called a record night. Ukraine said it downed 141 of 162 Russian "
    "drones, and proposed a Black Sea ceasefire so food exports can flow. "
    "Moscow has not replied."
)

# (number, region, colour, headline, deck, icon)
STORIES = [
    (1, "UKRAINE", RED,
     "A RECORD NIGHT OF DRONES",
     "Russia says it downed 1,246 drones overnight. "
     "Kyiv offers a Black Sea ceasefire.",
     "drone"),
    (2, "TAIWAN", NAVY,
     "TAIWAN VOTES AS JETS CIRCLE",
     "Voters pick mayors in 22 cities and vote on nuclear power. "
     "KMT holds Taipei.",
     "ballot"),
    (3, "UNITED STATES", (52, 92, 138),
     "STORM DARKENS THANKSGIVING",
     "400,000+ customers lack power, down from 656,000. "
     "Pennsylvania is hardest hit.",
     "storm"),
    (4, "AFGHANISTAN", (150, 96, 30),
     "BLAST BESIDE A SCHOOL KILLS 7",
     "A depot blast beside a Kunar school kills seven pupils "
     "and injures more than 90.",
     "blast"),
    (5, "MIDDLE EAST", (96, 64, 128),
     "MISSILE OVER RIYADH STOPPED",
     "Saudi defences down a Houthi missile over Riyadh, "
     "the third type in 72 hours.",
     "missile"),
    (6, "AUSTRALIA", (46, 110, 70),
     "VICTORIA TURNS CONSERVATIVE",
     "Conservatives win a landslide in Victoria, ending "
     "12 years of Labor government.",
     "flag"),
]

# (big number, scale, label line 1, label line 2)
NUMBERS = [
    ("1,246", 4, "Ukrainian drones", "Russia says it downed"),
    ("400,000+", 3, "US customers without", "power after the storm"),
    ("33", 4, "Chinese warplanes", "around Taiwan on polling day"),
    ("556bn", 4, "euros: Germany's", "record 2027 budget"),
    ("123", 4, "followers in the", "Shakahola cult deaths"),
]

ALSO_TODAY = [
    "Spain votes Sunday; conservatives lead",
    "Netanyahu offers to rotate PM with rival",
    "Trump tells Putin to 'pull back'",
    "Myanmar strikes kill dozens at a wedding",
    "US bank seized; biggest since 2024",
    "Two MSF staff killed in a strike on Gaza",
    "UEFA probes Europa League fan violence",
    "WHO: measles is back, fight faltering",
]


# ------------------------------------------------------------------- page
def draw_page():
    cv = Canvas(WIDTH, HEIGHT, PAPER)
    # top and bottom red rules
    cv.fill_rect(0, 0, WIDTH, 8, RED)
    cv.fill_rect(0, HEIGHT - 8, WIDTH, 8, RED)

    # ---- masthead ----
    cv.fill_rect(0, 8, WIDTH, 120, NAVY)
    cv.draw_text_centred("SATURDAY \u00b7 28 NOVEMBER 2026", WIDTH // 2, 22, 2, GOLD)
    cv.draw_text_centred("THE WORLD IN ONE DAY", WIDTH // 2, 46, 6, PAPER, bold=True)
    cv.draw_text_centred("SIX STORIES \u00b7 FIVE NUMBERS \u00b7 ONE DAY OF WORLD NEWS",
                         WIDTH // 2, 100, 2, PAPER)
    cv.fill_rect(24, 122, WIDTH - 48, 2, GOLD)

    # ---- hero: globe panel + lead story ----
    cv.fill_rect(24, 140, 306, 200, CARD)
    cv.fill_rect(24, 140, 306, 2, RULE)
    cv.fill_rect(24, 338, 306, 2, RULE)
    cv.fill_rect(24, 140, 2, 200, RULE)
    cv.fill_rect(328, 140, 2, 200, RULE)
    draw_globe(cv, 177, 238, 82)
    cv.draw_text_centred("SIX STORIES, PINNED", 177, 322, 2, INK, bold=True)

    cv.draw_text(LEAD_KICKER, 350, 150, 2, RED, bold=True)
    cv.draw_text(LEAD_HEADLINE, 350, 172, 4, INK, bold=True)
    cv.fill_rect(350, 208, 120, 4, RED)
    dy = 220
    for line in wrap_text(LEAD_DECK, 2, 650):
        cv.draw_text(line, 350, dy, 2, BODY)
        dy += 15

    # ---- the day in numbers ----
    xs = [24, 220, 416, 612, 808]
    for (number, scale, lab1, lab2), bx in zip(NUMBERS, xs):
        cv.fill_rect(bx, 352, 189, 86, CARD)
        cv.fill_rect(bx, 352, 189, 3, RED)
        cv.fill_rect(bx, 352, 189, 2, RULE)
        cv.fill_rect(bx, 436, 189, 2, RULE)
        cv.fill_rect(bx, 352, 2, 86, RULE)
        cv.fill_rect(bx + 187, 352, 2, 86, RULE)
        cv.draw_text_centred(number, bx + 94, 362, scale, INK, bold=True)
        cv.draw_text_centred(lab1, bx + 94, 402, 1, BODY)
        cv.draw_text_centred(lab2, bx + 94, 413, 1, BODY)

    # ---- story grid ----
    cv.draw_text("THE DAY'S STORIES \u2014 SIX CORNERS OF THE WORLD",
                 24, 450, 2, INK, bold=True)
    cv.fill_rect(24, 472, WIDTH - 48, 2, RULE)
    col_x = [24, 344, 664]
    row_y = [484, 677]
    for i, story in enumerate(STORIES):
        x = col_x[i % 3]
        y = row_y[i // 3]
        draw_card(cv, x, y, 312, 185, *story)

    # ---- also today ----
    cv.draw_text("ALSO ON THIS DAY", 24, 874, 2, RED, bold=True)
    cv.draw_text(" \u2014 28 NOVEMBER 2026", 24 + text_width("ALSO ON THIS DAY", 2) + 4,
                 874, 2, INK)
    cv.fill_rect(24, 896, WIDTH - 48, 2, RULE)
    for i, item in enumerate(ALSO_TODAY):
        col = i % 2
        row = i // 2
        ix = 24 + col * 506
        iy = 904 + row * 18
        cv.fill_rect(ix, iy + 3, 6, 6, RED)
        cv.draw_text(item, ix + 12, iy, 2, BODY)

    # ---- footer ----
    cv.draw_text_centred(
        "Compiled from wire reports: AP \u00b7 Reuters \u00b7 AFP \u00b7 Anadolu "
        "\u00b7 SCMP \u00b7 The Hindu \u00b7 Dawn", WIDTH // 2, 986, 1, MUTED)
    cv.draw_text_centred(
        "All events happened or were first reported on 28 November 2026",
        WIDTH // 2, 998, 1, MUTED)
    return cv


def main():
    out_dir = os.environ.get("MAKEFUN_OUTPUT_DIR", "/output")
    os.makedirs(out_dir, exist_ok=True)
    png = draw_page().to_png()
    path = os.path.join(out_dir, "entry.png")
    with open(path, "wb") as fh:
        fh.write(png)
    print("wrote %s (%d bytes, %dx%d)" % (path, len(png), WIDTH, HEIGHT))


if __name__ == "__main__":
    main()
