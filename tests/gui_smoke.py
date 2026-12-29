"""Exercise actual widgets and local engines, never read the desktop."""

from __future__ import annotations

import os
import sys
import time
from pathlib import Path

if "--native" not in sys.argv:
    os.environ["QT_QPA_PLATFORM"] = "offscreen"
from PySide6.QtCore import QEvent, QPoint, QPointF, Qt
from PySide6.QtGui import QCursor, QHoverEvent, QKeyEvent, QPainter
from PySide6.QtTest import QTest
from PySide6.QtWidgets import QApplication, QLabel, QPushButton

from paopao.app import Controller, prepare
from tests.scenes import screen


def wait_for(test, seconds=55):
    deadline = time.monotonic() + seconds
    while not test():
        if time.monotonic() > deadline:
            raise AssertionError("Timed out")
        from PySide6.QtWidgets import QApplication

        QApplication.processEvents()
        time.sleep(0.02)


def move_widget_mouse(widget, x, y):
    point = QPointF(x, y)
    event = QHoverEvent(QEvent.Type.HoverMove, point, widget.mapToGlobal(point), QPointF(0, 0))
    QApplication.sendEvent(widget, event)


def run():
    root = Path("artifacts")
    root.mkdir(exist_ok=True)
    path = root / "sample.png"
    screen("en").save(path)
    app = prepare()
    c = Controller(app, demo=path, test=True)
    c.worker.finished.connect(lambda num, img, pairs, txt: print("result", num, txt, flush=True))
    try:
        c.greet()
        wait_for(lambda: c.overlay.isVisible())
        if os.getenv("QT_QPA_PLATFORM") == "offscreen":
            c.overlay.setGeometry(0, 0, 1920, 1080)
            c.bubble.move(1780, 914)
        wait_for(lambda: c.overlay.pairs and c.bubble.angle < 0)
        print(c.overlay.status.text(), flush=True)
        assert len(c.overlay.pairs) == 7, c.overlay.pairs
        pic = c.overlay.grab()
        painter = QPainter(pic)
        painter.drawPixmap(c.bubble.pos() - c.overlay.pos(), c.bubble.grab())
        painter.end()
        assert pic.save(str(root / "desktop.png"))
        assert c.overlay.bar.grab().save(str(root / "toolbar.png"))
        win = c.overlay
        assert not win.windowFlags() & Qt.WindowType.WindowStaysOnTopHint
        assert not hasattr(win, "source")
        pos = win.bar.pos()
        assert pos.y() == 10
        move_widget_mouse(win, 30, 100)
        wait_for(lambda: win.folded, 3)
        assert not win.bar.isVisible() and win.mini.isVisible() and win.mini.y() == 0
        assert win.mini.grab().save(str(root / "collapsed.png"))
        move_widget_mouse(win, win.width() // 2, 2)
        assert win.bar.isVisible() and not win.folded
        move_widget_mouse(win, win.width() // 2, 30)
        assert not win.auto_fold.isActive()
        move_widget_mouse(win, 100, 120)
        wait_for(lambda: win.folded, 1)
        QTest.mouseClick(win.mini, Qt.MouseButton.LeftButton)
        assert win.bar.isVisible()
        QTest.mouseClick(win.fold_button, Qt.MouseButton.LeftButton)
        assert win.folded
        win.expand()
        original = c.overlay.original
        assert original.cacheKey() != c.overlay.translated.cacheKey()
        assert not hasattr(win, "compare")
        for child in win.bar.findChildren(QPushButton) + win.bar.findChildren(QLabel):
            assert not any(s in child.text() for s in ("原图", "原画", "Space", "空格"))

        def content():
            return win.grab().toImage().copy(0, 100, win.width(), win.height() - 100)

        translated = content()
        QTest.keyPress(c.overlay, Qt.Key.Key_Space)
        preview = content()
        assert c.overlay.held and preview != translated
        if original.size() == win.size():
            assert preview == original.toImage().copy(0, 100, win.width(), win.height() - 100)
        for kind in (QEvent.Type.KeyRelease, QEvent.Type.KeyPress):
            QApplication.sendEvent(
                win, QKeyEvent(kind, Qt.Key.Key_Space, Qt.KeyboardModifier.NoModifier, " ", True)
            )
            assert c.overlay.held
        QTest.keyRelease(c.overlay, Qt.Key.Key_Space)
        assert not c.overlay.held and content() == translated
        QTest.keyPress(win, Qt.Key.Key_Space)
        QApplication.sendEvent(win, QEvent(QEvent.Type.WindowDeactivate))
        assert not win.held and content() == translated
        QTest.keyRelease(win, Qt.Key.Key_Space)
        if app.platformName() == "offscreen":
            # Switch to another synthetic Qt window without reading the desktop.
            other = QLabel("Other application")
            other.setGeometry(80, 95, 350, 220)
            other.setStyleSheet("background:#d17a37")
            try:
                win.activateWindow()
                wait_for(win.isActiveWindow, 2)
                QTest.keyPress(win, Qt.Key.Key_Space)
                other.show()
                other.raise_()
                other.activateWindow()
                wait_for(other.isActiveWindow, 2)
                assert not win.held and win.isVisible()
                assert (
                    app.primaryScreen().grabWindow(0).toImage().pixelColor(98, 108).name() == "#d17a37"
                )
                QTest.keyClick(other, Qt.Key.Key_Escape)
                assert c.active
            finally:
                other.close()
            win.activateWindow()
            wait_for(win.isActiveWindow, 2)
            assert not win.held and content() == translated
        win.customContextMenuRequested.emit(QPoint(35, 120))
        assert any("按住 Space 查看原画" in a.text() for a in c.popup.actions())
        c.popup.close()
        QTest.mouseClick(c.overlay, Qt.MouseButton.LeftButton, pos=QPoint(15, 120))
        QTest.keyClick(win, Qt.Key.Key_Tab)
        assert win.bar.y() == pos.y()
        QTest.keyClick(c.overlay, Qt.Key.Key_Escape)
        assert not c.active and not c.overlay.isVisible()
        if app.platformName() == "offscreen":
            area = app.primaryScreen().availableGeometry()
            c.bubble.place_at(QPoint(area.left() + 6, area.top() + 160))
            tab = c.bubble.edge.tab
            home = c.bubble.edge.home
            assert c.bubble.geometry() == tab and not c.active
            QCursor.setPos(tab.center())
            wait_for(lambda: c.bubble.geometry() == home, 2)
            QCursor.setPos(home.center())
        QTest.mouseClick(c.bubble, Qt.MouseButton.LeftButton)
        wait_for(lambda: c.active and c.bubble.angle < 0 and len(c.overlay.pairs) > 0)
        print("Repeat", c.overlay.status.text(), flush=True)
        if app.platformName() == "offscreen":
            assert c.bubble.geometry() == home and c.bubble.edge.tab == tab
            QCursor.setPos(area.center())
            wait_for(lambda: c.bubble.geometry() == tab, 3)
            QCursor.setPos(tab.center())
            wait_for(lambda: c.bubble.geometry() == home, 2)
            QCursor.setPos(home.center())
        QTest.mouseClick(c.bubble, Qt.MouseButton.LeftButton)
        assert not c.active
        if app.platformName() == "offscreen":
            assert c.bubble.geometry() == home and c.bubble.edge.tab == tab
            QCursor.setPos(area.center())
            wait_for(lambda: c.bubble.geometry() == tab, 3)
            print("Dock preserved across pet clicks and translation")
        c.toggle()
        c.hide()
        QTest.qWait(200)
        assert not c.active and not c.overlay.isVisible()
        c.menu(c.bubble.pos())
        QTest.qWait(50)
        assert "翻译当前画面" in c.popup.actions()[1].text()
        assert any("按住 Space 查看原画" in a.text() for a in c.popup.actions())
        assert set(c.submenus) == {"device", "key"}
        assert not any("语言" in a.text() or "移动工具条" in a.text() for a in c.popup.actions())
        c.popup.close()
        # Cancel while the model is handling a new batch, then recover.
        new_image = root / "cancel-test.png"
        screen("ko").save(new_image)
        c.demo = new_image
        c.toggle()
        # Wait for a translation, not a startup /health check. Cancelling the
        # latter legitimately leaves no model process to test for release.
        wait_for(
            lambda: c.worker.engine.mt.ready and c.worker.engine.mt._pending and c.overlay.isVisible()
        )
        old = c.current
        c.hide()
        c.partial(old, None, [], "stale result")
        c.demo = path
        c.toggle()
        wait_for(lambda: c.active and c.bubble.angle < 0 and len(c.overlay.pairs) == 7)
        assert "stale" not in c.overlay.status.text()
        proc = c.worker.engine.mt.process
        assert proc is not None and proc.poll() is None
        c.unload()
        wait_for(lambda: c.worker.engine is None)
        assert proc.poll() is not None
        print("GUI smoke passed")
    finally:
        c.shutdown()
        app.quit()


if __name__ == "__main__":
    run()
