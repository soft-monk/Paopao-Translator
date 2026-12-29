"""Exercise the actual pet on a virtual screen. No OS pointer or desktop access."""

import os
import time

os.environ["QT_QPA_PLATFORM"] = "offscreen"

from PySide6.QtCore import QEvent, QPoint, QPointF, QRect, Qt
from PySide6.QtGui import QCursor, QMouseEvent
from PySide6.QtTest import QTest
from PySide6.QtWidgets import QApplication, QMenu

from paopao.app import Controller, prepare
from paopao.edge import EDGE_DISTANCE, LEAVE_MS, SLIDE_MS
from paopao.widgets import Bubble

LEFT = Qt.MouseButton.LeftButton


def drag_to(b, target):
    start = b.rect().center()
    QTest.mousePress(b, LEFT, pos=start)
    delta = target - b.pos()
    dest = b.mapToGlobal(start) + delta
    QCursor.setPos(dest)
    move = QMouseEvent(
        QEvent.Type.MouseMove,
        QPointF(start + delta),
        QPointF(dest),
        Qt.MouseButton.NoButton,
        LEFT,
        Qt.KeyboardModifier.NoModifier,
    )
    QApplication.sendEvent(b, move)
    QTest.mouseRelease(b, LEFT, pos=b.mapFromGlobal(dest))


def wait_until(condition, timeout=1100):
    deadline = time.monotonic() + timeout / 1000
    while not condition():
        assert time.monotonic() < deadline, "Timed out waiting for pet"
        QTest.qWait(10)


def check_restart(app, area):
    """Start two controllers with the same isolated position, without touching user preferences."""
    values = {}

    class SavedPosition(Controller):
        def pref(self, key, default):
            return values.get(key, default)

        def store(self, key, value):
            values[key] = value

    pt = QPoint(area.right() + 1 - Bubble.SIZE - 8, area.top() + 84)
    c = SavedPosition(app, test=True)
    try:
        b = c.bubble
        assert not c.active and b.edge.home is None
        drag_to(b, pt)
        assert not c.active and b.edge.full_geometry().topLeft() == pt
        QCursor.setPos(area.center())
        wait_until(lambda: b.geometry() == b.edge.tab, 1850)
        c.save_position()
        assert values == {"x": pt.x(), "y": pt.y()}
        assert c.worker.engine is None
        tab = b.geometry()
    finally:
        c.shutdown()
        app.removeEventFilter(c)
    saved = SavedPosition(app, test=True)
    try:
        pet = saved.bubble
        assert not saved.active and pet.geometry() == tab and pet.edge.pointer.isActive()
        assert pet.edge.full_geometry().topLeft() == pt
        for _ in range(3):
            saved.toggle()
            saved.hide()
        QTest.qWait(160)
        assert pet.geometry() == tab and saved.worker.engine is None
        QCursor.setPos(tab.center())
        wait_until(lambda: pet.width() == pet.SIZE)
        assert pet.pos() == pt
        saved.toggle()
        saved.hide()
        assert pet.pos() == pt and pet.width() == pet.SIZE
        QCursor.setPos(area.center())
        wait_until(lambda: pet.geometry() == tab, 1850)
        saved.reset_position()
        assert pet.geometry() == tab and pet.edge.full_geometry().topLeft() == pt
        assert values == {"x": pt.x(), "y": pt.y()}
        print("Idle drag, collapsed restart, toggle, cancellation and restore OK")
    finally:
        saved.shutdown()
        app.removeEventFilter(saved)


def run():
    app = prepare()
    assert app.platformName() == "offscreen"
    b = Bubble()
    edge = b.edge
    drops = []
    taps = []
    b.placed.connect(lambda: drops.append(b.geometry()))
    b.tapped.connect(lambda: taps.append(True))
    bounds = app.primaryScreen().availableGeometry()
    center = bounds.center()
    menu = QMenu()
    menu.addAction("Test")
    try:
        QCursor.setPos(center)
        b.show()
        for side in ("left", "right"):
            x = (
                bounds.left() + EDGE_DISTANCE
                if side == "left"
                else bounds.right() + 1 - b.SIZE - EDGE_DISTANCE
            )
            home = QRect(x, 130, b.SIZE, b.SIZE)
            b.setGeometry(home)
            QTest.qWait(70)
            assert not edge.pointer.isActive() and b.geometry() == home
            original = b.grab().toImage()
            b.place_at(home.topLeft())
            tab = edge.tab
            assert bounds.contains(edge.hotspot) and bounds.contains(edge.hover_area)
            wait_until(lambda rect=tab: b.geometry() == rect)
            position = original.width() - b.grab().width() if side == "left" else 0
            assert b.grab().toImage() == original.copy(position, 0, b.grab().width(), original.height())
            assert not drops
            # The gap between the pointer at the screen edge and the fully
            # revealed pet should never cause an open/close loop.
            point = QPoint(bounds.left() if side == "left" else bounds.right(), tab.center().y())
            QCursor.setPos(point)
            wait_until(lambda rect=home: b.geometry() == rect)
            QTest.qWait(LEAVE_MS + 120)
            assert b.geometry() == home and not edge.delay.isActive()
            menu.popup(center)
            QCursor.setPos(center)
            QTest.qWait(LEAVE_MS + 140)
            assert b.geometry() == home
            menu.close()
            wait_until(edge.delay.isActive)
            QTest.qWait(180)
            QCursor.setPos(point)
            wait_until(lambda: not edge.delay.isActive())
            t = time.monotonic()
            QCursor.setPos(center)
            QTest.qWait(LEAVE_MS - 130)
            assert b.geometry() == home
            wait_until(lambda rect=tab: b.geometry() == rect)
            assert time.monotonic() - t >= LEAVE_MS / 1000
            # Cancelling during animation must stop even the last frame.
            QCursor.setPos(point)
            wait_until(lambda rect=tab: rect.width() < b.width() < b.SIZE)
            edge.detach()
            QTest.qWait(SLIDE_MS + 100)
            assert b.geometry() == home and not edge.pointer.isActive() and not edge.delay.isActive()
            QCursor.setPos(center)
            print(side, "fold, clipped artwork, hover, menu, delay, cancel OK")
        b.place_at(center)
        assert edge.home is None and not edge.pointer.isActive()
        drag_to(b, QPoint(0, 165))
        assert b.geometry() == QRect(0, 165, b.SIZE, b.SIZE) and edge.home == b.geometry()
        assert drops == [b.geometry()] and not taps
        QCursor.setPos(center)
        wait_until(lambda: b.geometry() == edge.tab, 1850)
        # Start a drag from the narrow strip before it can finish expanding.
        drag_to(b, QPoint(240, 240))
        assert edge.home is None and b.width() == b.SIZE and not edge.pointer.isActive()
        assert b.pos() == QPoint(240, 240)
        assert len(drops) == 2 and not taps
        assert b.pos() == QPoint(240, 240)
        print("Dragging into and out of a dock without translating OK")
        b.place_at(QPoint(bounds.right() + 1 - b.SIZE, 250))
        home = edge.full_geometry()
        wait_until(lambda: b.geometry() == edge.tab)
        QTest.mouseClick(b, LEFT, pos=b.rect().center())
        wait_until(lambda: b.geometry() == home)
        assert taps == [True] and edge.home == home
        for _ in range(4):
            b.place_at(home.topLeft())
            QTest.qWait(50)
        QTest.qWait(SLIDE_MS + 100)
        assert b.geometry() == edge.tab and len(drops) == 2
        print("Tab click and repeated placement OK")
        edge.detach()
        b.hide()
        check_restart(app, bounds)
    finally:
        menu.close()
        edge.detach()
        b.close()
        app.quit()


if __name__ == "__main__":
    run()
