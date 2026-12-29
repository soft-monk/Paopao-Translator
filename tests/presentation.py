"""Check that the same tile lands on the same pixels across Qt display scales."""

import os

os.environ["QT_QPA_PLATFORM"] = "offscreen"

import numpy as np
from PIL import Image, ImageDraw
from PySide6.QtCore import QPoint, Qt
from PySide6.QtGui import QCursor, QPixmap
from PySide6.QtTest import QTest

from paopao.app import Controller, prepare, rgb_view, to_qimage
from paopao.core import Line
from paopao.render import Painter


def run():
    app = prepare()
    assert app.platformName() == "offscreen"
    c = Controller(app, test=True)
    try:
        size = (1151, 771)
        src = Image.new("RGB", size, "#153146")
        pairs = []
        for i, (x, y) in enumerate([(40, 195), (851, 366), (413, 611)]):
            box = (x, y, x + 211, y + 38)
            ImageDraw.Draw(src).rectangle(box, fill="#224258")
            pairs.append((Line(box, "Apply", "en", 0.99), "确认设置" if i != 1 else "应用"))
        raw = to_qimage(src)
        assert np.array_equal(rgb_view(raw), np.asarray(src))
        c.active = True
        c.overlay.begin(app.primaryScreen().geometry(), QPixmap.fromImage(raw))
        worker = Painter(rgb_view(raw), tiles_only=True)
        for i in range(1, len(pairs) + 1):
            worker.add(pairs[:i])
            patches = [(x, y, to_qimage(tile)) for x, y, tile in worker.tiles]
            worker.tiles.clear()
            c.partial(c.current, patches, pairs[:i], "test")
        win = c.overlay
        expect = to_qimage(Painter(src).add(pairs))
        result = win.translated.toImage()
        assert result == expect.convertToFormat(result.format())
        assert win.original.toImage() == raw.convertToFormat(win.original.toImage().format())
        for line, z in pairs:
            l, t, r, b = line.box
            q = QPoint(
                round((l + r) * win.width() / (2 * size[0])),
                round((t + b) * win.height() / (2 * size[1])),
            )
            QCursor.setPos(win.mapToGlobal(q))
            win.show_tip()
            assert win.tip.isVisible() and win.dst_text.text() == z
            win.tip.hide()
        QTest.keyPress(win, Qt.Key.Key_Space)
        assert win.held
        QTest.keyRelease(win, Qt.Key.Key_Space)
        assert not win.held
        print(
            "Pixel alignment, full original, three consecutive patches and hover OK",
            win.devicePixelRatioF(),
        )
    finally:
        c.shutdown()
        app.quit()


if __name__ == "__main__":
    run()
