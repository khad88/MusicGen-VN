"""Đặc trưng đường cao độ trên tín hiệu tổng hợp có đáp án biết trước."""
from pathlib import Path
import sys
import unittest

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from preprocess import pitch_features as pf
from preprocess.instruments import FRAME_RATE, SAMPLE_RATE, f0_search_range

SR = SAMPLE_RATE


def tone(f0_track_hz: np.ndarray, sr: int = SR) -> np.ndarray:
    """Âm có họa âm theo một đường F0 cho trước (mỗi mẫu một giá trị Hz; 0 = im lặng)."""
    phase = 2 * np.pi * np.cumsum(f0_track_hz) / sr
    y = sum(0.5 / k * np.sin(k * phase) for k in (1, 2, 3))
    return (y * (f0_track_hz > 0)).astype(np.float32)


def seconds(n: float) -> np.ndarray:
    return np.arange(int(n * SR)) / SR


class PitchFeaturesTest(unittest.TestCase):
    fmin, fmax = f0_search_range("sao_truc")

    def features(self, track):
        return pf.contour_features(tone(track), SR, self.fmin, self.fmax)

    def test_contour_is_on_encodec_grid_and_single_note_with_vibrato(self):
        t = seconds(4)
        track = 440.0 * 2 ** (0.4 * np.sin(2 * np.pi * 5.5 * t) / 12)   # A4, rung ±40 cent, 5,5 Hz
        f = self.features(track)
        self.assertEqual(len(f["f0_contour_hz"]), 4 * FRAME_RATE)
        self.assertEqual(f["f0_fps"], 50)
        self.assertAlmostEqual(f["contour_median_hz"], 440.0, delta=8)
        self.assertTrue(f["has_vibrato"])
        self.assertAlmostEqual(f["vibrato_rate_hz"], 5.5, delta=0.8)
        self.assertAlmostEqual(f["vibrato_extent_cents"], 40, delta=15)
        self.assertEqual(f["melodic_class"], "single_note")
        self.assertEqual(f["contour_class"], "steady")

    def test_rising_glide(self):
        t = seconds(4)
        track = 330.0 * 2 ** (np.clip((t - 0.5) / 2.5, 0, 1) * 7 / 12)   # E4 luyến lên B4
        f = self.features(track)
        self.assertEqual(f["contour_class"], "rising")
        self.assertGreater(f["pitch_range_semitones"], 4)
        self.assertFalse(f["has_vibrato"])
        # các bán cung đi qua khi luyến không được tính là nốt: chỉ nốt đầu và nốt đích
        self.assertLessEqual(f["n_notes_est"], 3)

    def test_three_separated_notes(self):
        t = seconds(4)
        track = np.zeros_like(t)
        for start, hz in ((0.1, 392.0), (1.4, 523.25), (2.7, 440.0)):   # G4, C5, A4, có khoảng lặng
            track[(t >= start) & (t < start + 1.1)] = hz
        f = self.features(track)
        self.assertEqual(f["n_notes_est"], 3)
        self.assertEqual(f["melodic_class"], "few_notes")
        self.assertLess(f["contour_voiced_ratio"], 0.95)
        # khoảng lặng giữa các nốt phải là 0 trong đường F0
        self.assertEqual(f["f0_contour_hz"][int(1.3 * FRAME_RATE)], 0.0)

    def test_clean_contour_fixes_isolated_octave_errors_and_drops_blips(self):
        f0 = np.full(200, 440.0)
        f0[50:52] = 880.0             # lỗi quãng tám 2 khung
        f0[120] = 220.0               # lỗi quãng tám 1 khung
        f0[150:200] = 0.0
        f0[170:172] = 600.0           # đoạn có cao độ 40 ms: nhiễu
        out = pf.clean_contour(f0)
        self.assertTrue(np.allclose(out[:150], 440.0, atol=1.0))
        self.assertTrue((out[150:] == 0).all())

    def test_sustained_octave_leap_is_kept(self):
        f0 = np.concatenate([np.full(100, 300.0), np.full(100, 600.0)])
        out = pf.clean_contour(f0)
        self.assertAlmostEqual(out[20], 300.0, delta=1)
        self.assertAlmostEqual(out[180], 600.0, delta=1)

    def test_silence_has_no_melody(self):
        f = pf.describe_contour(np.zeros(200), onset_rate_hz=0.0)
        self.assertIsNone(f["melodic_class"])
        self.assertEqual(f["n_notes_est"], 0)


if __name__ == "__main__":
    unittest.main()
