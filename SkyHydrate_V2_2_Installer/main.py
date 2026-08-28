import sys
import logging
from logging.handlers import RotatingFileHandler
import subprocess
import os
import ctypes
import shutil
try:
    import winreg
except ImportError:
    winreg = None
from pathlib import Path
from datetime import datetime, date, timedelta
from ctypes import wintypes

from history import ExcelHistory
import startup
from plane_audio import PlaneAudio
from appearance import (DEFAULT_PLANE_COLOR, DEFAULT_BANNER_ACCENT_COLOR, valid_color,
                        banner_text_color, paint_model)
from PySide6.QtCore import QObject, QTimer, Signal, Slot, QUrl, QSettings, Property
from PySide6.QtGui import (
    QAction, QIcon, QPixmap, QPainter, QColor, QPolygonF
)
from PySide6.QtCore import QPointF, QLockFile
from PySide6.QtWidgets import (
    QApplication, QSystemTrayIcon, QMenu, QMessageBox,
    QDialog, QVBoxLayout, QHBoxLayout, QLabel, QComboBox,
    QCheckBox, QPushButton, QSpinBox, QGroupBox, QFormLayout,
    QTableWidget, QTableWidgetItem, QHeaderView, QColorDialog
)
from PySide6.QtQml import QQmlApplicationEngine
from PySide6.QtQuick import QQuickWindow  # Register the concrete QML Window wrapper.


APP_NAME = "SkyHydrate"
ORG_NAME = "SkyHydrate"

DEFAULT_INTERVAL_MINUTES = 45
DEFAULT_SNOOZE_MINUTES = 10
DEFAULT_IDLE_PAUSE_MINUTES = 5
TEST_REMINDER_SECONDS = 30
TEST_IDLE_THRESHOLD_SECONDS = 12
TEST_LONG_IDLE_RESET_SECONDS = 30


class LASTINPUTINFO(ctypes.Structure):
    _fields_ = [("cbSize", wintypes.UINT), ("dwTime", wintypes.DWORD)]


def get_idle_seconds():
    if os.name != "nt":
        return 0.0
    info = LASTINPUTINFO()
    info.cbSize = ctypes.sizeof(info)
    if not ctypes.windll.user32.GetLastInputInfo(ctypes.byref(info)):
        return 0.0
    elapsed = (ctypes.windll.kernel32.GetTickCount() - info.dwTime) & 0xFFFFFFFF
    return max(0.0, elapsed / 1000.0)


def is_foreground_fullscreen():
    """Best-effort Windows fullscreen detection."""
    try:
        user32 = ctypes.windll.user32
        hwnd = user32.GetForegroundWindow()
        if not hwnd:
            return False

        rect = wintypes.RECT()
        if not user32.GetWindowRect(hwnd, ctypes.byref(rect)):
            return False

        monitor = user32.MonitorFromWindow(hwnd, 2)

        class MONITORINFO(ctypes.Structure):
            _fields_ = [
                ("cbSize", wintypes.DWORD),
                ("rcMonitor", wintypes.RECT),
                ("rcWork", wintypes.RECT),
                ("dwFlags", wintypes.DWORD),
            ]

        info = MONITORINFO()
        info.cbSize = ctypes.sizeof(info)
        if not user32.GetMonitorInfoW(monitor, ctypes.byref(info)):
            return False

        tol = 3
        return (
            abs(rect.left - info.rcMonitor.left) <= tol
            and abs(rect.top - info.rcMonitor.top) <= tol
            and abs(rect.right - info.rcMonitor.right) <= tol
            and abs(rect.bottom - info.rcMonitor.bottom) <= tol
        )
    except Exception:
        return False


def create_app_icon():
    pix = QPixmap(64, 64)
    pix.fill(QColor(0, 0, 0, 0))
    p = QPainter(pix)
    p.setRenderHint(QPainter.Antialiasing)

    drop = QPolygonF([
        QPointF(32, 5), QPointF(19, 24), QPointF(15, 35),
        QPointF(16, 43), QPointF(21, 52), QPointF(29, 58),
        QPointF(36, 58), QPointF(44, 52), QPointF(49, 43),
        QPointF(50, 35), QPointF(46, 24),
    ])
    p.setPen(QColor("#2D6FA3"))
    p.setBrush(QColor("#55AEF7"))
    p.drawPolygon(drop)

    p.setPen(QColor("#FFFFFF"))
    p.drawLine(23, 38, 43, 32)
    p.drawLine(29, 43, 39, 40)
    p.end()
    return QIcon(pix)


def app_data_dir():
    base = Path(os.environ.get("LOCALAPPDATA", Path.home()))
    path = base / APP_NAME
    path.mkdir(parents=True, exist_ok=True)
    return path


APP_STYLE = """
QDialog {
    background: #F6F8FB;
    color: #203044;
}
QLabel, QCheckBox, QGroupBox {
    color: #203044;
}
QGroupBox {
    font-weight: 700;
    border: 1px solid #D9E1EA;
    border-radius: 10px;
    margin-top: 12px;
    padding: 14px;
    background: white;
}
QGroupBox::title {
    color: #203044;
    subcontrol-origin: margin;
    left: 12px;
    padding: 0 6px;
}
QPushButton {
    background: #2878C7;
    color: white;
    border: none;
    padding: 8px 16px;
    border-radius: 7px;
    font-weight: 700;
}
QPushButton:hover { background: #2068AE; }
QPushButton#secondary {
    background: #E9EEF4;
    color: #203044;
}
QComboBox, QSpinBox, QLineEdit {
    color: #203044;
    selection-color: white;
    selection-background-color: #2878C7;
    padding: 6px;
    border: 1px solid #C9D3DF;
    border-radius: 6px;
    background: white;
}
QCheckBox { spacing: 8px; }
QComboBox QAbstractItemView {
    color: #203044;
    background: white;
    selection-color: white;
    selection-background-color: #2878C7;
}
QTableWidget {
    color: #203044;
    background: white;
    alternate-background-color: #F0F4F9;
    gridline-color: #D9E1EA;
    selection-color: white;
    selection-background-color: #2878C7;
}
QHeaderView::section {
    color: #203044;
    background: #E9EEF4;
    border: 1px solid #D9E1EA;
    padding: 6px;
}
QTableCornerButton::section { background: #E9EEF4; }
QLabel:disabled, QCheckBox:disabled, QComboBox:disabled, QSpinBox:disabled {
    color: #637083;
}
"""


class SettingsDialog(QDialog):
    def __init__(self, controller):
        super().__init__()
        self.controller = controller
        self.setWindowTitle("SkyHydrate Settings")
        self.setMinimumWidth(470)
        self.setStyleSheet(APP_STYLE)

        root = QVBoxLayout(self)
        root.setSpacing(12)

        title = QLabel("SkyHydrate Settings")
        title.setStyleSheet("font-size: 20px; font-weight: 800; color: #203044;")
        root.addWidget(title)

        reminder = QGroupBox("Reminder")
        form = QFormLayout(reminder)

        self.interval = QSpinBox()
        self.interval.setRange(5, 180)
        self.interval.setSingleStep(5)
        self.interval.setSuffix(" min")
        self.interval.setValue(controller.interval_minutes)

        self.snooze = QComboBox()
        self.snooze.addItems(["5 minutes", "10 minutes", "15 minutes"])
        self.snooze.setCurrentText(f"{controller.default_snooze_minutes} minutes")

        self.position = QComboBox()
        self.position.addItems(["Top", "Middle", "Bottom"])
        self.position.setCurrentText(controller.reminderPosition.capitalize())

        self.idle = QSpinBox()
        self.idle.setRange(1, 30)
        self.idle.setSuffix(" min")
        self.idle.setValue(controller.idle_pause_minutes)

        form.addRow("Reminder interval", self.interval)
        form.addRow("Default snooze", self.snooze)
        form.addRow("Reminder position", self.position)
        form.addRow("Idle threshold", self.idle)
        self.plane_color = controller.planeColor
        self.banner_accent_color = controller.bannerAccentColor
        self.plane_color_button = QPushButton()
        self.banner_accent_color_button = QPushButton()
        self.plane_color_button.clicked.connect(lambda: self.choose_color("plane"))
        self.banner_accent_color_button.clicked.connect(lambda: self.choose_color("button and stripe"))
        self.refresh_color_buttons()
        form.addRow("Flight colour", self.plane_color_button)
        form.addRow("Button + stripe colour", self.banner_accent_color_button)
        root.addWidget(reminder)

        behavior = QGroupBox("Behavior")
        vb = QVBoxLayout(behavior)

        self.sound = QCheckBox("Airplane/reminder sound")
        self.sound.setChecked(controller.sound_enabled)

        self.animation = QCheckBox("3D airplane animation")
        self.animation.setChecked(controller.animationEnabled)

        self.fullscreen = QCheckBox("Delay reminders during fullscreen apps / presentations")
        self.fullscreen.setChecked(controller.fullscreen_protection)

        self.startup = QCheckBox("Launch with Windows")
        self.startup.setChecked(controller.start_with_windows)

        self.test = QCheckBox("Test mode — reminder every 30 active seconds")
        self.test.setChecked(controller.test_mode)

        for w in [self.sound, self.animation, self.fullscreen, self.startup, self.test]:
            vb.addWidget(w)
        preview_sound = QPushButton("Test airplane sound")
        preview_sound.clicked.connect(controller.test_sound)
        vb.addWidget(preview_sound)
        root.addWidget(behavior)

        note = QLabel(
            "Hydration completions are stored locally with automatic CSV exports. Excel is not required. "
            "No SQL database, account, or cloud sync is used."
        )
        note.setWordWrap(True)
        note.setStyleSheet("color: #667788;")
        root.addWidget(note)

        buttons = QHBoxLayout()
        cancel = QPushButton("Cancel")
        cancel.setObjectName("secondary")
        save = QPushButton("Save settings")
        cancel.clicked.connect(self.reject)
        save.clicked.connect(self.save)
        reset_colors = QPushButton("Reset colours")
        reset_colors.setObjectName("secondary")
        reset_colors.clicked.connect(self.reset_colors)
        buttons.addWidget(reset_colors)
        buttons.addStretch()
        buttons.addWidget(cancel)
        buttons.addWidget(save)
        root.addLayout(buttons)

    def refresh_color_buttons(self):
        for button, color in ((self.plane_color_button, self.plane_color),
                              (self.banner_accent_color_button, self.banner_accent_color)):
            button.setText(f"Choose…  {color.upper()}")
            button.setStyleSheet(f"background:{color};color:{banner_text_color(color)};"
                                "border:1px solid #9AA9BB;padding:7px 14px;border-radius:6px;")

    def choose_color(self, target):
        current = self.plane_color if target == "plane" else self.banner_accent_color
        chosen = QColorDialog.getColor(QColor(current), self, f"Choose {target} colour")
        if chosen.isValid():
            if target == "plane":
                self.plane_color = chosen.name()
            else:
                self.banner_accent_color = chosen.name()
            self.refresh_color_buttons()

    def reset_colors(self):
        self.plane_color = DEFAULT_PLANE_COLOR
        self.banner_accent_color = DEFAULT_BANNER_ACCENT_COLOR
        self.refresh_color_buttons()

    def save(self):
        saved = self.controller.apply_settings(
            interval_minutes=self.interval.value(),
            default_snooze_minutes=int(self.snooze.currentText().split()[0]),
            reminder_position=self.position.currentText().lower(),
            idle_pause_minutes=self.idle.value(),
            sound_enabled=self.sound.isChecked(),
            animation_enabled=self.animation.isChecked(),
            fullscreen_protection=self.fullscreen.isChecked(),
            start_with_windows=self.startup.isChecked(),
            test_mode=self.test.isChecked(),
            plane_color=self.plane_color,
            banner_accent_color=self.banner_accent_color,
        )
        if saved:
            self.accept()


class HistoryDialog(QDialog):
    def __init__(self, controller):
        super().__init__()
        self.controller = controller
        self.setWindowTitle("SkyHydrate History")
        self.setMinimumSize(650, 430)
        self.setStyleSheet(APP_STYLE)

        stats = controller.history.stats()

        root = QVBoxLayout(self)

        title = QLabel("Hydration History")
        title.setStyleSheet("font-size: 20px; font-weight: 800; color: #203044;")
        root.addWidget(title)

        metrics = QHBoxLayout()
        today = QLabel(f"Today\n{stats['today']} completed")
        streak = QLabel(f"Current streak\n{stats['streak']} day(s)")
        for label in [today, streak]:
            label.setStyleSheet(
                "background:white;color:#203044;border:1px solid #D9E1EA;border-radius:10px;"
                "padding:14px;font-size:15px;font-weight:700;"
            )
            metrics.addWidget(label)
        root.addLayout(metrics)

        table = QTableWidget(0, 5)
        table.setAlternatingRowColors(True)
        table.setEditTriggers(QTableWidget.NoEditTriggers)
        table.setHorizontalHeaderLabels(["Date", "Time", "Interval", "Position", "Pattern"])
        table.horizontalHeader().setSectionResizeMode(QHeaderView.Stretch)
        table.verticalHeader().setVisible(False)

        for entry in stats["recent"]:
            d, t, interval, position, pattern = entry
            row = table.rowCount()
            table.insertRow(row)
            if hasattr(t, "strftime"):
                time_text = t.strftime("%I:%M %p")
            else:
                time_text = str(t or "")
            values = [
                str(d),
                time_text,
                f"{interval} min",
                str(position).capitalize(),
                f"Pattern {pattern}",
            ]
            for col, value in enumerate(values):
                table.setItem(row, col, QTableWidgetItem(value))

        root.addWidget(table)

        csv_status = ("CSV update pending: " + stats['csv_error']) if stats['csv_error'] else "CSV export up to date."
        path_label = QLabel(f"CSV file: {stats['csv_path']}\n{csv_status}\nWaiting for workbook sync: {stats['pending']} completion(s).")
        path_label.setWordWrap(True)
        path_label.setStyleSheet("color:#667788;")
        root.addWidget(path_label)

        buttons = QHBoxLayout()
        open_csv = QPushButton("Open CSV in Notepad")
        open_folder = QPushButton("Open history folder")
        close = QPushButton("Close")
        close.setObjectName("secondary")
        open_csv.clicked.connect(controller.open_csv_file)
        open_folder.clicked.connect(controller.open_history_folder)
        close.clicked.connect(self.accept)
        buttons.addStretch()
        buttons.addWidget(open_csv)
        buttons.addWidget(open_folder)
        buttons.addWidget(close)
        root.addLayout(buttons)


class Controller(QObject):
    showReminderSignal = Signal()
    hideReminderSignal = Signal()
    settingsChanged = Signal()

    def __init__(self, app, project_dir):
        super().__init__()
        self.app = app
        self.project_dir = Path(project_dir)
        self.settings = QSettings(ORG_NAME, APP_NAME)
        self.history = ExcelHistory(self.project_dir / "hydration_history_template.xlsx", app_data_dir())

        self.interval_minutes = int(self.settings.value("interval_minutes", DEFAULT_INTERVAL_MINUTES))
        self.default_snooze_minutes = int(self.settings.value("default_snooze_minutes", DEFAULT_SNOOZE_MINUTES))
        self.idle_pause_minutes = int(self.settings.value("idle_pause_minutes", DEFAULT_IDLE_PAUSE_MINUTES))
        # This update explicitly adds sound; migrate the old silent default once.
        if not self.settings.value("sound_v21_migrated", False, type=bool):
            self.settings.setValue("sound_enabled", True)
            self.settings.setValue("sound_v21_migrated", True)
        self.sound_enabled = self.settings.value("sound_enabled", True, type=bool)
        self._animation_enabled = self.settings.value("animation_enabled", True, type=bool)
        self.fullscreen_protection = self.settings.value("fullscreen_protection", True, type=bool)
        self._reminder_position = str(self.settings.value("reminder_position", "top"))
        self.test_mode = self.settings.value("test_mode", False, type=bool)
        self.start_with_windows = self.read_startup_state()
        self._plane_color = valid_color(self.settings.value("plane_color", DEFAULT_PLANE_COLOR), DEFAULT_PLANE_COLOR)
        # The old banner_color preference changed the body; do not reuse it for accents.
        self._banner_accent_color = valid_color(self.settings.value("banner_accent_color", DEFAULT_BANNER_ACCENT_COLOR), DEFAULT_BANNER_ACCENT_COLOR)
        source = self.project_dir / "assets" / "skyhydrate_plane_v13.glb"
        appearance_error = ""
        try:
            model = paint_model(source, self._plane_color, app_data_dir() / "plane_colours")
        except Exception as exc:
            model = source
            self._plane_color = DEFAULT_PLANE_COLOR
            appearance_error = f"Could not load custom flight colour; using original red: {exc}"
        self._plane_model_source = QUrl.fromLocalFile(str(model.resolve()))

        self.paused = False
        self.active_seconds = 0.0
        self.snooze_remaining = 0.0
        self.reminder_visible = False
        self.last_snooze_used = 0

        self.idle_mode = False
        self.idle_session_max = 0.0

        self.flight_pattern = 0
        self.flight_active = False
        self.plane_audio = PlaneAudio(self.project_dir / "assets" / "propeller_loop.wav", self)
        self.history.flush_pending()
        self.history_retry = QTimer(self)
        self.history_retry.setInterval(10000)
        self.history_retry.timeout.connect(self.retry_history)
        self.history_retry.start()
        self.app.aboutToQuit.connect(self.plane_audio.shutdown)

        self.timer = QTimer(self)
        self.timer.setInterval(1000)
        self.timer.timeout.connect(self.tick)
        self.timer.start()

        self.tray = QSystemTrayIcon(create_app_icon(), app)
        self.tray.setToolTip("SkyHydrate")
        self.build_tray_menu()
        self.tray.show()
        self.update_status()
        if appearance_error:
            self.tray.showMessage(APP_NAME, appearance_error, QSystemTrayIcon.Warning, 5000)

    @Property(str, notify=settingsChanged)
    def reminderPosition(self):
        return self._reminder_position

    @Property(bool, notify=settingsChanged)
    def animationEnabled(self):
        return self._animation_enabled

    @Property(str, notify=settingsChanged)
    def planeColor(self):
        return self._plane_color

    @Property(str, notify=settingsChanged)
    def bannerAccentColor(self):
        return self._banner_accent_color

    @Property(str, notify=settingsChanged)
    def bannerAccentTextColor(self):
        return banner_text_color(self._banner_accent_color)

    @Property(QUrl, notify=settingsChanged)
    def planeModelSource(self):
        return self._plane_model_source

    def build_tray_menu(self):
        menu = QMenu()
        self.tray_menu = menu  # QSystemTrayIcon does not own its context menu.

        self.status_action = QAction("Status: Running", menu)
        self.status_action.setEnabled(False)
        menu.addAction(self.status_action)

        test = QAction("Test flight now", menu)
        test.triggered.connect(self.force_test)
        menu.addAction(test)

        reset = QAction("Reset timer", menu)
        reset.triggered.connect(self.reset_timer)
        menu.addAction(reset)

        self.pause_action = QAction("Pause reminders", menu)
        self.pause_action.triggered.connect(self.toggle_pause)
        menu.addAction(self.pause_action)

        self.quiet_action = QAction("Quiet mode", menu)
        self.quiet_action.setToolTip("Hold new reminders and automatic sound; the active timer keeps counting.")
        self.quiet_action.setCheckable(True)
        self.quiet_action.setChecked(self.settings.value("quiet_mode", False, type=bool))
        self.quiet_action.toggled.connect(self.set_quiet)
        menu.addAction(self.quiet_action)

        menu.addSeparator()

        settings_action = QAction("Settings...", menu)
        settings_action.triggered.connect(self.open_settings)
        menu.addAction(settings_action)

        history_action = QAction("Hydration history...", menu)
        history_action.triggered.connect(self.open_history)
        menu.addAction(history_action)

        menu.addSeparator()

        quit_action = QAction("Quit SkyHydrate", menu)
        quit_action.triggered.connect(self.app.quit)
        menu.addAction(quit_action)

        self.tray.setContextMenu(menu)
        self.tray.activated.connect(self.tray_activated)

    @property
    def quiet_mode(self):
        return self.quiet_action.isChecked()

    def target_seconds(self):
        return TEST_REMINDER_SECONDS if self.test_mode else self.interval_minutes * 60

    def idle_threshold(self):
        return TEST_IDLE_THRESHOLD_SECONDS if self.test_mode else self.idle_pause_minutes * 60

    def long_idle_reset_threshold(self):
        if self.test_mode:
            return TEST_LONG_IDLE_RESET_SECONDS
        return max(10 * 60, (self.interval_minutes * 60) / 2)

    def tick(self):
        if self.paused or self.flight_active:
            return

        idle = get_idle_seconds()

        if idle >= self.idle_threshold():
            self.idle_mode = True
            self.idle_session_max = max(self.idle_session_max, idle)
            self.update_status(state="idle")
            return

        if self.idle_mode:
            # Returning from idle:
            # short idle -> preserve progress
            # long idle -> restart a fresh work session
            if self.idle_session_max >= self.long_idle_reset_threshold():
                self.active_seconds = 0.0
                self.tray.showMessage(
                    APP_NAME,
                    "Welcome back. A long idle period started a fresh hydration timer.",
                    QSystemTrayIcon.Information,
                    1800,
                )
            self.idle_mode = False
            self.idle_session_max = 0.0

        if self.snooze_remaining > 0:
            self.snooze_remaining = max(0.0, self.snooze_remaining - 1)
            self.update_status()
            if self.snooze_remaining > 0:
                return
            self.active_seconds = self.target_seconds()

        self.active_seconds = min(self.target_seconds(), self.active_seconds + 1)

        if self.active_seconds >= self.target_seconds():
            if self.quiet_mode:
                self.update_status(state="quiet")
                return
            if self.fullscreen_protection and is_foreground_fullscreen():
                self.update_status(state="fullscreen")
                return
            self.show_reminder()

        self.update_status()

    def show_reminder(self):
        if self.reminder_visible or self.flight_active:
            return
        self.reminder_visible = True
        self.flight_active = True
        self.showReminderSignal.emit()

    def retry_history(self):
        try:
            self.history.flush_pending()
        except Exception as exc:
            self.history.last_error = str(exc)

    @Slot(int)
    def setFlightPattern(self, pattern):
        self.flight_pattern = pattern

    @Slot()
    def flightFinished(self):
        self.flight_active = False
        self.stopPlaneSound()

    @Slot(float)
    def setPlaneSoundLevel(self, level):
        allowed = self.sound_enabled and not self.quiet_mode
        self.plane_audio.set_level(level if allowed else 0.0)

    @Slot()
    def playPlaneSound(self):
        # Static reminder: retain a short notification with a gentle envelope.
        if self.sound_enabled and not self.quiet_mode:
            self.plane_audio.preview()

    @Slot()
    def stopPlaneSound(self):
        self.plane_audio.fade_out()

    def test_sound(self):
        self.plane_audio.preview()

    @Slot()
    def drankIt(self):
        if not self.reminder_visible:
            return

        try:
            synced = self.history.append_completed(
                interval=self.interval_minutes, snooze_used=self.last_snooze_used,
                position=self._reminder_position, pattern=self.flight_pattern)
        except Exception as exc:
            self.tray.showMessage(APP_NAME, f"Could not save completion: {exc}. Please try again.",
                                  QSystemTrayIcon.Warning, 5000)
            return
        if not synced:
            self.tray.showMessage(APP_NAME,
                "Completion saved locally. Close Excel; the workbook will update automatically within 10 seconds.",
                QSystemTrayIcon.Information, 5000)
        self.last_snooze_used = 0
        self.active_seconds = 0.0
        self.snooze_remaining = 0.0
        self.reminder_visible = False
        self.hideReminderSignal.emit()
        self.update_status()

    @Slot(int)
    def snoozeFor(self, minutes):
        if not self.reminder_visible:
            return
        minutes = minutes if minutes in (5, 10, 15) else self.default_snooze_minutes
        self.last_snooze_used = minutes
        self.active_seconds = 0.0
        self.snooze_remaining = 15 if self.test_mode else minutes * 60
        self.reminder_visible = False
        self.hideReminderSignal.emit()
        self.update_status()

    @Slot()
    def defaultSnooze(self):
        self.snoozeFor(self.default_snooze_minutes)

    def force_test(self):
        if not self.reminder_visible:
            self.show_reminder()

    def reset_timer(self):
        self.active_seconds = 0.0
        self.snooze_remaining = 0.0
        self.idle_mode = False
        self.idle_session_max = 0.0
        self.update_status()
        self.tray.showMessage(APP_NAME, "Hydration timer reset.", QSystemTrayIcon.Information, 1300)

    def toggle_pause(self):
        self.paused = not self.paused
        self.pause_action.setText("Resume reminders" if self.paused else "Pause reminders")
        self.update_status()

    def set_quiet(self, enabled):
        if enabled:
            self.stopPlaneSound()
        self.settings.setValue("quiet_mode", enabled)
        self.update_status()

    def update_status(self, state=None):
        if self.paused:
            text = "Paused"
        elif state == "idle":
            text = "Idle — active timer paused"
        elif self.quiet_mode or state == "quiet":
            text = "Quiet mode"
        elif state == "fullscreen":
            text = "Reminder due — waiting for fullscreen app"
        elif self.snooze_remaining > 0:
            if self.test_mode:
                text = f"Snoozed — {int(self.snooze_remaining)} sec"
            else:
                text = f"Snoozed — ~{int((self.snooze_remaining + 59)//60)} min"
        else:
            remaining = max(0, self.target_seconds() - self.active_seconds)
            if self.test_mode:
                text = f"Next test in {int(remaining)} sec"
            else:
                text = f"Next reminder in ~{int((remaining + 59)//60)} min"

        self.status_action.setText(f"Status: {text}")
        self.tray.setToolTip(f"SkyHydrate — {text}")

    def tray_activated(self, reason):
        if reason == QSystemTrayIcon.DoubleClick:
            self.open_settings()

    def open_settings(self):
        SettingsDialog(self).exec()

    def open_history(self):
        self.retry_history()
        try:
            HistoryDialog(self).exec()
        except Exception as exc:
            QMessageBox.warning(None, APP_NAME, f"Could not read history: {exc}")

    def open_csv_file(self):
        try:
            path = self.history.export_csv(force=True)
            # Use Notepad explicitly: .csv may have no default app without Excel.
            subprocess.Popen(["notepad.exe", str(path)])
        except Exception as exc:
            QMessageBox.warning(None, APP_NAME, f"Could not open CSV history:\n{exc}")

    def open_history_folder(self):
        self.retry_history()
        try:
            os.startfile(self.history.path.parent)
        except Exception as exc:
            QMessageBox.warning(None, APP_NAME, f"Could not open history folder:\n{exc}")

    def open_history_file(self):
        self.retry_history()
        self.history.ensure_file()
        try:
            os.startfile(self.history.path)
        except Exception as exc:
            QMessageBox.warning(None, APP_NAME, f"Could not open Excel history:\n{exc}")

    def apply_settings(
        self,
        interval_minutes,
        default_snooze_minutes,
        reminder_position,
        idle_pause_minutes,
        sound_enabled,
        animation_enabled,
        fullscreen_protection,
        start_with_windows,
        test_mode,
        plane_color=None,
        banner_accent_color=None,
    ):
        new_plane_color = valid_color(plane_color, self._plane_color)
        new_banner_accent_color = valid_color(banner_accent_color, self._banner_accent_color)
        try:
            model = paint_model(self.project_dir / "assets" / "skyhydrate_plane_v13.glb",
                                new_plane_color, app_data_dir() / "plane_colours")
        except Exception as exc:
            QMessageBox.warning(None, APP_NAME, f"Could not save flight colour:\n{exc}")
            return False
        self._plane_color = new_plane_color
        self._banner_accent_color = new_banner_accent_color
        self._plane_model_source = QUrl.fromLocalFile(str(model.resolve()))
        self.settings.setValue("plane_color", self._plane_color)
        self.settings.setValue("banner_accent_color", self._banner_accent_color)
        self.interval_minutes = interval_minutes
        self.default_snooze_minutes = default_snooze_minutes
        self._reminder_position = reminder_position
        self.idle_pause_minutes = idle_pause_minutes
        self.sound_enabled = sound_enabled
        if not sound_enabled:
            self.stopPlaneSound()
        self._animation_enabled = animation_enabled
        self.fullscreen_protection = fullscreen_protection
        self.test_mode = test_mode

        self.settings.setValue("interval_minutes", interval_minutes)
        self.settings.setValue("default_snooze_minutes", default_snooze_minutes)
        self.settings.setValue("reminder_position", reminder_position)
        self.settings.setValue("idle_pause_minutes", idle_pause_minutes)
        self.settings.setValue("sound_enabled", sound_enabled)
        self.settings.setValue("animation_enabled", animation_enabled)
        self.settings.setValue("fullscreen_protection", fullscreen_protection)
        self.settings.setValue("test_mode", test_mode)

        if not self.set_start_with_windows(start_with_windows):
            return False

        self.active_seconds = 0.0
        self.snooze_remaining = 0.0
        self.settingsChanged.emit()
        self.update_status()
        self.tray.showMessage(APP_NAME, "Settings saved. Colours apply on the next flight. Timer restarted.", QSystemTrayIcon.Information, 2500)
        return True

    def startup_command(self):
        return startup.startup_command(sys.executable, __file__, getattr(sys, "frozen", False))

    def read_startup_state(self):
        return startup.is_enabled(winreg)

    def set_start_with_windows(self, enabled):
        try:
            startup.set_enabled(winreg, enabled, self.startup_command())
            self.start_with_windows = enabled
            return True
        except OSError as exc:
            QMessageBox.warning(None, APP_NAME, f"Could not update Windows startup:\n{exc}")
            return False


def main():
    app = QApplication(sys.argv)
    app.setQuitOnLastWindowClosed(False)
    app.setApplicationName(APP_NAME)
    app.setOrganizationName(ORG_NAME)
    app.setApplicationVersion("2.2.0")
    app.setWindowIcon(create_app_icon())

    lock = QLockFile(str(app_data_dir() / "SkyHydrate.lock"))
    lock.setStaleLockTime(0)
    if not lock.tryLock(0):
        QMessageBox.information(None, APP_NAME, "SkyHydrate is already running. Look for the water-drop icon near the clock (or under the ^ hidden-icons arrow).")
        return

    project_dir = Path(__file__).resolve().parent
    controller = Controller(app, project_dir)

    engine = QQmlApplicationEngine()
    engine.rootContext().setContextProperty("controller", controller)

    qml_path = project_dir / "Main.qml"
    engine.load(QUrl.fromLocalFile(str(qml_path)))

    if not engine.rootObjects():
        raise RuntimeError("Main.qml failed to load.")

    root = engine.rootObjects()[0]
    controller.showReminderSignal.connect(root.showReminder)
    controller.hideReminderSignal.connect(root.hideReminder)

    try:
        return app.exec()
    finally:
        controller.plane_audio.shutdown()
        try:
            controller.history.flush_pending()
        except Exception:
            logging.exception("History export could not finish at shutdown; journal retained")
        finally:
            controller.tray.hide()
            lock.unlock()


def entrypoint():
    if len(sys.argv) == 3 and sys.argv[1] == "--self-test":
        from frozen_smoke import run_smoke_check
        return run_smoke_check(sys.modules[__name__], Path(sys.argv[2]))
    handler = RotatingFileHandler(app_data_dir() / "SkyHydrate.log", maxBytes=2_000_000,
                                  backupCount=2, encoding="utf-8")
    logging.basicConfig(level=logging.INFO, handlers=[handler])
    def report_error(exc_type, exc, tb):
        logging.error("Unhandled application error", exc_info=(exc_type, exc, tb))
        if QApplication.instance():
            QMessageBox.critical(None, APP_NAME,
                f"SkyHydrate encountered an error: {exc}\nDetails: {app_data_dir() / 'SkyHydrate.log'}")
    sys.excepthook = report_error
    try:
        return main()
    except Exception:
        report_error(*sys.exc_info())
        return 1


if __name__ == "__main__":
    sys.exit(entrypoint())
