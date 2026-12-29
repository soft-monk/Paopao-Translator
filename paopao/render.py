"""Draw translated text on a disposable copy. Coordinates are physical pixels."""

from __future__ import annotations

import os
from functools import lru_cache
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

from .core import Line
from .layout import indexed_layout


@lru_cache(maxsize=90)
def font(size):
    base = Path(os.environ.get("WINDIR", "C:/Windows")) / "Fonts"
    for name in ("msyh.ttc", "NotoSansSC-VF.ttf", "simsun.ttc"):
        if (base / name).exists():
            return ImageFont.truetype(str(base / name), size)
    raise RuntimeError("没有可用的中文字体，请检查微软雅黑或宋体")


@lru_cache(maxsize=2048)
def _measure(face, s):
    l, t, r, b = face.getbbox(s)
    return r - l, b - t


def _wrap(face, text, width, max_rows):
    result = []
    while text:
        if len(result) >= max_rows:
            return []
        lo, hi = 0, len(text)
        while lo < hi:
            mid = (lo + hi + 1) // 2
            if _measure(face, text[:mid])[0] <= width:
                lo = mid
            else:
                hi = mid - 1
        if not lo:
            return []
        if lo < len(text) and lo > 1 and text[lo] in "，。！？；：,.?!%）】":
            lo -= 1
        result.append(text[:lo])
        text = text[lo:].lstrip()
    return result


def _fit(s, w, h, vertical):
    # Even a 12 px high button can take a 9 px label. Always search down to
    # the legibility floor, independently of the natural font size.
    hi = min(64, max(8, round((w if vertical else h) * 0.76)))
    lo, best = 8, None
    while lo <= hi:
        size = (hi + lo) // 2
        face = font(size)
        pad = max(1, size // 8)
        rows = list(s) if vertical else _wrap(face, s, w - 2 * pad, max(1, h // size))
        pitch = size + max(1, size // 9)
        if (
            rows
            and max(_measure(face, row)[0] for row in rows) <= w
            and max(_measure(face, row)[1] for row in rows) + (len(rows) - 1) * pitch <= h
        ):
            best = (face, rows, pitch)
            lo = size + 1
        else:
            hi = size - 1
    return best


def _palette(img, rect):
    # Sample the border, leaving the original chroma in icons and artwork.
    x, y, r, b = rect
    points = []
    for offset in (0, 1):
        for col in range(x, r, max(1, (r - x) // 30)):
            points.extend([img.getpixel((col, y + offset)), img.getpixel((col, b - 1 - offset))])
        for row in range(y, b, max(1, (b - y) // 16)):
            points.extend([img.getpixel((x + offset, row)), img.getpixel((r - 1 - offset, row))])
    bg = tuple(sorted(channel)[len(points) // 2] for channel in zip(*points))
    dark = sum(v * k for v, k in zip(bg, (0.21, 0.72, 0.07))) <= 137
    base = (16, 26, 42) if dark else (251, 250, 246)
    fill = tuple(round(c * 0.86 + v * 0.14) for c, v in zip(bg, base))
    return fill, ((247, 250, 253) if dark else (15, 25, 38))


class Painter:
    """Append only new pairs. Cached images passed to Qt are detached copies."""

    def __init__(self, image, *, tiles_only=False):
        self.tiles = []
        if tiles_only:
            self.original = image
            self.image = None
            self.h, self.w = image.shape[:2]
        else:
            self.original = image.convert("RGB") if image.mode != "RGB" else image
            self.image = self.original.copy()
            self.w, self.h = self.image.size
        self.painted = []
        self.skipped = []
        self.seen = set()

    def add(self, pairs):
        for line, text in pairs:
            if line in self.seen:
                continue
            self.seen.add(line)
            (self.painted if self.paint(line, text) else self.skipped).append((line, text))
        return self.image

    def paint(self, line, translation):
        x, y, r, b = line.box
        if not translation or x < 0 or y < 0 or r > self.w or b > self.h or min(r - x, b - y) < 5:
            return False
        layout = _fit(translation, r - x, b - y, line.vertical)
        if not layout:
            # The hover preview can still show an unabridged translation.
            return False
        face, rows, pitch = layout
        # Clip glyph bearings and antialiasing to the assigned box.
        patch = (
            Image.fromarray(self.original[y:b, x:r])
            if self.image is None
            else self.original.crop(line.box)
        )
        d = ImageDraw.Draw(patch)
        w, h = patch.size
        bg, fg = _palette(patch, (0, 0, w, h))
        d.rounded_rectangle((0, 0, w - 1, h - 1), radius=min(6, h // 5), fill=bg)
        cy = (h - (len(rows) - 1) * pitch) / 2
        for row in rows:
            l, t, rr, bb = face.getbbox(row)
            d.text((round((w - l - rr) / 2), round(cy - (t + bb) / 2)), row, font=face, fill=fg)
            cy += pitch
        if self.image is None:
            self.tiles.append((x, y, patch))
        else:
            self.image.paste(patch, (x, y))
        return True


def render(image: Image.Image, pairs: list[tuple[Line, str]]):
    valid = [(ln, s) for ln, s in pairs if s]
    safe = indexed_layout([ln for ln, _ in valid])
    return Painter(image).add([(ln, valid[index][1]) for index, ln in safe])
