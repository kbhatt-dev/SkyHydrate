"""Audio envelope tests without requiring a physical sound device or Qt GUI."""
import ast
import math
import time
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import Mock, patch

source = ast.parse((Path(__file__).resolve().parents[1] / 'plane_audio.py').read_text())
body = [n for n in source.body if isinstance(n, (ast.FunctionDef, ast.ClassDef))]
env = dict(math=math, time=time, QObject=object, QSoundEffect=SimpleNamespace(Ready=1))
exec(compile(ast.fix_missing_locations(ast.Module(body=body, type_ignores=[])), '<audio logic>', 'exec'), env)
approach = env['approach_volume']

class AudioTests(unittest.TestCase):
    def audio(self, level=0, target=0):
        a = object.__new__(env['PlaneAudio'])
        a.level, a.target, a.preview_until, a.last_tick = level, target, 0, 1.0
        a.timer = Mock()
        a.effect = Mock()
        a.effect.status.return_value = 1
        a.effect.isPlaying.return_value = True
        return a

    def test_constructor_passes_integer_loop_count(self):
        from enum import Enum
        class Loop(Enum):
            Infinite = -2
        class FakeQObject:
            def __init__(self, parent=None):
                pass
        effect = Mock()
        def require_int(value):
            if type(value) is not int:
                raise TypeError("setLoopCount requires int, not Enum")
        effect.setLoopCount.side_effect = require_int
        sound_type = Mock(return_value=effect)
        sound_type.Loop = Loop
        sound_type.Infinite = Loop.Infinite  # Old call must fail this strict boundary.
        local_env = dict(math=math, time=time, Path=Path, QObject=FakeQObject,
                         QSoundEffect=sound_type, QTimer=Mock(),
                         QUrl=SimpleNamespace(fromLocalFile=lambda path: path))
        exec(compile(ast.fix_missing_locations(ast.Module(body=body, type_ignores=[])),
                     '<audio constructor>', 'exec'), local_env)
        local_env['PlaneAudio']('propeller_loop.wav')
        effect.setLoopCount.assert_called_once_with(-2)

    def test_fade_in_is_gradual(self):
        values = [0.0]
        for _ in range(40):
            values.append(approach(values[-1], .55, .03))
        self.assertTrue(all(a < b <= .55 for a, b in zip(values, values[1:])))
        self.assertLess(values[1], .06)
        self.assertGreater(values[-1], .53)

    def test_exit_releases_before_stopping(self):
        a = self.audio(.55, .55)
        a.fade_out()
        a.effect.stop.assert_not_called()
        with patch('time.monotonic', return_value=1.03):
            a.tick()
        self.assertGreater(a.level, .4)
        a.effect.stop.assert_not_called()
        for n in range(2, 70):
            with patch('time.monotonic', return_value=1 + n*.03):
                a.tick()
        self.assertEqual(a.level, 0)
        a.effect.stop.assert_called()

    def test_interrupted_fade_keeps_current_wave_playing(self):
        a = self.audio(.25, .55)
        with patch('time.monotonic', return_value=1.03):
            a.tick()
        self.assertGreater(a.level, .25)
        a.effect.play.assert_not_called()
        a.effect.stop.assert_not_called()

    def test_no_late_sound_after_loading(self):
        a = self.audio(0, 0)
        a.effect.status.return_value = 0
        with patch('time.monotonic', return_value=1.03):
            a.tick()
        a.effect.play.assert_not_called()
        a.timer.stop.assert_called_once()

    def test_loop_boundary_has_no_amplitude_jump(self):
        import wave, struct
        with wave.open(str(Path(__file__).resolve().parents[1] / 'assets/propeller_loop.wav')) as wav:
            self.assertEqual(wav.getnframes(), wav.getframerate())
            data = wav.readframes(wav.getnframes())
        samples = struct.unpack('<' + 'h' * (len(data)//2), data)
        largest_step = max(abs(b-a) for a,b in zip(samples, samples[1:]))
        self.assertLessEqual(abs(samples[0]-samples[-1]), largest_step)

if __name__ == '__main__':
    unittest.main()
