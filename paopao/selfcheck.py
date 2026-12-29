"""Built-in self-check runs against a Qt in-memory display only."""

import sys
import time
from threading import Event

from PySide6.QtCore import QPoint, Qt
from PySide6.QtWidgets import QLabel

from .app import Controller, prepare
from .core import Line, missing


def check_routes(pipeline):
    # A failed optional runtime must not go unnoticed behind the normal
    # fallback when validating a newly built release.
    from .translate import Translator

    sample = [
        Line((0, 0, 400, 40), "Open the gate before sunset.", "en", 1),
        Line((0, 50, 400, 90), "出口はどこですか？", "ja", 1),
        Line((0, 100, 400, 140), "Не выключайте компьютер.", "ru", 1),
    ]
    probe = Translator(pipeline.mt, pipeline.fast)
    results, total = probe.translate(sample, "cpu", Event())
    if total != 3 or len(results) != 3:
        return 20
    if any(probe.stats[name] != 1 for name in ("opus", "m2m", "hy")):
        return 21
    if not (
        "门" in results[0][1]
        and "出口" in results[1][1]
        and any(c in results[2][1] for c in ("不", "勿", "别", "禁止"))
    ):
        return 22
    return 0


def run():
    if missing():
        return 10

    def local_only(name, args):
        if name == "socket.connect":
            address = args[1]
            if not isinstance(address, tuple) or address[0] != "127.0.0.1":
                raise PermissionError("Offline self-test blocked external access")

    sys.addaudithook(local_only)
    app = prepare()
    if app.platformName() != "offscreen":
        return 11
    fixture = QLabel("Open the gate before sunset.")
    fixture.setStyleSheet("background:#101d35;color:#ffffff;font-size:35px;")
    fixture.setGeometry(app.primaryScreen().geometry())
    fixture.setAlignment(Qt.AlignmentFlag.AlignCenter)
    fixture.show()
    app.processEvents()
    c = Controller(app, test=True)
    area = app.primaryScreen().availableGeometry()
    c.bubble.place_at(QPoint(area.right() + 1 - c.bubble.SIZE, area.top() + 92))
    tab = c.bubble.edge.tab
    home = c.bubble.edge.full_geometry()
    start = time.monotonic()
    try:
        if tab is None or c.bubble.geometry() != tab or c.active:
            return 19
        c.toggle()
        while time.monotonic() - start < 60:
            app.processEvents()
            time.sleep(0.015)
            if c.overlay.isVisible() and c.bubble.angle < 0:
                pairs = c.overlay.pairs
                if not any("gate" in ln.text.lower() and "门" in z for ln, z in pairs):
                    return 12
                if c.overlay.original.toImage() == c.overlay.translated.toImage():
                    return 13
                # Capture the result a second time on this virtual display,
                # independently of the model's in-memory output. Avoid all
                # controls by sampling only the translated line.
                app.processEvents()
                line, _ = next((line, z) for line, z in pairs if "gate" in line.text.lower())
                left, top, right, bottom = line.box
                box = (left, top, right - left, bottom - top)
                captured = app.primaryScreen().grabWindow(0).toImage().copy(*box)
                expected = c.overlay.translated.toImage().copy(*box)
                if captured.isNull() or captured != expected.convertToFormat(captured.format()):
                    return 16
                if c.bubble.geometry() != tab or c.bubble.edge.full_geometry() != home:
                    return 17
                c.hide()
                if c.overlay.isVisible() or c.active:
                    return 14
                if c.bubble.geometry() != tab or not c.bubble.edge.pointer.isActive():
                    return 18
                return check_routes(c.worker.engine)
        return 15
    finally:
        c.shutdown()
        fixture.close()
        app.quit()
