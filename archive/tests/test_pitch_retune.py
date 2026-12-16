"""Chỉnh cao độ sau khi sinh: mục tiêu theo nốt, PSOLA/WORLD trên âm tổng hợp có cao độ đã biết."""
from pathlib import Path
import sys
import unittest

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
sys.path.insert(1, str(Path(__file__).resolve().parents[2] / "src"))  # preprocess/ của repo
from pitch_retune import build_target, measure_pitch, note_to_midi, pitch_accuracy, retune

SR = 32000


def tone(hz=415.3, seconds=2.0, wobble_cents=20.0):     # G#4: cách mọi nốt mục tiêu ≥ 1 bán cung
    # Âm có hài (giống nhạc cụ một bè), cao độ dao động nhẹ, có tắt dần
    t = np.arange(int(seconds * SR)) / SR
    inst_hz = hz * 2 ** (wobble_cents / 1200 * np.sin(2 * np.pi * 3 * t))
    phase = 2 * np.pi * np.cumsum(inst_hz) / SR
    y = sum(0.6 / k * np.sin(k * phase) for k in (1, 2, 3, 4, 5))
    return (y * np.exp(-0.3 * t) * 0.5).astype(np.float32)


class NoteTest(unittest.TestCase):
    def test_note_names(self):
        self.assertEqual(note_to_midi("C4"), 60)
        self.assertEqual(note_to_midi("A#3"), 58)
        self.assertEqual(note_to_midi("Hò4"), 60)
        self.assertEqual(note_to_midi("xang3"), 53)
        self.assertEqual(note_to_midi("Cống4"), 69)
        self.assertEqual(note_to_midi("Xê5"), 79)
        with self.assertRaises(ValueError):
            note_to_midi("Hz440")

    def test_targets(self):
        hold = build_target("hold:A4", 1.0)
        self.assertEqual(len(hold.times), 100)
        self.assertTrue(np.allclose(hold.hz(), 440.0))
        glide = build_target("glide:C4>G4", 2.0)
        self.assertAlmostEqual(glide.midi[0], 60)
        self.assertAlmostEqual(glide.midi[-1], 67)
        self.assertTrue(np.all(np.diff(glide.midi) >= -1e-9))
        vib = build_target("vibrato:A4:50:6", 2.0)
        self.assertAlmostEqual(vib.midi.max() - 69, 0.5, places=2)
        mel = build_target("melody:C4/1,D4/1,F4/2", 4.0)
        self.assertAlmostEqual(mel.midi[50], 60)
        self.assertAlmostEqual(mel.midi[150], 62)
        self.assertAlmostEqual(mel.midi[350], 65)
        for bad in ("glide:C4", "melody:C4/0", "chord:C4", "hold:Q9"):
            with self.assertRaises(ValueError):
                build_target(bad, 1.0)


class RetuneTest(unittest.TestCase):
    def check(self, method, spec):
        x = tone()
        target = build_target(spec, len(x) / SR)
        before = pitch_accuracy(*measure_pitch(x, SR), target)
        y, report = retune(x, SR, target, method=method)
        self.assertEqual(y.shape, x.shape)
        self.assertTrue(np.isfinite(y).all())
        self.assertLess(before["accuracy"], 0.1)                # G#4 ≠ mục tiêu
        self.assertGreater(report["after"]["accuracy"], 0.85, report)
        self.assertLess(report["after"]["median_abs_cents"], 25, report)
        # độ to giữ gần như cũ
        self.assertAlmostEqual(float(np.sqrt(np.mean(y ** 2)) / np.sqrt(np.mean(x ** 2))), 1.0, delta=0.05)

    def test_psola_hold(self):
        self.check("psola", "hold:C4")

    def test_psola_glide(self):
        self.check("psola", "glide:C4>F4")

    def test_world_hold(self):
        self.check("world", "hold:Xê4")

    def test_world_melody(self):
        self.check("world", "melody:C4/1,D4/1,F4/1")

    def test_transpose_moves_median_to_target(self):
        x = tone()
        target = build_target("hold:C4", len(x) / SR)
        y, report = retune(x, SR, target, method="transpose")
        self.assertEqual(report["method"], "transpose")
        self.assertEqual(y.shape, x.shape)
        self.assertLess(report["after"]["note_cents"], 30, report)          # G#4 -> C4 (−8 bán cung)
        self.assertGreater(report["before"]["note_cents"], 700, report)

    def test_auto_picks_method_by_instrument(self):
        x = tone()
        target = build_target("hold:C5", len(x) / SR)
        self.assertEqual(retune(x, SR, target, instrument="dan_bau")[1]["method"], "psola")
        self.assertEqual(retune(x, SR, target, instrument="sao_truc")[1]["method"], "transpose")
        self.assertEqual(retune(x, SR, target, instrument="dan_tranh")[1]["method"], "psola")

    def test_bad_method(self):
        with self.assertRaises(ValueError):
            retune(tone(), SR, build_target("hold:C4", 2.0), method="autotune")


if __name__ == "__main__":
    unittest.main()
