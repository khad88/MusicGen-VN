"""Tỉ lệ hài âm (độc tấu vs có đệm) và duyệt tự động trên dữ liệu tạm."""
import json
from pathlib import Path
import sys
import tempfile
import unittest

import numpy as np
import soundfile as sf

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from preprocess.auto_review import auto_review
from preprocess.dataset_writer import export_dataset
from preprocess.solo_check import harmonic_ratio

SR = 32000
T = np.arange(4 * SR) / SR


def solo(hz=294.0):
    return sum(0.5 / k * np.sin(2 * np.pi * k * hz * T) for k in (1, 2, 3, 4)).astype(np.float32)


def accompanied(hz=294.0):
    chord = sum(0.35 * np.sin(2 * np.pi * f * T) for f in (130.8, 164.8, 196.0, 246.9))   # hợp âm đệm C3–B3
    return (solo(hz) + chord).astype(np.float32)


class SoloCheckTest(unittest.TestCase):
    def test_accompaniment_lowers_harmonic_ratio(self):
        contour = [294.0] * 200
        self.assertGreater(harmonic_ratio(solo(), SR, contour), 0.95)
        self.assertLess(harmonic_ratio(accompanied(), SR, contour), 0.72)
        self.assertIsNone(harmonic_ratio(solo(), SR, [0.0] * 200))

    def test_auto_review_marks_method_and_keeps_existing_decisions(self):
        with tempfile.TemporaryDirectory() as tmp:
            directory = Path(tmp)
            (directory / "audio").mkdir()
            records = []
            for i, (audio, status) in enumerate(((solo(), "pending"), (accompanied(), "pending"), (accompanied(), "approved"))):
                clip = f"dan_bau_vid_{i}"
                sf.write(directory / "audio" / f"{clip}.wav", audio, SR)
                records.append({"id": clip, "relative_path": f"audio/{clip}.wav", "source_file": "vid.webm",
                                "instrument_id": "dan_bau", "review_status": status,
                                "caption_status": "reviewed" if status == "approved" else "draft",
                                "prompt_en": "Dan bau.", "prompt_vi": "Đàn bầu.", "review_note": "",
                                "f0_contour_hz": [294.0] * 200, "start_time_s": 2 * i, "end_time_s": 2 * i + 4})
            export_dataset(records, directory)
            result = auto_review(directory)
            self.assertEqual((result["approved"], result["rejected"], result["unchanged"]), (1, 1, 1))
            saved = {r["id"]: r for r in json.loads((directory / "metadata.json").read_text(encoding="utf-8"))["records"]}
            self.assertEqual(saved["dan_bau_vid_0"]["review_status"], "approved")
            self.assertEqual(saved["dan_bau_vid_0"]["caption_status"], "reviewed")
            self.assertEqual(saved["dan_bau_vid_0"]["review_method"], "auto_harmonic_filter")
            self.assertEqual(saved["dan_bau_vid_1"]["review_status"], "rejected")
            self.assertIn("harmonic_ratio", saved["dan_bau_vid_1"]["review_note"])
            self.assertNotIn("review_method", saved["dan_bau_vid_2"])        # quyết định có sẵn không bị đổi
            self.assertTrue(any((directory / "review_backups").iterdir()))
            self.assertEqual(auto_review(directory)["backup_dir"], None)      # chạy lại: không còn pending


if __name__ == "__main__":
    unittest.main()
