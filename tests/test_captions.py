"""Caption huấn luyện sinh từ thuộc tính; không đọc dataset thật."""
from pathlib import Path
import re
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from preprocess.captions import relative_attributes, relative_cutpoints, training_captions
from preprocess.instruments import LEGACY_CAPTIONS


def row(clip_id, instrument="dan_bau", median=300.0, onset=2.0, centroid=1000.0, rms=-20.0, **extra):
    base = {"id": clip_id, "instrument": instrument, "contour_median_hz": median, "onset_rate_hz": onset,
            "spectral_centroid_hz": centroid, "rms_db": rms, "melodic_class": "melodic",
            "contour_class": "rising", "has_vibrato": True}
    base.update(extra)
    return base


class CaptionsTest(unittest.TestCase):
    def setUp(self):
        # đàn bầu: âm vực 200–400 Hz; sáo trúc: 600–1200 Hz -> "high" phải tính riêng theo nhạc cụ
        self.rows = ([row(f"b{i}", median=200 + 20 * i) for i in range(11)]
                     + [row(f"s{i}", "sao_truc", median=600 + 60 * i) for i in range(11)])
        self.cuts = relative_cutpoints(self.rows)

    def test_register_is_relative_within_instrument(self):
        self.assertEqual(relative_attributes(self.rows[10], self.cuts)["register"], "high")   # 400 Hz đàn bầu
        self.assertEqual(relative_attributes(self.rows[11], self.cuts)["register"], "low")    # 600 Hz sáo trúc
        self.assertIsNone(relative_attributes(row("x", centroid=None), self.cuts)["brightness"])

    def test_captions_are_english_deterministic_and_name_the_instrument(self):
        caps = training_captions(self.rows[10], self.cuts)
        self.assertEqual(caps, training_captions(self.rows[10], self.cuts))
        self.assertEqual(caps[0], LEGACY_CAPTIONS["dan_bau"])
        self.assertEqual(len(caps), len(set(caps)))
        self.assertGreaterEqual(len(caps), 3)
        many = [c for i in range(11) for c in training_captions(self.rows[i], self.cuts)]
        self.assertFalse(any("Solo a " in c or "Solo the " in c for c in many))
        self.assertFalse(any(re.search(r"\(monochord\) playing|zither playing", c) for c in many))
        for caption in caps:
            self.assertIn("dan bau", caption)
            self.assertIsNone(re.search(r"\d+(\.\d+)?\s*Hz", caption))     # không ghi số Hz
            self.assertTrue(caption.isascii(), caption)                       # không có dấu tiếng Việt
        self.assertIn("rising melodic phrase", caps[1])
        self.assertIn("high register", caps[1])
        self.assertIn("with vibrato", caps[1])

    def test_single_note_and_technique_only_when_reviewed(self):
        single = row("n", melodic_class="single_note", contour_class="steady", has_vibrato=False,
                     technique_en="pitch bending", technique_status="estimated")
        caps = training_captions(single, self.cuts)
        self.assertIn("a single sustained note", caps[1])
        self.assertNotIn("pace", caps[1])
        self.assertFalse(any("pitch bending" in c for c in caps))
        single["technique_status"] = "reviewed"
        self.assertIn("using pitch bending", training_captions(single, self.cuts)[1])

    def test_missing_features_still_gives_legacy_and_plain_caption(self):
        bare = {"id": "z", "instrument": "dan_tranh"}
        caps = training_captions(bare, {})
        self.assertEqual(caps[0], LEGACY_CAPTIONS["dan_tranh"])
        self.assertTrue(all("dan tranh" in c for c in caps))


if __name__ == "__main__":
    unittest.main()
