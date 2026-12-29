"""Allocate safe rectangles before any translation is painted on the snapshot."""

from __future__ import annotations

from dataclasses import replace

from .core import Line


def intersection(a, b):
    return (min(a[2], b[2]) - max(a[0], b[0]), min(a[3], b[3]) - max(a[1], b[1]))


def _split(a, b):
    """Trim only the common strip. Never shift a label to another location."""
    dx = abs(a[0] + a[2] - b[0] - b[2]) / max(1, a[2] - a[0] + b[2] - b[0])
    dy = abs(a[1] + a[3] - b[1] - b[3]) / max(1, a[3] - a[1] + b[3] - b[1])
    for axis in (1, 0) if dy >= dx else (0, 1):
        lo, hi = axis, axis + 2
        first, second = (a, b) if a[lo] + a[hi] <= b[lo] + b[hi] else (b, a)
        if first[lo] >= second[lo] or first[hi] >= second[hi]:
            continue
        lower = max(second[lo], first[lo] + 5)
        upper = min(first[hi], second[hi] - 5)
        if lower > upper:
            continue
        cut = max(lower, min(upper, (first[hi] + second[lo]) // 2))
        first[hi] = second[lo] = cut
        return True
    return False


def indexed_layout(lines: list[Line]) -> list[tuple[int, Line]]:
    """Keep all language regions, including untranslatable neighbors, as obstacles."""
    if len(lines) < 2:
        return list(enumerate(lines))
    entries = []
    # Near-identical boxes occur with a second OCR pass. Drop the weaker
    # detection, but keep the same string at separate locations.
    for idx, line in sorted(enumerate(lines), key=lambda x: -x[1].confidence):
        box = list(line.box)
        w, h = box[2] - box[0], box[3] - box[1]
        if w <= 0 or h <= 0:
            continue
        adjustments = []
        for _, other in entries:
            if other[1] >= box[3] or other[3] <= box[1] or other[0] >= box[2] or other[2] <= box[0]:
                continue
            iw, ih = intersection(box, other)
            area_other = (other[2] - other[0]) * (other[3] - other[1])
            clipped = other.copy()
            if iw * ih >= 0.72 * max(w * h, area_other) or not _split(box, clipped):
                break
            adjustments.append((other, clipped))
        else:
            # A duplicate rejected later must not shrink earlier neighbors.
            for old, new in adjustments:
                old[:] = new
            entries.append((idx, box))
    return sorted(
        ((idx, replace(lines[idx], box=tuple(b))) for idx, b in entries),
        key=lambda x: (x[1].box[1], x[1].box[0]),
    )


def allocate(lines: list[Line]) -> list[Line]:
    return [line for _, line in indexed_layout(lines)]
