from __future__ import annotations

from dataclasses import dataclass
from time import perf_counter

from .core import ROOT, Line, check
from .fastmt import FastMT
from .layout import allocate
from .lexicon import Lexicon
from .localmt import LocalMT
from .regions import Frames
from .translate import Translator
from .vision import KANA, Vision, region_language


@dataclass
class Result:
    pairs: list[tuple[Line, str]]
    lines: list[Line]
    requested: int
    ocr: float
    mt: float
    cached: bool
    device: str | None
    stats: dict
    warning: str


class Pipeline:
    """Single inference thread. Caches contain hashes and text, never source frames."""

    def __init__(self, config_dir=ROOT):
        self.vision = Vision()
        self.mt = LocalMT()
        self.fast = FastMT()
        self.words = Lexicon(config_dir)
        self.translator = Translator(self.mt, self.fast, self.words)
        self.frames = Frames()

    def prepare(self, mode):
        self.vision.set_mode(mode)
        self.vision.session("det")
        self.vision.session("ja")
        self.fast.load("opus")
        if self.vision.detector == "gpu":
            import numpy as np

            self.vision.detect(np.zeros((544, 960, 3), dtype=np.uint8))

    def prepare_languages(self, pending):
        """Yield between small loads. The large model stays on demand."""
        for name in ("ko", "ru", "en"):
            if pending():
                return
            self.vision.session(name)
        if not pending():
            import psutil

            if psutil.virtual_memory().available >= 4 * 1024**3:
                self.fast.load("m2m")

    def run(self, image, lang, mode, cancel, report=None):
        check(cancel)
        start = perf_counter()
        self.words.refresh()
        self.vision.set_mode(mode)
        self.vision.stats = {}
        lines = self.frames.read(image, lang, self.vision, cancel)
        if self.frames.kind == "region" and lang == "auto":
            # Revisit ambiguous labels when local kana evidence has changed.
            neighbors = [x.box for x in lines if KANA.search(x.text) and x.confidence >= 0.7]
            lines = [
                Line(x.box, x.text, region_language(x.text, x.box, neighbors), x.confidence, x.vertical)
                for x in lines
            ]
        safe = allocate(lines)
        check(cancel)
        t = perf_counter()
        pairs, total = self.translator.translate(safe, mode, cancel, report)
        check(cancel)
        stats = {
            **self.vision.stats,
            **self.translator.stats,
            "frame": self.frames.kind,
            "regions": self.frames.regions,
            "filtered": len(safe) - total,
            "overlap_dropped": len(lines) - len(safe),
            "detector": self.vision.detector,
        }
        actual = self.mt.actual if stats["hy"] else self.vision.detector
        warning = self.words.status
        if stats.get("engine_error"):
            warning = "大模型暂不可用，已保留可用译文"
        elif self.fast.disabled:
            warning = "快速模型不可用，已回退"
        return Result(
            pairs,
            safe,
            total,
            t - start,
            perf_counter() - t,
            self.frames.kind == "frame",
            actual,
            stats,
            warning,
        )

    def close(self):
        self.mt.close()
        self.translator.cache.clear()
        self.frames.recent.clear()
        self.vision.crops.clear()
        self.vision.sessions.clear()
        self.vision.charsets.clear()
        self.fast.close()
        from .render import _measure

        _measure.cache_clear()
