"""Desktop entry point. Screen pixels enter only through Controller.capture()."""

from __future__ import annotations

import ctypes as ct
import os
import queue
import threading
import time
from ctypes import wintypes as wt
from pathlib import Path

from PySide6.QtCore import (
    QAbstractNativeEventFilter,
    QEvent,
    QObject,
    QPoint,
    QRect,
    QSettings,
    Qt,
    QTimer,
    Signal,
    Slot,
)
from PySide6.QtGui import QCursor, QFontDatabase, QImage, QPainter, QPixmap
from PySide6.QtWidgets import (
    QApplication,
    QMenu,
    QMessageBox,
    QSystemTrayIcon,
    QToolTip,
)

from .core import DEVICES, Cancelled, check, missing
from .widgets import QSS, Bubble, Overlay, icon

HOTKEYS = {
    "F8": (0, 0x77),
    "Ctrl + Alt + Q": (3, 0x51),
    "Ctrl + Alt + F8": (3, 0x77),
    "F9": (0, 0x78),
    "关闭快捷键": (0, 0),
}
ID_HOT = 0x5341


class Hotkeys(QAbstractNativeEventFilter):
    def __init__(self, action):
        super().__init__()
        self.action = action
        self.name = "关闭快捷键"
        self.api = ct.windll.user32 if os.name == "nt" else None
        QApplication.instance().installNativeEventFilter(self)

    def use(self, name):
        if name == self.name:
            return True
        if self.api is None:
            return False
        old = self.name
        self.api.UnregisterHotKey(None, ID_HOT)
        flags, key = HOTKEYS[name]
        if key and not self.api.RegisterHotKey(None, ID_HOT, 0x4000 | flags, key):
            self.name = "关闭快捷键"
            if old != self.name:
                self.use(old)
            return False
        self.name = name
        return True

    def nativeEventFilter(self, event_type, message):
        if self.api and bytes(event_type).startswith(b"windows"):
            msg = wt.MSG.from_address(int(message))
            if msg.message == 0x0312 and msg.wParam == ID_HOT:
                QTimer.singleShot(0, self.action)
                return True, 0
        return False, 0

    def close(self):
        self.use("关闭快捷键")
        QApplication.instance().removeNativeEventFilter(self)


def rgb_view(img):
    """Borrow the worker's RGB QImage, respecting 4-byte row alignment."""
    import numpy as np

    return np.ndarray(
        (img.height(), img.width(), 3),
        dtype=np.uint8,
        buffer=img.constBits(),
        strides=(img.bytesPerLine(), 3, 1),
    )


def to_qimage(image):
    return QImage(
        image.tobytes(), image.width, image.height, image.width * 3, QImage.Format.Format_RGB888
    ).copy()


class Worker(QObject):
    progress = Signal(int, object, object, str)
    finished = Signal(int, object, object, str)

    def __init__(self):
        super().__init__()
        self.engine = None
        self.anticipate = False
        self.q = queue.Queue()
        self.thread = threading.Thread(target=self.loop, daemon=True, name="paopao-engine")
        self.thread.start()

    def loop(self):
        while True:
            job = self.q.get()
            if job is None:
                if self.engine:
                    self.engine.close()
                return
            if job == "unload":
                if self.engine:
                    self.engine.close()
                    self.engine = None
                continue
            if job[0] in ("warm", "languages"):
                try:
                    from .pipeline import Pipeline

                    if job[0] == "languages":
                        if self.engine:
                            self.engine.prepare_languages(lambda: not self.q.empty())
                    else:
                        if self.engine is None:
                            self.engine = Pipeline()
                        self.engine.prepare(job[1])
                except Exception:  # noqa: BLE001 - optional native loader, retry on demand
                    # Loading in advance is optional. A real request still
                    # follows the normal error handling and fallback paths.
                    if self.engine:
                        self.engine.close()
                    self.engine = None
                continue
            self.execute(*job)
            job = None

    def execute(self, serial, qimage, device, cancelled):
        try:
            check(cancelled)
            start = time.perf_counter()
            from .pipeline import Pipeline
            from .render import Painter

            if self.engine is None:
                self.engine = Pipeline()
            packed = qimage.convertToFormat(QImage.Format.Format_RGB888)
            img = rgb_view(packed)
            canvas = None
            last_shown = 0
            last_draw = 0.0

            def paint(pairs):
                nonlocal canvas
                canvas = canvas or Painter(img, tiles_only=True)
                canvas.add(pairs)
                patches = [(x, y, to_qimage(tile)) for x, y, tile in canvas.tiles]
                canvas.tiles.clear()
                return patches

            def update(pairs, total):
                nonlocal last_shown, last_draw
                check(cancelled)
                if len(pairs) >= total or (pairs and len(pairs) == last_shown):
                    return
                if last_shown and time.perf_counter() - last_draw < 0.09:
                    return
                q = None
                if pairs:
                    q = paint(pairs)
                    last_shown = len(pairs)
                    last_draw = time.perf_counter()
                text = f"正在翻译   已显示 {len(canvas.painted) if canvas else 0} / {total}"
                self.progress.emit(serial, q, pairs, text)

            result = self.engine.run(img, "auto", device, cancelled, update)
            check(cancelled)
            q = None
            count = 0
            if result.pairs:
                q = paint(result.pairs)
                count = len(canvas.painted)
            secs = time.perf_counter() - start
            if result.pairs:
                elapsed = f"{secs:.1f} 秒" if secs >= 0.1 else "< 0.1 秒"
                text = f"已显示 {count} 处  ·  {elapsed}"
                if canvas.skipped:
                    text += f"  ·  {len(canvas.skipped)} 处悬停查看"
                if len(result.pairs) < result.requested:
                    text += f"  ·  {result.requested - len(result.pairs)} 处保留原文"
                if device == "gpu" and result.device == "cpu":
                    text += "  ·  已用 CPU"
            elif result.requested:
                text = "译文未通过检查，已保留原文"
            elif result.stats.get("unreadable") or result.stats.get("uncertain"):
                text = "文字较小或模糊，试试放大后再翻译"
            elif result.stats.get("protected"):
                text = "无需替换，已保留术语和原文"
            else:
                text = "没有发现需要翻译的文字"
            if result.warning:
                text += "  ·  " + result.warning
            self.finished.emit(serial, q, result.pairs, text)
            if (
                self.anticipate
                and not cancelled.is_set()
                and (result.stats["opus"] or result.stats["m2m"])
            ):
                self.engine.mt.prefetch(device)
        except Cancelled:
            pass
        except Exception as exc:  # noqa: BLE001 - never allow a native inference error to stop the worker
            if os.environ.get("PAOPAO_TEST_TRACE") == "1":
                import traceback

                traceback.print_exc()
            if self.engine:
                self.engine.close()
            msg = (
                str(exc)
                if isinstance(exc, (RuntimeError, FileNotFoundError))
                else "处理失败，请重试或检查本地模型"
            )
            self.finished.emit(serial, None, [], msg[:100])

    def close(self):
        self.q.put(None)
        if self.engine:
            self.engine.mt.interrupt()
            self.engine.mt.close()
        self.thread.join(timeout=1.0)

    def interrupt(self):
        pipeline = self.engine
        if pipeline:
            pipeline.mt.interrupt()


class Controller(QObject):
    def __init__(self, app, demo=None, test=False):
        super().__init__()
        self.app = app
        self.demo = demo
        self.test = test
        self.closed = False
        self.active = False
        self.current = 0
        self.cancel = threading.Event()
        self.screen = None
        self.settings = (
            None
            if test
            else QSettings(
                str(
                    Path(os.environ.get("LOCALAPPDATA", str(Path.home())))
                    / "Paopao"
                    / "preferences.ini"
                ),
                QSettings.Format.IniFormat,
            )
        )
        self.mode = self.pref("device", "cpu")
        if self.mode not in DEVICES:
            self.mode = "cpu"
        self.bubble = Bubble()
        self.overlay = Overlay()
        if test and app.platformName() == "windows":
            for w in (self.bubble, self.overlay):
                w.setAttribute(Qt.WidgetAttribute.WA_DontShowOnScreen)
        self.worker = Worker()
        self.worker.anticipate = not test and not demo
        self.idle = QTimer(self)
        self.idle.setSingleShot(True)
        self.idle.timeout.connect(lambda: self.worker.q.put("unload"))
        self.worker.progress.connect(self.partial)
        self.worker.finished.connect(self.complete)
        self.bubble.tapped.connect(self.toggle)
        self.bubble.placed.connect(self.save_position)
        self.bubble.menu_requested.connect(self.menu)
        self.overlay.setContextMenuPolicy(Qt.ContextMenuPolicy.CustomContextMenu)
        self.overlay.customContextMenuRequested.connect(
            lambda point: self.menu(self.overlay.mapToGlobal(point))
        )
        self.overlay.dismissed.connect(self.hide)
        self.hot = Hotkeys(self.toggle)
        self.tray = None
        self.popup = None
        if not test:
            preferred = self.pref("key", "F8")
            for name in (preferred, *HOTKEYS):
                if name in HOTKEYS and self.hot.use(name):
                    break
            if QSystemTrayIcon.isSystemTrayAvailable():
                self.tray = QSystemTrayIcon(app.windowIcon(), app)
                self.tray.setToolTip("泡泡 · 单击翻译   右键设置")
                self.tray.activated.connect(self.tray_action)
                self.tray.show()
        app.aboutToQuit.connect(self.shutdown)
        app.screenRemoved.connect(self.reset_position)
        app.installEventFilter(self)
        self.place()
        self.bubble.show()
        self.warmup = QTimer(self)
        self.warmup.setSingleShot(True)
        self.warmup.timeout.connect(self.prepare_models)
        self.language_warmup = QTimer(self)
        self.language_warmup.setSingleShot(True)
        self.language_warmup.timeout.connect(self.prepare_languages)
        if not test and not demo:
            QTimer.singleShot(200, self.greet)
            self.warmup.start(350)
        if demo:
            QTimer.singleShot(100, self.toggle)

    def pref(self, key, default):
        return self.settings.value(key, default) if self.settings else default

    def prepare_models(self):
        if not self.active and not self.closed:
            self.worker.q.put(("warm", self.mode))
            self.language_warmup.start(2500)
            self.idle.start(180_000)

    def prepare_languages(self):
        if not self.active and not self.closed:
            self.worker.q.put(("languages", self.mode))

    def store(self, key, value):
        if self.settings:
            self.settings.setValue(key, value)

    def greet(self):
        if not self.active:
            shortcut = self.hot.name if self.hot.name != "关闭快捷键" else "热键不可用"
            QToolTip.showText(
                self.bubble.pos() + QPoint(-165, -44),
                f"泡泡    单击翻译 · {shortcut}    右键设置",
                self.bubble,
                msecShowTime=3900,
            )

    def place(self):
        rect = self.app.primaryScreen().availableGeometry()
        x, y = rect.right() - 103, rect.bottom() - 129
        try:
            point = QPoint(int(self.pref("x", x)), int(self.pref("y", y)))
            scr = QApplication.screenAt(point)
            if scr and scr.availableGeometry().contains(
                QRect(point, self.bubble.edge.full_geometry().size())
            ):
                self.bubble.place_at(point)
                return
        except (ValueError, TypeError):
            pass
        self.bubble.place_at(QPoint(x, y))

    def reset_position(self, *args):
        self.hide()
        self.place()

    def save_position(self):
        point = self.bubble.edge.full_geometry().topLeft()
        self.store("x", point.x())
        self.store("y", point.y())

    def tray_action(self, why):
        if why == QSystemTrayIcon.ActivationReason.Trigger:
            self.toggle()
        elif why == QSystemTrayIcon.ActivationReason.Context:
            self.menu(QCursor.pos())

    def menu(self, pos):
        if self.popup:
            self.popup.close()
        m = self.popup = QMenu()
        self.submenus = {}
        m.setStyleSheet(QSS)
        m.addAction("泡泡   /   离线屏幕翻译").setEnabled(False)
        m.addAction("收起译图" if self.active else "翻译当前画面", self.toggle)
        m.addAction("按住 Space 查看原画，松开恢复译图").setEnabled(False)
        m.addSeparator()
        for title, options, selected, group in (
            ("推理设备", DEVICES, self.mode, "device"),
            ("全局快捷键", {k: k for k in HOTKEYS}, self.hot.name, "key"),
        ):
            sub = m.addMenu(title + "     " + options[selected])
            self.submenus[group] = sub
            for k, v in options.items():
                action = sub.addAction(("✓   " if k == selected else "      ") + v)
                action.triggered.connect(lambda checked=False, g=group, n=k: self.choose(g, n))
        m.addSeparator()
        m.addAction("操作说明", self.help)
        m.addAction("释放模型与缓存", self.unload)
        m.addSeparator()
        m.addAction("退出泡泡", self.app.quit)
        m.popup(pos)

    def help(self):
        QMessageBox.information(
            self.overlay if self.active else self.bubble,
            "泡泡 · 离线屏幕翻译",
            "单击泡泡或使用热键，自动识别并翻译各处外语。\n拖动泡泡可以移动它。右键可更换设备或热键。\n\n"
            "拖到屏幕左边或右边即可自动隐藏，无需开启翻译。\n移到弧边即可展开，鼠标离开约一秒后收回。\n\n"
            "看游戏提示时，把鼠标留在物品上再按热键。\n显示的是静态副本，原游戏仍在运行。\n\n"
            "按住 Space 查看原画，松开恢复译图。\n悬停译文查看原文和大字。\n工具条自动折叠，鼠标移到顶部中间即可展开。\n译图获得焦点时按 Esc 收起，支持系统截图。\n\n"
            "默认使用 CPU。静置 3 分钟后释放模型和翻译缓存。",
        )

    def unload(self):
        self.warmup.stop()
        self.language_warmup.stop()
        self.hide()
        self.idle.stop()
        self.worker.q.put("unload")

    def choose(self, group, value):
        if group == "key":
            if not self.hot.use(value):
                QMessageBox.warning(self.bubble, "快捷键已被占用", "请换一个快捷键。")
                return
        elif group == "device":
            self.mode = value
            self.worker.q.put("unload")
        self.store(group, value)
        if group != "key" and self.active and self.overlay.original:
            self.cancel.set()
            self.worker.interrupt()
            self.current += 1
            self.cancel = threading.Event()
            self.process(self.overlay.original.copy())

    def toggle(self):
        if self.active:
            self.hide()
            return
        self.active = True
        self.warmup.stop()
        self.idle.stop()
        self.current += 1
        self.cancel = threading.Event()
        center = self.bubble.edge.full_geometry().center()
        self.screen = QApplication.screenAt(center) or self.app.primaryScreen()
        # Only hide our own controls for our single capture. The resulting
        # window must remain available to Windows and other screenshot tools.
        if self.popup:
            self.popup.close()
        QToolTip.hideText()
        for window in self.app.topLevelWidgets():
            if window.windowType() == Qt.WindowType.ToolTip:
                window.hide()
        self.bubble.hide()
        token = self.current
        QTimer.singleShot(0, lambda: self.after_hide(token))

    def after_hide(self, token):
        if not self.active or token != self.current:
            return
        if os.name == "nt" and self.app.platformName() == "windows" and not self.demo:
            try:
                ready = ct.windll.dwmapi.DwmFlush() == 0
            except (AttributeError, OSError):
                ready = False
            if not ready:
                QTimer.singleShot(85, lambda: self.capture(token))
                return
        self.capture(token)

    def capture(self, serial):
        if serial != self.current or not self.active:
            return
        try:
            if self.demo:
                pic = QPixmap(str(self.demo))
            elif self.test and QApplication.platformName() != "offscreen":
                raise RuntimeError("测试模式要求提供自制画面")
            else:
                pic = self.screen.grabWindow(0)
            if pic.isNull():
                raise RuntimeError("无法获取当前画面，试试无边框窗口模式。")
            pic.setDevicePixelRatio(1)
            self.process(pic)
        except (OSError, RuntimeError, ValueError) as exc:
            self.hide()
            QMessageBox.warning(self.bubble, "泡泡", str(exc))

    def process(self, pic):
        self.overlay.begin(self.screen.geometry(), pic)
        self.bubble.show()
        self.bubble.raise_()
        self.bubble.busy(True)
        self.worker.q.put((self.current, pic.toImage(), self.mode, self.cancel))

    @Slot(int, object, object, str)
    def partial(self, serial, img, pairs, text):
        if self.current != serial or not self.active:
            return
        if img is not None:
            if img:
                if self.overlay.translated is self.overlay.original:
                    self.overlay.translated = self.overlay.original.copy()
                painter = QPainter(self.overlay.translated)
                for x, y, tile in img:
                    painter.drawImage(x, y, tile)
                painter.end()
            self.overlay.pairs = pairs
            self.overlay.update()
        self.overlay.set_status(text)

    @Slot(int, object, object, str)
    def complete(self, serial, img, pairs, text):
        if self.current != serial or not self.active:
            return
        self.partial(serial, img, pairs, text)
        self.overlay.finish()
        self.bubble.busy(False)

    def hide(self):
        if not self.active:
            return
        if self.popup:
            self.popup.close()
        self.cancel.set()
        self.worker.interrupt()
        self.current += 1
        self.active = False
        self.overlay.clear()
        self.bubble.busy(False)
        self.bubble.show()
        self.bubble.raise_()
        self.idle.start(180_000)

    def eventFilter(self, obj, event):
        if obj in (self.overlay, self.bubble) and event.type() == QEvent.Type.Close and not self.closed:
            event.ignore()
            if obj is self.overlay:
                self.hide()
            else:
                self.app.quit()
            return True
        return super().eventFilter(obj, event)

    def shutdown(self):
        if self.closed:
            return
        self.closed = True
        self.warmup.stop()
        self.language_warmup.stop()
        self.cancel.set()
        self.hot.close()
        self.worker.close()
        if self.tray:
            self.tray.hide()
        self.overlay.clear()
        self.bubble.hide()
        self.bubble.edge.detach()
        if self.settings:
            self.settings.sync()


def prepare():
    app = QApplication.instance() or QApplication([])
    app.setQuitOnLastWindowClosed(False)
    app.setApplicationName("泡泡")
    if "Microsoft YaHei UI" not in QFontDatabase.families():
        for f in ("msyh.ttc", "msyhbd.ttc"):
            QFontDatabase.addApplicationFont(
                os.path.join(os.environ.get("WINDIR", "C:/Windows"), "Fonts", f)
            )
    app.setStyle("Fusion")
    app.setStyleSheet(QSS)
    app.setWindowIcon(icon())
    return app


def main(demo=None):
    app = prepare()
    if os.name == "nt":
        api = ct.WinDLL("kernel32", use_last_error=True)
        api.CreateMutexW.restype = wt.HANDLE
        api.CreateMutexW.argtypes = [ct.c_void_p, wt.BOOL, wt.LPCWSTR]
        lock = api.CreateMutexW(None, False, r"Local\Paopao_Offline_Desktop_42e99d")
        if lock and ct.get_last_error() == 183:
            QMessageBox.information(None, "泡泡", "泡泡已经在运行，请单击桌宠或右下角托盘图标。")
            return 0
    absent = missing()
    if absent:
        QMessageBox.critical(
            None,
            "泡泡 · 离线文件不完整",
            "缺失离线组件，请恢复完整的便携目录或用源码中的 setup.cmd 修复。\n" + "\n".join(absent),
        )
        return 2
    app.controller = Controller(app, demo=demo)
    return app.exec()
