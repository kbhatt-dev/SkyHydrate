"""Reusable propeller playback with a soft, position-driven volume envelope."""
import math
import time
from pathlib import Path
from PySide6.QtCore import QObject, QTimer, QUrl
from PySide6.QtMultimedia import QSoundEffect


def approach_volume(current, target, seconds):
    """Smooth volume changes, including interrupted flights; never restart a wave."""
    target = max(0.0, min(1.0, target))
    tau = 0.30 if target > current else 0.22
    return current + (target - current) * (1.0 - math.exp(-max(0.0, seconds) / tau))


class PlaneAudio(QObject):
    def __init__(self, wav_path, parent=None):
        super().__init__(parent)
        self.effect = QSoundEffect(self)
        self.effect.setVolume(0.0)
        self.effect.setLoopCount(QSoundEffect.Loop.Infinite.value)
        self.effect.setSource(QUrl.fromLocalFile(str(Path(wav_path).resolve())))
        self.target = 0.0
        self.level = 0.0
        self.preview_until = 0.0
        self.last_tick = time.monotonic()
        self.timer = QTimer(self)
        self.timer.setInterval(30)
        self.timer.timeout.connect(self.tick)

    def set_level(self, level):
        self.target = max(0.0, min(1.0, float(level))) * 0.55
        if self.target > 0 or self.level > 0:
            if not self.timer.isActive():
                self.last_tick = time.monotonic()
                self.timer.start()

    def preview(self):
        self.preview_until = time.monotonic() + 4.0
        if not self.timer.isActive():
            self.last_tick = time.monotonic()
            self.timer.start()

    def fade_out(self):
        self.preview_until = 0.0
        self.set_level(0.0)

    def tick(self):
        now = time.monotonic()
        elapsed = min(0.1, now - self.last_tick)
        self.last_tick = now
        preview = min(1.0, max(0.0, self.preview_until - now)) * 0.55
        target = max(self.target, preview)
        if self.effect.status() != QSoundEffect.Ready:
            # Never replay a queued entrance after the plane is gone.
            if target <= 0:
                self.level = 0.0
                self.timer.stop()
            return
        self.level = approach_volume(self.level, target, elapsed)
        if target == 0 and self.level < 0.001:
            self.level = 0.0
            self.effect.setVolume(0.0)
            self.effect.stop()
            self.timer.stop()
            return
        self.effect.setVolume(self.level)
        if not self.effect.isPlaying() and self.level > 0:
            self.effect.play()

    def shutdown(self):
        self.timer.stop()
        self.effect.stop()
