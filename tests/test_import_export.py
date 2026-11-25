"""Dựng lại thư mục nguồn từ bản export (khứ hồi export -> import -> export) trên dữ liệu tạm."""
import json
from pathlib import Path
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
import export_hf_dataset as exporter
from import_hf_export import import_export
import test_hf_export as fixtures


class ImportExportTest(unittest.TestCase):
    def setUp(self):
        self.fixture = fixtures.HfExportTest()
        self.fixture.setUp()
        self.addCleanup(self.fixture.doCleanups)
        self.root = self.fixture.root
        self.fixture.records[1].update(review_status="approved", caption_status="reviewed")
        self.fixture.save()
        exporter.export_audiofolder([self.fixture.source], self.root / "export")
        self.data = self.root / "data"

    def test_round_trip_keeps_review_captions_and_split(self):
        result = import_export(self.root / "export", self.data, label="hf-test")
        self.assertEqual(result["imported"], [{"source": "7kaU8h_d73U", "instrument": "sao_truc", "clips": 2}])
        directory = self.data / "processed" / "sao_truc" / "7kaU8h_d73U"
        records = json.loads((directory / "metadata.json").read_text(encoding="utf-8"))["records"]
        self.assertEqual({r["review_status"] for r in records}, {"approved"})
        self.assertEqual({r["caption_status"] for r in records}, {"reviewed"})
        self.assertEqual({r["split"] for r in records}, {"train"})
        self.assertEqual(records[0]["prompt_vi"], "Tiếng sáo trúc.")
        self.assertEqual(records[0]["import_source"], "hf-test")
        self.assertTrue((directory / "review.csv").is_file())
        again = exporter.export_audiofolder([directory], self.root / "export2")
        self.assertEqual(again["exported"], 2)
        rows = [json.loads(l) for l in (self.root / "export2/train/metadata.jsonl").read_text(encoding="utf-8").splitlines()]
        self.assertEqual({r["id"] for r in rows}, {"sao_truc_video_0", "sao_truc_video_1"})

    def test_existing_source_is_never_overwritten(self):
        existing = self.data / "processed" / "sao_truc" / "7kaU8h_d73U"
        existing.mkdir(parents=True)
        (existing / "marker.txt").write_text("keep", encoding="utf-8")
        result = import_export(self.root / "export", self.data)
        self.assertEqual(result["imported"], [])
        self.assertEqual(result["skipped"][0]["source"], "7kaU8h_d73U")
        self.assertEqual((existing / "marker.txt").read_text(encoding="utf-8"), "keep")
        self.assertEqual(sorted(p.name for p in existing.iterdir()), ["marker.txt"])


if __name__ == "__main__":
    unittest.main()
