"""Docking follows the pet's position, independently of the translation window."""

from __future__ import annotations

from PySide6.QtCore import QEasingCurve, QObject, QPropertyAnimation, QRect, Qt, QTimer
from PySide6.QtGui import QCursor
from PySide6.QtWidgets import QApplication

EDGE_DISTANCE = 16
# The pet drawing includes about 8 logical pixels of transparent padding.
TAB_WIDTH = 16
LEAVE_MS = 1000
SLIDE_MS = 180


def tab_rect(home: QRect, area: QRect) -> QRect | None:
    """Keep the whole native window inside this display, even at a shared edge."""
    if not area.contains(home) or home.width() <= TAB_WIDTH:
        return None
    left = home.left() - area.left()
    right = area.right() - home.right()
    if min(left, right) > EDGE_DISTANCE:
        return None
    x = area.left() if left <= right else area.right() + 1 - TAB_WIDTH
    return QRect(x, home.y(), TAB_WIDTH, home.height())


class EdgeSlide(QObject):
    """Only the user's full-size position is persistent. Dragging resets the anchor."""

    def __init__(self, pet):
        super().__init__(pet)
        self.pet = pet
        self.home = self.tab = None
        self.expanded = False
        self.slide = QPropertyAnimation(pet, b"geometry", self)
        self.slide.setEasingCurve(QEasingCurve.Type.OutCubic)
        self.slide.setDuration(SLIDE_MS)
        # The pointer can be in the transparent margin, or in the gap between
        # the revealed pet and the screen edge. Enter/leave alone would flap.
        self.pointer = QTimer(self)
        self.pointer.setInterval(60)
        self.pointer.timeout.connect(self.track)
        self.delay = QTimer(self)
        self.delay.setTimerType(Qt.TimerType.PreciseTimer)
        self.delay.setSingleShot(True)
        self.delay.setInterval(LEAVE_MS)
        self.delay.timeout.connect(self.retract_if_away)

    def full_geometry(self):
        """The last full-size position, also while folded or mid-animation."""
        return self.home if self.home is not None else self.pet.geometry()

    def attach(self, *, after_drag=False):
        if self.home is not None:
            return
        home = self.pet.geometry()
        screen = QApplication.screenAt(home.center()) or self.pet.screen()
        area = screen.availableGeometry()
        tab = tab_rect(home, area)
        if tab is None:
            return
        self.home, self.tab = home, tab
        self.hotspot = tab.adjusted(-4, 0, 4, 0).intersected(area)
        self.hover_area = home.united(tab).adjusted(-3, -3, 3, 3).intersected(area)
        # Restore an already docked pet before its first paint. After a drag
        # keep it under the pointer until the normal leave delay expires.
        self.expanded = after_drag
        if not after_drag:
            self.pet.setGeometry(tab)
        self.pointer.start()

    def detach(self):
        self.pointer.stop()
        self.delay.stop()
        self.slide.stop()
        if self.home is not None:
            home = self.home
            self.home = self.tab = None
            self.expanded = False
            self.pet.setGeometry(home)
            self.pet.update()

    def paint_offset(self):
        if self.home is not None and self.tab.left() <= self.home.left():
            return self.pet.width() - self.home.width()
        return 0

    def near_tab(self):
        return self.hotspot.contains(QCursor.pos())

    def stay_open(self):
        return (
            self.pet.down is not None
            or QApplication.activePopupWidget() is not None
            or self.hover_area.contains(QCursor.pos())
        )

    def track(self):
        if self.home is None or not self.pet.isVisible():
            return
        if not self.expanded:
            if self.near_tab() and QApplication.activePopupWidget() is None:
                self.animate(True)
        elif self.stay_open():
            self.delay.stop()
        elif not self.delay.isActive():
            self.delay.start()

    def retract_if_away(self):
        if self.home is not None and self.expanded and not self.stay_open():
            self.animate(False)

    def animate(self, expand):
        self.slide.stop()
        self.delay.stop()
        self.expanded = expand
        self.slide.setStartValue(self.pet.geometry())
        self.slide.setEndValue(self.home if expand else self.tab)
        self.slide.start()
