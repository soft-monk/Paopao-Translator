"""Small, keyboard-friendly desktop controls. No screen capture in this module."""

from PySide6.QtCore import QEvent, QPoint, QRectF, Qt, QTimer, Signal
from PySide6.QtGui import (
    QBrush,
    QColor,
    QCursor,
    QIcon,
    QPainter,
    QPainterPath,
    QPen,
    QPixmap,
    QRadialGradient,
)
from PySide6.QtWidgets import (
    QApplication,
    QFrame,
    QHBoxLayout,
    QLabel,
    QPushButton,
    QVBoxLayout,
    QWidget,
)

from .edge import EdgeSlide

TOP = (
    Qt.WindowType.FramelessWindowHint
    | Qt.WindowType.WindowStaysOnTopHint
    | Qt.WindowType.Tool
    | Qt.WindowType.NoDropShadowWindowHint
)
LEFT = Qt.MouseButton.LeftButton
RIGHT = Qt.MouseButton.RightButton
ARROW = Qt.CursorShape.PointingHandCursor

QSS = """
QWidget { font-family:'Microsoft YaHei UI','Microsoft YaHei'; font-size:13px; color:#f1f6ff }
QFrame#panel, QFrame#info { background:#142339; border:1px solid #40546a; border-radius:18px }
QFrame#panel QLabel { color:#d2e1ef; padding:0px 5px; }
QLabel#brand { font-weight:700; font-size:15px; color:#f8ffff }
QLabel#hint { color:#a7bed7; font-size:12px }
QPushButton { border:none; padding:7px 11px; background:#273b54; border-radius:11px; font-weight:500 }
QPushButton:hover { background:#395571 }
QPushButton:pressed, QPushButton:checked { background:#376d75; color:white }
QPushButton#done { background:#97ead9; color:#103838; font-weight:600 }
QPushButton#done:hover { background:#cefff3 }
QPushButton#mini {background:#142339; border:1px solid #507488; border-top:0; border-bottom-left-radius:13px; border-bottom-right-radius:13px; border-top-left-radius:0; border-top-right-radius:0; padding:0}
QPushButton#mini:hover {background:#22445c}
QPushButton#fold { background:transparent; padding:0 }
QPushButton#fold:hover { background:#395571 }
QMenu { background:#15253b; color:white; border:1px solid #385269; padding:6px }
QMenu::item { border-radius:6px; padding:8px 23px 8px 12px }
QMenu::item:selected { background:#27576a; color:#c9fff4 }
QMenu::item:disabled { color:#8ba8c2; font-size:12px }
QMenu::separator { height:1px; background:#33475e; margin:5px 8px }
QToolTip { background:#132438; color:white; padding:6px; border:1px solid #406176 }
"""


def pet_paint(p, size=80, blink=False, hovered=False, busy=-1):
    p.save()
    p.setRenderHint(QPainter.RenderHint.Antialiasing)
    p.scale(size / 80, size / 80)
    p.setPen(Qt.PenStyle.NoPen)
    for i in range(6, 0, -1):
        p.setBrush(QColor(7, 25, 56, 8))
        p.drawEllipse(QRectF(10 - i, 13 - i, 60 + 2 * i, 61 + 2 * i))
    shell = QRadialGradient(30, 24, 54)
    for pos, color in [
        (0, "#f0fffd"),
        (0.43, "#bcffea"),
        (0.76, "#65dedc"),
        (0.92, "#72b2f5"),
        (1, "#a09cff"),
    ]:
        shell.setColorAt(pos, QColor(color))
    p.setBrush(QBrush(shell))
    p.setPen(QPen(QColor("#f4ffff"), 1.8))
    p.drawEllipse(QRectF(8, 7, 64, 64))
    p.setPen(Qt.PenStyle.NoPen)
    p.setBrush(QColor(255, 255, 255, 212))
    p.drawEllipse(QRectF(20, 16, 14, 7))
    p.drawEllipse(QRectF(16, 24, 4, 4))
    p.setBrush(QColor(255, 153, 172, 171))
    for x in (20, 60):
        p.drawEllipse(QRectF(x - 5, 44, 10, 5))
    ink = QColor("#14334a")
    for x in (27, 53):
        if not blink:
            p.setPen(Qt.PenStyle.NoPen)
            p.setBrush(ink)
            p.drawEllipse(QRectF(x - 3.6, 32, 7.2, 10))
            p.setBrush(QColor("#ffffff"))
            p.drawEllipse(QRectF(x - 2, 33, 2.7, 2.7))
        else:
            p.setPen(QPen(ink, 2.5, Qt.PenStyle.SolidLine, Qt.PenCapStyle.RoundCap))
            p.drawLine(x - 3, 39, x + 3, 39)
    path = QPainterPath()
    path.moveTo(35, 44)
    path.quadTo(40, 51 if not hovered else 54, 45, 44)
    p.setBrush(Qt.BrushStyle.NoBrush)
    p.setPen(QPen(ink, 2.4, Qt.PenStyle.SolidLine, Qt.PenCapStyle.RoundCap))
    p.drawPath(path)
    if busy >= 0:
        p.setPen(QPen(QColor("#e8fffa"), 3.4, Qt.PenStyle.SolidLine, Qt.PenCapStyle.RoundCap))
        p.drawArc(QRectF(3, 2, 74, 74), int(-busy * 16), 92 * 16)
    else:
        p.setPen(QPen(QColor("#fcfffc"), 1.6))
        p.setBrush(QColor("#74d8de"))
        p.drawEllipse(QRectF(61, 4, 13, 13))
        p.setBrush(QColor("#bfffed"))
        p.drawEllipse(QRectF(53, 0, 5, 5))
    p.restore()


def icon():
    pm = QPixmap(128, 128)
    pm.fill(Qt.GlobalColor.transparent)
    p = QPainter(pm)
    pet_paint(p, 128)
    p.end()
    return QIcon(pm)


class Bubble(QWidget):
    tapped = Signal()
    menu_requested = Signal(QPoint)
    placed = Signal()
    SIZE = 76

    def __init__(self):
        super().__init__(None, TOP | Qt.WindowType.WindowDoesNotAcceptFocus)
        self.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground)
        self.setAttribute(Qt.WidgetAttribute.WA_ShowWithoutActivating)
        self.setWindowTitle("泡泡 · 点击翻译")
        self.setAccessibleName("泡泡。单击翻译或收起，右键设置，拖动调整位置")
        self.setFixedHeight(self.SIZE)
        self.setMaximumWidth(self.SIZE)
        self.resize(self.SIZE, self.SIZE)
        self.setCursor(ARROW)
        self.down = None
        self.hovered = self.drag = self.blink = False
        self.edge = EdgeSlide(self)
        self.angle = -1
        self.timer = QTimer(self)
        self.timer.timeout.connect(self.spin)
        self.blink_timer = QTimer(self)
        self.blink_timer.timeout.connect(self.wink)
        self.blink_timer.start(4600)

    def place_at(self, point):
        self.edge.detach()
        self.move(point)
        self.edge.attach()

    def wink(self):
        self.blink = True
        self.update()
        QTimer.singleShot(155, self.unwink)

    def unwink(self):
        self.blink = False
        self.update()

    def spin(self):
        self.angle = (self.angle + 13) % 360
        self.update()

    def busy(self, yes):
        if yes:
            self.angle = 0
            self.timer.start(45)
        else:
            self.timer.stop()
            self.angle = -1
        self.update()

    def enterEvent(self, event):
        self.hovered = True
        self.update()

    def leaveEvent(self, event):
        self.hovered = False
        self.update()

    def paintEvent(self, event):
        p = QPainter(self)
        p.translate(self.edge.paint_offset(), 0)
        pet_paint(p, self.SIZE, self.blink, self.hovered, self.angle)

    def mousePressEvent(self, event):
        if self.edge.home is not None and not self.edge.expanded:
            self.edge.animate(True)
        if event.button() == LEFT:
            self.down = event.globalPosition().toPoint()
            self.from_pos = self.edge.full_geometry().topLeft()
            self.drag = False

    def mouseMoveEvent(self, event):
        if self.down is None:
            return
        dest = event.globalPosition().toPoint()
        delta = dest - self.down
        if self.drag or delta.manhattanLength() > 5:
            if not self.drag:
                self.edge.detach()
            self.drag = True
            self.setCursor(Qt.CursorShape.ClosedHandCursor)
            a = (QApplication.screenAt(dest) or self.screen()).availableGeometry()
            pt = self.from_pos + delta
            self.move(
                max(a.left(), min(a.right() + 1 - self.width(), pt.x())),
                max(a.top(), min(a.bottom() + 1 - self.height(), pt.y())),
            )

    def mouseReleaseEvent(self, event):
        if event.button() == RIGHT:
            self.menu_requested.emit(event.globalPosition().toPoint())
        if event.button() == LEFT and self.down is not None:
            self.setCursor(ARROW)
            self.down = None
            if self.drag:
                self.drag = False
                self.placed.emit()
                self.edge.attach(after_drag=True)
            else:
                self.tapped.emit()


def label(s, name=""):
    l = QLabel(s)
    l.setTextFormat(Qt.TextFormat.PlainText)
    if name:
        l.setObjectName(name)
    return l


def button(text, action, name=""):
    b = QPushButton(text)
    b.setObjectName(name)
    b.setCursor(ARROW)
    b.setFocusPolicy(Qt.FocusPolicy.NoFocus)
    b.clicked.connect(action)
    return b


class FoldButton(QPushButton):
    """Small tab attached to the top edge, or its matching fold control."""

    def __init__(self, expand, callback):
        super().__init__()
        self.expand = expand
        self.setObjectName("mini" if expand else "fold")
        self.setAccessibleName("展开工具条" if expand else "折叠工具条")
        self.setCursor(ARROW)
        self.setFocusPolicy(Qt.FocusPolicy.NoFocus)
        self.setFixedSize(58 if expand else 28, 25 if expand else 30)
        self.clicked.connect(callback)

    def paintEvent(self, event):
        super().paintEvent(event)
        p = QPainter(self)
        p.setRenderHint(QPainter.RenderHint.Antialiasing)
        if self.expand:
            p.translate(8, 1)
            pet_paint(p, 21)
            p.translate(31, 10)
        else:
            p.translate(14, 15)
            p.scale(1, -1)
        pen = QPen(QColor("#b5f5e6"), 2, Qt.PenStyle.SolidLine, Qt.PenCapStyle.RoundCap)
        pen.setJoinStyle(Qt.PenJoinStyle.RoundJoin)
        p.setPen(pen)
        path = QPainterPath()
        path.moveTo(-4, -1)
        path.lineTo(0, 3)
        path.lineTo(4, -1)
        p.drawPath(path)
        p.end()


class Overlay(QWidget):
    dismissed = Signal()
    FOLD_MS = 2000
    LEAVE_MS = 430

    def __init__(self):
        # A regular window can be covered by the snipping tool and Alt+Tab
        # targets. Only the small, separately draggable pet stays on top.
        super().__init__(
            None,
            Qt.WindowType.Window
            | Qt.WindowType.FramelessWindowHint
            | Qt.WindowType.NoDropShadowWindowHint,
        )
        self.setWindowTitle("泡泡 · 静态翻译副本")
        self.setMouseTracking(True)
        self.setAttribute(Qt.WidgetAttribute.WA_Hover)
        self.setFocusPolicy(Qt.FocusPolicy.StrongFocus)
        self.ready = self.folded = self.near = False
        self.auto_fold = QTimer(self)
        self.auto_fold.setSingleShot(True)
        self.auto_fold.timeout.connect(self.collapse)
        self.mini = FoldButton(True, self.expand)
        self.mini.setParent(self)
        self.mini.hide()
        self.bar = QFrame(self)
        self.bar.setObjectName("panel")
        self.row = QHBoxLayout(self.bar)
        self.row.setSpacing(6)
        self.row.setContentsMargins(14, 8, 9, 8)
        face = label("")
        face.setPixmap(icon().pixmap(28, 28))
        self.row.addWidget(face)
        self.row.addWidget(label("泡泡", "brand"))
        self.status = label("正在识别…")
        self.status.setMaximumWidth(420)
        self.row.addWidget(self.status)
        self.fold_button = FoldButton(False, self.collapse)
        self.row.addWidget(self.fold_button)
        self.row.addWidget(button("收起  Esc", self.dismissed.emit, "done"))
        self.tip = QFrame(self)
        self.tip.setObjectName("info")
        self.tip.setAttribute(Qt.WidgetAttribute.WA_TransparentForMouseEvents)
        v = QVBoxLayout(self.tip)
        v.setContentsMargins(16, 11, 16, 11)
        self.src_text, self.dst_text = label("", "hint"), label("")
        self.dst_text.setStyleSheet("font-weight:600;font-size:16px;color:#aef5e5")
        for t in (self.src_text, self.dst_text):
            t.setWordWrap(True)
            t.setFixedWidth(315)
            v.addWidget(t)
        self.tip.hide()
        self.hover = QTimer(self)
        self.hover.setSingleShot(True)
        self.hover.timeout.connect(self.show_tip)
        self.original = self.translated = None
        self.pairs = []
        self.held = False

    def _layout_top(self):
        self.bar.adjustSize()
        self.bar.move((self.width() - self.bar.width()) // 2, 10)
        self.mini.move((self.width() - self.mini.width()) // 2, 0)

    def resizeEvent(self, event):
        super().resizeEvent(event)
        self._layout_top()

    def expand(self):
        self.folded = False
        self.auto_fold.stop()
        self.mini.hide()
        self.bar.show()
        self._layout_top()
        if self.ready and not self.near:
            self.auto_fold.start(self.FOLD_MS)

    def collapse(self):
        self.auto_fold.stop()
        self.folded = True
        self.bar.hide()
        self.mini.show()
        self._layout_top()

    def finish(self):
        self.ready = True
        if not self.near and not self.folded:
            self.auto_fold.start(self.FOLD_MS)

    def track_top(self, pos):
        area = (
            self.mini.geometry().adjusted(-18, 0, 18, 8)
            if self.folded
            else self.bar.geometry().adjusted(-5, -10, 5, 5)
        )
        near = area.contains(pos)
        entered = self.near
        self.near = near
        if near:
            self.auto_fold.stop()
            self.hover.stop()
            self.tip.hide()
            if self.folded:
                self.expand()
        elif entered and self.ready and not self.folded:
            self.auto_fold.start(self.LEAVE_MS)

    def event(self, event):
        if event.type() == QEvent.Type.HoverMove and self.isVisible():
            self.track_top(event.position().toPoint())
        elif event.type() == QEvent.Type.WindowDeactivate:
            self.end_preview()
        elif event.type() == QEvent.Type.Leave and self.isVisible():
            self.track_top(QPoint(-1, -1))
            self.hover.stop()
            self.tip.hide()
        return super().event(event)

    def set_status(self, status):
        self.status.setToolTip(status)
        width = max(60, min(420, self.width() - 252))
        self.status.setText(
            self.status.fontMetrics().elidedText(status, Qt.TextElideMode.ElideRight, width)
        )
        self._layout_top()

    def begin(self, screen, original):
        self.ready = self.near = False
        self.expand()
        self.hover.stop()
        self.tip.hide()
        self.setGeometry(screen)
        self.original = self.translated = original
        self.pairs = []
        self.held = False
        self.set_status("正在识别画面…")
        self.show()
        self.raise_()
        self.activateWindow()
        self.setFocus()
        self.update()

    def clear(self):
        self.hide()
        self.held = False
        self.auto_fold.stop()
        self.ready = self.near = False
        self.hover.stop()
        self.tip.hide()
        self.pairs = []
        self.src_text.clear()
        self.dst_text.clear()
        self.original = self.translated = None

    def paintEvent(self, event):
        p = QPainter(self)
        pm = self.original if self.held else self.translated
        if pm is not None:
            p.drawPixmap(self.rect(), pm)
        else:
            p.fillRect(self.rect(), QColor("#0d1929"))

    def end_preview(self):
        self.held = False
        self.hover.stop()
        self.tip.hide()
        self.update()

    def keyPressEvent(self, event):
        if event.key() == Qt.Key.Key_Escape:
            self.dismissed.emit()
        elif event.key() == Qt.Key.Key_Space:
            if not event.isAutoRepeat():
                self.held = True
                self.hover.stop()
                self.tip.hide()
                self.update()
        else:
            super().keyPressEvent(event)

    def keyReleaseEvent(self, event):
        if event.key() == Qt.Key.Key_Space:
            if not event.isAutoRepeat():
                self.end_preview()
        else:
            super().keyReleaseEvent(event)

    def focusOutEvent(self, event):
        self.end_preview()
        super().focusOutEvent(event)

    def mouseMoveEvent(self, event):
        self.tip.hide()
        if not self.held:
            self.hover.start(280)

    def show_tip(self):
        if not self.pairs or self.held or not self.isVisible():
            return
        mouse = self.mapFromGlobal(QCursor.pos())
        control = self.mini if self.folded else self.bar
        if control.geometry().contains(mouse) or not self.rect().contains(mouse):
            return
        x = mouse.x() * self.original.width() / self.width()
        y = mouse.y() * self.original.height() / self.height()
        for line, target in self.pairs:
            l, t, r, b = line.box
            if l <= x <= r and t <= y <= b:
                self.src_text.setText(line.text)
                self.dst_text.setText(target)
                self.tip.adjustSize()
                px = min(self.width() - self.tip.width() - 10, mouse.x() + 16)
                py = mouse.y() + 24
                if py + self.tip.height() > self.height() - 12:
                    py = mouse.y() - self.tip.height() - 24
                self.tip.move(max(4, px), max(4, py))
                self.tip.show()
                return
