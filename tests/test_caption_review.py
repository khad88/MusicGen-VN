"""Kiểm tra caption ước lượng, quyết định nghe duyệt và bảo toàn WAV/metadata."""

import csv
import json
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import patch

import numpy as np
import soundfile as sf

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from preprocess.dataset_writer import assign_splits, export_dataset
from preprocess.feature_extractor import extract_acoustic_features
from preprocess.prompt_builder import build_prompts
from preprocess import review


class CaptionTest(unittest.TestCase):
    def test_overlapping_windows_from_one_source_are_not_split(self):
        records = [{"source_file": "one.wav", "start_time_s": i * 2, "end_time_s": i * 2 + 4} for i in range(10)]
        assign_splits(records)
        self.assertEqual({r["split"] for r in records}, {"train"})
        assign_splits(records, (0, 1, 0))
        self.assertEqual({r["split"] for r in records}, {"val"})

    def test_legacy_timbre_does_not_become_a_claim(self):
        en, vi, note = build_prompts({"f0_hz": 1022.6, "note_en": "C6", "timbre_en": "mellow resonant",
                                      "timbre_vi": "ngân vang mượt mà", "technique_en": "vibrato"})
        self.assertIn("Estimated median pitch: 1022.6 Hz", en)
        self.assertIn("Cao độ trung vị ước lượng", vi)
        self.assertIn("nốt gần nhất: Đô 6", vi)
        self.assertEqual(note, "Đô 6")
        for phrase in ("mellow", "vibrato", "clean", "playing note", "traditional"):
            self.assertNotIn(phrase, en)
        self.assertNotIn("ngân vang", vi)

    def test_no_f0_yields_instrument_only(self):
        en, vi, _ = build_prompts({})
        self.assertEqual(en, "A recording of Vietnamese bamboo flute.")
        self.assertEqual(vi, "Âm thanh Sáo trúc.")

    def test_real_pyin_keeps_measurements_without_inventing_timbre(self):
        sr = 32000
        t = np.arange(sr) / sr
        features = extract_acoustic_features(0.1 * np.sin(2 * np.pi * 440 * t), target_sr=sr)
        self.assertIsNotNone(features)
        self.assertLess(abs(1200 * np.log2(features["f0_hz"] / 440)), 20)
        self.assertEqual(features["pitch_status"], "estimated")
        self.assertIsNone(features["timbre_vi"])
        self.assertIsNone(features["technique_vi"])
        self.assertTrue(np.isfinite(features["spectral_centroid_hz"]))
        self.assertLessEqual(features["f0_p10_hz"], features["f0_p90_hz"])
        self.assertTrue(0 <= features["mean_voiced_probability"] <= 1)


class ReviewTest(unittest.TestCase):
    def setUp(self):
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        self.root = Path(temporary.name)
        (self.root / "audio").mkdir()
        self.records = []
        for index in range(2):
            segment_id = f"sao_truc_{index+1:04d}"
            relative = f"audio/{segment_id}.wav"
            sf.write(self.root / relative, np.zeros(128000), 32000, subtype="PCM_16")
            self.records.append({"id": segment_id, "relative_path": relative, "source_file": "source.wav",
                                 "start_time_s": index * 2, "end_time_s": index * 2 + 4,
                                 "f0_hz": 1022.6, "note_en": "C6", "note_vi": "Đô 6",
                                 "spectral_centroid_hz": 2000, "timbre_vi": "ngân vang mượt mà",
                                 "timbre_en": "mellow resonant", "technique_en": "vibrato",
                                 "prompt_en": "Legacy note C6 with mellow resonant timbre.",
                                 "prompt_vi": "Nốt Đô 6, ngân vang mượt mà.",
                                 "caption_status": "draft", "review_status": "pending", "review_note": ""})
        export_dataset(self.records, self.root, target_sr=32000, instrument_name="Sáo trúc", split_ratios=(1, 0, 0))
        self.csv_path = self.root / "review.csv"

    def edit_rows(self, change):
        with self.csv_path.open(encoding="utf-8-sig", newline="") as stream:
            reader = csv.DictReader(stream)
            fields, rows = reader.fieldnames, list(reader)
        change(rows)
        with self.csv_path.open("w", encoding="utf-8-sig", newline="") as stream:
            writer = csv.DictWriter(stream, fieldnames=fields)
            writer.writeheader()
            writer.writerows(rows)

    def test_refresh_existing_metadata_preserves_wav_and_does_not_approve(self):
        waves = {p: p.read_bytes() for p in (self.root / "audio").glob("*.wav")}
        result = review.refresh_captions(self.root)
        metadata = json.loads((self.root / "metadata.json").read_text())
        self.assertEqual(result["refreshed_captions"], 2)
        self.assertEqual(metadata["training_ready_segments"], 0)
        for record in metadata["records"]:
            self.assertIn("trung vị ước lượng", record["prompt_vi"])
            self.assertNotIn("ngân vang", record["prompt_vi"])
            self.assertEqual(record["review_status"], "pending")
            self.assertEqual(record["pitch_status"], "estimated")
        self.assertTrue((Path(result["backup_dir"]) / "metadata.json").is_file())
        for path, original in waves.items():
            self.assertEqual(path.read_bytes(), original)

    def test_refresh_refuses_to_overwrite_unapplied_csv_edits(self):
        before = (self.root / "metadata.json").read_bytes()
        self.edit_rows(lambda rows: rows[0].update(prompt_vi="Caption tôi đang sửa"))
        with self.assertRaises(ValueError):
            review.refresh_captions(self.root)
        self.assertEqual((self.root / "metadata.json").read_bytes(), before)
        self.assertIn("Caption tôi đang sửa", self.csv_path.read_text(encoding="utf-8-sig"))

    def test_keep_reject_and_manual_caption_are_synchronized_and_idempotent(self):
        review.refresh_captions(self.root)
        def decisions(rows):
            rows[0].update(decision="keep", prompt_en="Solo bamboo flute, a melodic phrase.", prompt_vi="Sáo trúc độc tấu một câu nhạc.")
            rows[1].update(decision="reject", review_note="Có tiếng nói")
        self.edit_rows(decisions)
        result = review.apply_review(self.csv_path, "test_reviewer")
        self.assertEqual(result["review_counts"], {"approved": 1, "rejected": 1})
        self.assertEqual(result["training_ready_segments"], 1)
        metadata = json.loads((self.root / "metadata.json").read_text())
        first = metadata["records"][0]
        self.assertEqual(first["caption_status"], "reviewed")
        self.assertEqual(first["pitch_status"], "estimated")
        self.assertEqual(first["reviewer"], "test_reviewer")
        before = {p: p.read_bytes() for p in self.root.rglob("*") if p.is_file()}
        self.assertEqual(review.apply_review(self.csv_path, "test_reviewer")["changed_segments"], 0)
        self.assertEqual(before, {p: p.read_bytes() for p in self.root.rglob("*") if p.is_file()})
        review.refresh_captions(self.root)
        refreshed = json.loads((self.root / "metadata.json").read_text())
        self.assertEqual(refreshed["records"][0]["prompt_vi"], first["prompt_vi"])
        with (self.root / "metadata.csv").open(encoding="utf-8", newline="") as stream:
            rows = list(csv.DictReader(stream))
        self.assertEqual(rows[0]["prompt_vi"], first["prompt_vi"])
        self.assertTrue(all((self.root / r["relative_path"]).is_file() for r in refreshed["records"]))

    def test_invalid_decision_does_not_change_metadata(self):
        self.edit_rows(lambda rows: rows[0].update(decision="yes"))
        before = (self.root / "metadata.json").read_bytes()
        with self.assertRaises(ValueError):
            review.apply_review(self.csv_path, "test_reviewer")
        self.assertEqual((self.root / "metadata.json").read_bytes(), before)

    def test_failed_write_restores_metadata_and_preserves_review_input(self):
        self.edit_rows(lambda rows: rows[0].update(decision="keep"))
        before = {name: (self.root / name).read_bytes() for name in ("metadata.json", "metadata.csv", "review.csv")}
        actual_write = review.atomic_write
        def fail_csv(path, text):
            if path.name == "metadata.csv":
                raise OSError("simulated disk error")
            actual_write(path, text)
        with patch.object(review, "atomic_write", side_effect=fail_csv):
            with self.assertRaises(OSError):
                review.apply_review(self.csv_path, "test_reviewer")
        for name, content in before.items():
            self.assertEqual((self.root / name).read_bytes(), content)


if __name__ == "__main__":
    unittest.main()
