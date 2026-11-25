"""Kiểm tra export độc lập trên dữ liệu tạm, không upload lên Hub."""

import json
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import patch

import numpy as np
import soundfile as sf

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
import export_hf_dataset as exporter


class HfExportTest(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)
        self.source = self.root / "source"
        self.source.mkdir()
        self.output = self.root / "export"
        self.records = []
        for index, status in enumerate(("approved", "pending", "rejected")):
            clip_id = f"sao_truc_video_{index}"
            sf.write(self.source / f"{clip_id}.wav", np.zeros(128000), 32000)
            self.records.append({
                "id": clip_id, "relative_path": f"{clip_id}.wav", "instrument_id": "sao_truc",
                "source_file": "7kaU8h_d73U.webm", "start_time_s": index * 2, "end_time_s": index * 2 + 4,
                "prompt_en": "Bamboo flute.", "prompt_vi": "Tiếng sáo trúc.", "split": "train",
                "review_status": status, "caption_status": "reviewed" if status == "approved" else "draft",
                "reviewer": "private_name", "f0_hz": 440.0, "note_en": "A4",
                "pitch_status": "estimated", "voiced_ratio": 0.95, "spectral_centroid_hz": 900.0,
            })
        self.save()

    def save(self):
        (self.source / "metadata.json").write_text(json.dumps({"records": self.records}), encoding="utf-8")

    def test_exports_only_reviewed_audio_with_portable_metadata(self):
        before = {p.name: p.read_bytes() for p in self.source.iterdir()}
        result = exporter.export_audiofolder([self.source], self.output)
        self.assertEqual((result["exported"], result["skipped"]), (1, 2))
        row = json.loads((self.output / "train/metadata.jsonl").read_text())
        self.assertEqual(row["text_vi"], "Tiếng sáo trúc.")
        self.assertEqual(row["source_id"], "7kaU8h_d73U")
        self.assertNotIn("reviewer", row)
        self.assertNotIn(str(self.root), json.dumps(row))
        self.assertEqual((self.output / "train" / row["file_name"]).read_bytes(), before["sao_truc_video_0.wav"])
        self.assertEqual(before, {p.name: p.read_bytes() for p in self.source.iterdir()})
        self.assertTrue((self.output / "README.md").is_file())

    def test_features_and_captions_are_exported_and_accepted_by_upload_check(self):
        import upload_hf_dataset
        self.records[0].update(f0_contour_hz=[440.0] * 200, f0_fps=50, contour_median_hz=440.0,
                               melodic_class="single_note", contour_class="steady", has_vibrato=False,
                               onset_rate_hz=0.5, rms_db=-18.0, features_version=3)
        self.save()
        exporter.export_audiofolder([self.source], self.output)
        row = json.loads((self.output / "train/metadata.jsonl").read_text(encoding="utf-8"))
        self.assertEqual(len(row["f0_contour_hz"]), 200)
        self.assertEqual(row["captions_en"][0],
                         "A recording of the Vietnamese sao truc, a traditional bamboo flute.")
        self.assertTrue(any("single sustained note" in c for c in row["captions_en"]))
        self.assertIn("features v3", (self.output / "README.md").read_text(encoding="utf-8"))
        with patch.object(upload_hf_dataset.sf, "info") as info:
            info.return_value.samplerate, info.return_value.channels, info.return_value.frames = 32000, 1, 128000
            files, counts = upload_hf_dataset.validate_export(self.output)
        self.assertEqual(counts, {"train": 1})
        # trường lạ ngoài danh sách cho phép vẫn bị chặn
        path = self.output / "train/metadata.jsonl"
        path.write_text(json.dumps({**row, "secret_path": "C:/x"}) + "\n", encoding="utf-8")
        with self.assertRaisesRegex(ValueError, "Schema"):
            upload_hf_dataset.validate_export(self.output)

    def test_duplicate_ids_and_source_leakage_rejected(self):
        with self.assertRaisesRegex(ValueError, "trùng"):
            exporter.export_audiofolder([self.source, self.source], self.output)
        self.assertFalse(self.output.exists())
        self.records[1].update(review_status="approved", caption_status="reviewed", split="val")
        self.save()
        with self.assertRaisesRegex(ValueError, "nhiều split"):
            exporter.export_audiofolder([self.source], self.output)
        self.assertFalse(self.output.exists())

    def test_no_approved_samples_and_wrong_audio_format(self):
        self.records[0]["caption_status"] = "draft"
        self.save()
        with self.assertRaisesRegex(ValueError, "Chưa có mẫu"):
            exporter.export_audiofolder([self.source], self.output)
        self.records[0]["caption_status"] = "reviewed"
        self.save()
        sf.write(self.source / "sao_truc_video_0.wav", np.zeros(96000), 24000)
        with self.assertRaisesRegex(ValueError, "32 kHz"):
            exporter.export_audiofolder([self.source], self.output)
        self.assertFalse(self.output.exists())

    def test_existing_export_is_preserved(self):
        self.output.mkdir()
        marker = self.output / "keep.txt"
        marker.write_text("keep")
        with self.assertRaisesRegex(ValueError, "đã tồn tại"):
            exporter.export_audiofolder([self.source], self.output)
        self.assertEqual(marker.read_text(), "keep")

    def test_copy_failure_cleans_partial_export(self):
        with patch.object(exporter.shutil, "copyfile", side_effect=OSError("disk error")):
            with self.assertRaises(OSError):
                exporter.export_audiofolder([self.source], self.output)
        self.assertFalse(self.output.exists())
        self.assertEqual(list(self.root.glob(".hf-export-*")), [])


if __name__ == "__main__":
    unittest.main()
