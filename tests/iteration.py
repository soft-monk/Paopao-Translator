"""Comparable user-facing latency on a virtual screen, using synthetic images only."""

from __future__ import annotations

import json
import os
import sys
import time
from pathlib import Path

os.environ["QT_QPA_PLATFORM"] = "offscreen"
ROOT = Path(__file__).resolve().parents[1]
WARM = "--warm" in sys.argv
GPU = "--gpu" in sys.argv
from PIL import ImageDraw, ImageFont
from PySide6.QtGui import QPixmap

from paopao.app import Controller, prepare
from paopao.widgets import Overlay
from tests.scenes import screen


def screens():
    first = screen("en")
    yield "menu-first", first
    yield "menu-repeat", first
    local = first.copy()
    d = ImageDraw.Draw(local)
    d.rectangle((1254, 455, 1670, 515), fill="#151f32")
    d.text(
        (1264, 485),
        "Quantity: 27",
        font=ImageFont.truetype("segoeui.ttf", 31),
        fill="#fff2d9",
        anchor="lm",
    )
    yield "amount-change", local
    move = local.copy()
    ImageDraw.Draw(move).rectangle((50, 100, 75, 125), fill="#ff2121")
    yield "background-change", move
    yield "back-to-menu", first
    for lang in ("ja", "ko", "ru"):
        yield lang, screen(lang)
    fresh = screen("en", True)
    d = ImageDraw.Draw(fresh)
    d.rectangle((300, 870, 1580, 990), fill="#121c29")
    d.text(
        (960, 926),
        "The bridge is closed until tomorrow.",
        font=ImageFont.truetype("segoeui.ttf", 40),
        anchor="mm",
        fill="white",
    )
    yield "unseen-en", fresh
    yield "repeat-en", fresh


def run():
    app = prepare()
    assert app.platformName() == "offscreen"
    from paopao.app import to_qimage

    items = [(label, QPixmap.fromImage(to_qimage(img))) for label, img in screens()]
    out = ROOT / "artifacts"
    out.mkdir(exist_ok=True)
    rows = []
    original = Overlay.paintEvent
    state = {}

    def record(w, e):
        original(w, e)
        if not state or not w.pairs or w.translated is w.original:
            return
        t = round(1000 * (time.perf_counter() - state["start"]), 2)
        state.setdefault("first_ms", t)
        if w.ready:
            state["full_ms"] = t

    Overlay.paintEvent = record

    class Simulated(Controller):
        def capture(self, serial):
            if self.active and serial == self.current:
                self.process(self.simulated)
                self.overlay.setGeometry(0, 0, 1920, 1080)

    ctrl = Simulated(app, test=True)
    if GPU:
        ctrl.mode = "gpu"
    ctrl.worker.anticipate = True
    try:
        preload = 0
        if WARM:
            start = time.perf_counter()
            ctrl.prepare_models()
            while not (
                ctrl.worker.engine
                and "opus" in ctrl.worker.engine.fast.loaded
                and ("m2m" in ctrl.worker.engine.fast.loaded or time.perf_counter() - start >= 6)
            ):
                app.processEvents()
                if time.perf_counter() - start > 30:
                    raise TimeoutError("Model preloading failed")
                time.sleep(0.01)
            preload = round(time.perf_counter() - start, 3)
            print("Preload", preload, "s", list(ctrl.worker.engine.fast.loaded))
        for name, pm in items:
            ctrl.simulated = pm
            state.clear()
            state.update(case=name, start=time.perf_counter())
            ctrl.toggle()
            while "full_ms" not in state:
                app.processEvents()
                if ctrl.overlay.ready and not ctrl.overlay.pairs:
                    raise AssertionError(ctrl.overlay.status.text())
                if time.perf_counter() - state["start"] > 100:
                    raise TimeoutError(name)
                time.sleep(0.002)
            row = {k: v for k, v in state.items() if k != "start"}
            pairs = ctrl.overlay.pairs
            row["pairs"] = len(pairs)
            if name == "menu-first" and WARM:
                row["preload_s"] = preload
                row["loaded"] = list(ctrl.worker.engine.fast.loaded)
            if name in (
                "menu-first",
                "menu-repeat",
                "amount-change",
                "background-change",
                "back-to-menu",
                "ja",
                "ko",
                "ru",
            ):
                assert len(pairs) == 7, (name, pairs)
            print(row, flush=True)
            row["translations"] = [(x.text, s) for x, s in pairs]
            if name in ("amount-change", "background-change"):
                assert any("27" in x.text and "27" in z for x, z in pairs), pairs
            if name in ("menu-first", "back-to-menu"):
                assert any("25" in x.text and "25" in z for x, z in pairs), pairs
            rows.append(row)
            ctrl.hide()
            app.processEvents()
            time.sleep(0.04)
    finally:
        ctrl.shutdown()
        app.quit()
        Overlay.paintEvent = original
        filename = "latency-v2-warm.json" if WARM else "latency-v2.json"
        if GPU:
            filename = filename.replace(".json", "-gpu.json")
        (out / filename).write_text(json.dumps(rows, ensure_ascii=False, indent=2), encoding="utf-8")


if __name__ == "__main__":
    run()
