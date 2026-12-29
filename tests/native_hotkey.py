"""Windows tests. Hidden windows, no real key injection or screen capture."""

import ctypes as ct
from ctypes import wintypes as wt
from pathlib import Path

from PySide6.QtCore import QTimer
from PySide6.QtGui import QCursor

from paopao.app import ID_HOT, Controller, prepare
from tests.scenes import screen


def run():
    app = prepare()
    if app.platformName() != "windows":
        raise RuntimeError("Windows native platform required")
    img = Path("artifacts/native.png")
    img.parent.mkdir(exist_ok=True)
    screen("ru", True).save(img)
    area = app.primaryScreen().availableGeometry()
    y = area.top() + 110 if QCursor.pos().y() > area.center().y() else area.bottom() - 150

    class DockedController(Controller):
        def pref(self, key, default):
            return {"x": area.left(), "y": y}.get(key, default)

    c = DockedController(app, test=True)
    tab = c.bubble.edge.tab
    assert tab is not None and c.bubble.geometry() == tab and not c.active
    c.demo = img
    assert c.demo and c.test
    error = []

    def end(msg):
        if msg:
            error.append(msg)
        c.shutdown()
        app.quit()

    def notify():
        target = ct.windll.kernel32.GetCurrentThreadId()
        if not ct.windll.user32.PostThreadMessageW(target, 0x312, ID_HOT, 0):
            end("Unable to queue local hotkey")

    def start():
        if c.bubble.geometry() != tab or not c.bubble.edge.pointer.isActive():
            end("Not docked before the first translation")
            return
        print("Pet docked at startup", c.bubble.geometry(), flush=True)
        if not (c.hot.use("F8") or c.hot.use("Ctrl + Alt + Q")):
            end("Key registration failed")
            return
        print("Registered", c.hot.name, flush=True)
        notify()

    def finished(num, q, pairs, text):
        print(text, flush=True)
        if not pairs or not c.active or not any("钥匙" in s for _, s in pairs):
            end("Expected translation missing")
            return
        api = ct.windll.user32
        if c.bubble.edge.tab is None or c.bubble.geometry() != c.bubble.edge.tab:
            end(f"Unexpected docked width {c.bubble.width()}")
            return
        print("Pet at left edge", c.bubble.geometry(), flush=True)
        for win in (c.overlay, c.bubble):
            handle = wt.HWND(int(win.winId()))
            flags = wt.DWORD(0xFFFFFFFF)
            if not api.GetWindowDisplayAffinity(handle, ct.byref(flags)) or flags.value != 0:
                end(f"Unexpected display affinity on {win.windowTitle()} {flags.value}")
                return
            if win is c.overlay and api.GetWindowLongW(handle, -20) & 0x8:
                end("Translation window has WS_EX_TOPMOST")
                return
            print(win.windowTitle(), "WDA_NONE", flush=True)
        notify()
        QTimer.singleShot(
            100,
            lambda: end("Dock lost after dismissal" if c.active or c.bubble.geometry() != tab else ""),
        )

    c.worker.finished.connect(finished)
    QTimer.singleShot(0, start)
    QTimer.singleShot(25000, lambda: end("Timed out"))
    app.exec()
    if error:
        raise AssertionError(error)
    print("Native test OK")


if __name__ == "__main__":
    run()
