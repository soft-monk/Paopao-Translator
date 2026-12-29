"""Reuse exact pixels only. No source pictures survive a run of the worker."""

from __future__ import annotations

import hashlib
import re
from collections import OrderedDict
from dataclasses import replace

import cv2
import numpy as np

from .core import check
from .layout import intersection

TILE = 64


def fingerprint(rgb):
    h, w = rgb.shape[:2]
    # Keep one digest per tile. A one-pixel numeric change must invalidate its tile.
    return tuple(
        hashlib.sha256(rgb[y : y + TILE, x : x + TILE].tobytes()).digest()[:16]
        for y in range(0, h, TILE)
        for x in range(0, w, TILE)
    )


def hits(a, b):
    return min(intersection(a, b)) > 0


def union(a, b):
    return min(a[0], b[0]), min(a[1], b[1]), max(a[2], b[2]), max(a[3], b[3])


def grow(a, margin, w, h):
    return max(0, a[0] - margin), max(0, a[1] - margin), min(w, a[2] + margin), min(h, a[3] + margin)


def area(a):
    return (a[2] - a[0]) * (a[3] - a[1])


def changes(old, current, w, h):
    cols = (w + TILE - 1) // TILE
    diff = np.fromiter((a != b for a, b in zip(old, current)), dtype=np.uint8).reshape(-1, cols)
    if diff.sum() > diff.size * 0.22:
        return []
    _, _, stats, _ = cv2.connectedComponentsWithStats(diff)
    if len(stats) > 9:
        return []
    return [
        grow((int(x) * TILE, int(y) * TILE, int(x + dx) * TILE, int(y + dy) * TILE), 8, w, h)
        for x, y, dx, dy, n in stats[1:]
    ]


class Frames:
    def __init__(self):
        self.recent = OrderedDict()
        self.kind = "full"
        self.regions = 0

    def read(self, image, lang, vision, cancel):
        pixels = np.asarray(image)
        h, w = pixels.shape[:2]
        sig = fingerprint(pixels)
        key = (lang, w, h, sig)
        check(cancel)
        self.regions = 0
        if key in self.recent:
            self.recent.move_to_end(key)
            self.kind = "frame"
            return self.recent[key]
        self.kind = "full"
        lines = None
        if self.recent:
            prev = next(reversed(self.recent))
            if prev[:3] == key[:3]:
                masks = changes(prev[-1], sig, w, h)
                if masks:
                    lines = self.partial(pixels, self.recent[prev], masks, vision, lang, cancel)
        if lines is None:
            self.regions = 0
            lines = vision.read(pixels, lang, cancel)
        else:
            self.kind = "region"
        check(cancel)
        self.recent[key] = lines
        if len(self.recent) > 5:
            self.recent.popitem(last=False)
        return lines

    def partial(self, pixels, previous, masks, vision, lang, cancel):
        h, w = pixels.shape[:2]
        # Include the whole old label when only its last digit changed.
        # Extra context is for detection only, not permission to replace neighbors.
        kept = [line for line in previous if not any(hits(m, line.box) for m in masks)]
        changed = len(previous) - len(kept)
        # Switching a language, dialog or page can preserve almost all the
        # background. Let the detector see the page as a whole in that case.
        if changed > max(2, len(previous) // 3) or (len(masks) > 2 and not previous):
            return None
        rois = []
        for m in masks:
            focus = m
            for line in previous:
                if hits(m, line.box):
                    focus = union(focus, line.box)
            rect = grow(focus, 56, w, h)
            for old in list(rois):
                if hits(rect, old):
                    rois.remove(old)
                    rect = union(rect, old)
            rois.append(rect)
        if len(rois) > 4 or sum(map(area, rois)) > w * h * 0.47:
            return None
        added = []
        english = {
            re.sub(r"\d+", "#", line.text)
            for line in previous
            if line.lang == "en" and line.confidence >= 0.93
        }
        for x, y, r, b in rois:
            check(cancel)
            # A uniform patch means deleted text. Never retain it.
            patch = pixels[y:b, x:r]
            if not np.all(patch == patch[0, 0]):
                focus = [
                    (l - x, t - y, u - x, v - y)
                    for l, t, u, v in masks
                    if hits((x, y, r, b), (l, t, u, v))
                ]
                new = vision.read(patch, lang, cancel, local=True, focus=focus, english=english)
                for item in new:
                    l, t, u, v = item.box
                    box = (l + x, t + y, u + x, v + y)
                    if not any(hits(m, box) for m in masks):
                        continue
                    if (
                        (x and l <= 2)
                        or (y and t <= 2)
                        or (r < w and u >= r - x - 2)
                        or (b < h and v >= b - y - 2)
                    ):
                        return None
                    added.append(replace(item, box=box))
        # A partial crop can split one sentence into separate words. Do not
        # translate these as independent UI labels without page context.
        if changed and len(added) > changed:
            return None
        self.regions = len(rois)
        return sorted(kept + added, key=lambda line: (line.box[1], line.box[0]))
