"""Phân tập cấp bản thu trên dữ liệu tạm; không đọc dataset thật."""
import csv
from copy import deepcopy
import json
from pathlib import Path
import shutil
import sys
from unittest import TestCase
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
import dataset_splits as splits
from export_hf_dataset import export_audiofolder
from preprocess.dataset_writer import export_dataset
import test_hf_export as fixtures


class DatasetSplitsTest(TestCase):
    def setUp(self):
        self.fixture = fixtures.HfExportTest()
        self.fixture.setUp()
        self.addCleanup(self.fixture.doCleanups)
        self.root = self.fixture.root
        self.directories = []
        for index in range(3):
            directory = self.root / f"source{index}"
            shutil.copytree(self.fixture.source, directory)
            records = deepcopy(self.fixture.records)
            for record in records:
                record.update(id=f"s{index}_{record['id']}", source_file=f"video{index}.wav",
                              review_status="approved", caption_status="reviewed")
            export_dataset(records, directory)
            self.directories.append(directory)

    def test_proposal_is_deterministic_whole_source_and_read_only(self):
        groups, versions, _ = splits.snapshot(self.directories)
        before = [(p / "metadata.json").read_bytes() for p in self.directories]
        plan = splits.propose(groups)
        self.assertEqual(plan, splits.propose(list(reversed(groups))))
        self.assertEqual(set(plan.values()), set(splits.SPLITS))
        self.assertEqual(before, [(p / "metadata.json").read_bytes() for p in self.directories])
        splits.apply_assignments(self.directories, plan, versions)
        for directory in self.directories:
            metadata = json.loads((directory / "metadata.json").read_text())
            self.assertEqual(len({r["split"] for r in metadata["records"]}), 1)
            with (directory / "metadata.csv").open() as stream:
                self.assertEqual({r["split"] for r in csv.DictReader(stream)}, {metadata["records"][0]["split"]})
        result = export_audiofolder(self.directories, self.root / "exported")
        # mỗi nguồn có 3 cửa sổ 0–4, 2–6, 4–8 s; val/test chỉ giữ cửa sổ không chồng nhau (0–4, 4–8)
        self.assertEqual(result["splits"], {"train": 3, "validation": 2, "test": 2})
        self.assertEqual(result["dropped_eval_overlap"], 2)
        kept = export_audiofolder(self.directories, self.root / "exported_all", keep_eval_overlap=True)
        self.assertEqual(kept["splits"], {"train": 3, "validation": 3, "test": 3})

    def test_small_collection_and_preserving_existing_assignments(self):
        groups, _, _ = splits.snapshot(self.directories)
        self.assertEqual(set(splits.propose(groups[:1]).values()), {"train"})
        self.assertEqual(set(splits.propose(groups, preserve=True).values()), {"train"})
        groups[1]["split"] = "unassigned"
        groups[2]["split"] = "unassigned"
        self.assertEqual(splits.propose(groups, preserve=True)["video0"], "train")
        groups[2]["clips"] = 0
        self.assertEqual(splits.propose(groups)["video2"], "unassigned")

    def test_uneven_sources_approach_target(self):
        groups = [{"source": str(i), "clips": n, "split": "unassigned"} for i, n in enumerate([80, 10, 10])]
        plan = splits.propose(groups)
        stats = splits.statistics(groups, plan)
        self.assertEqual([r["Tỷ lệ (%)"] for r in stats], [80, 10, 10])

    def test_ratio_targets_exported_clips(self):
        # val/test chỉ giữ cửa sổ không chồng nhau (≈ 1/2): cân trên số clip export, không phải số clip đã duyệt
        sizes = [60, 55, 50, 45, 40, 35, 30, 25, 20, 15, 12]
        groups = [{"source": f"sao{i}", "clips": n, "eval_clips": (n + 1) // 2, "split": "unassigned", "instruments": "sao_truc"}
                  for i, n in enumerate(sizes)]
        plan = splits.propose(groups)
        stats = {r["Tập"]: r for r in splits.statistics(groups, plan)}
        for split, target in (("train", 80), ("val", 10), ("test", 10)):
            self.assertAlmostEqual(stats[split]["Tỷ lệ export (%)"], target, delta=2.5, msg=stats)
        self.assertEqual(plan, splits.propose(list(reversed(groups))))

    def test_snapshot_counts_non_overlapping_windows(self):
        groups, _, _ = splits.snapshot(self.directories)
        # fixture: cửa sổ 0–4, 2–6, 4–8 s -> giữ 0–4 và 4–8
        self.assertTrue(all(g["clips"] == 3 and g["eval_clips"] == 2 for g in groups), groups)

    def test_split_is_balanced_within_each_instrument(self):
        # Cân toàn cục sẽ dồn 3 nguồn lớn của đàn tranh vào train và để sáo trúc lấp val/test.
        groups = ([{"source": f"tranh{i}", "clips": n, "split": "unassigned", "instruments": "dan_tranh"}
                   for i, n in enumerate([300, 250, 200])]
                  + [{"source": f"sao{i}", "clips": n, "split": "unassigned", "instruments": "sao_truc"}
                     for i, n in enumerate([40, 35, 30])])
        plan = splits.propose(groups)
        for instrument in ("dan_tranh", "sao_truc"):
            mine = {plan[g["source"]] for g in groups if g["instruments"] == instrument}
            self.assertEqual(mine, set(splits.SPLITS), instrument)
        self.assertEqual(splits.coverage_warnings(groups, plan), [])
        self.assertEqual(plan, splits.propose(list(reversed(groups))))

    def test_coverage_warning_when_instrument_lacks_sources(self):
        groups = [{"source": f"bau{i}", "clips": 100, "split": "unassigned", "instruments": "dan_bau"} for i in range(2)]
        plan = splits.propose(groups)
        # 2 nguồn không đủ cho 3 tập: không ép chia đôi, mà cảnh báo thiếu ở cả val và test
        warnings = splits.coverage_warnings(groups, plan)
        self.assertEqual(len(warnings), 2)
        self.assertTrue(all("dan_bau" in w for w in warnings))
        self.assertTrue(any("val" in w for w in warnings) and any("test" in w for w in warnings))
        rows = splits.statistics_by_instrument(groups, plan)
        self.assertEqual(sum(r["Số nguồn"] for r in rows), 2)

    def test_same_channel_sources_stay_in_one_split(self):
        groups = [{"source": s, "clips": n, "split": "unassigned", "instruments": "dan_tranh"}
                  for s, n in [("hp1", 230), ("hp2", 200), ("hp3", 170), ("dh1", 60), ("dh2", 50), ("hl1", 55), ("hl2", 50)]]
        channels = {"hp1": "Hai Phuong", "hp2": "Hai Phuong", "hp3": "Hai Phuong",
                    "dh1": "Dan Huong", "dh2": "Dan Huong", "hl1": "Huyen Ly", "hl2": "Huyen Ly"}
        plan = splits.propose(groups, channels=channels)
        for channel in set(channels.values()):
            self.assertEqual(len({plan[s] for s, c in channels.items() if c == channel}), 1, channel)
        self.assertEqual(set(plan.values()), set(splits.SPLITS))
        self.assertEqual(splits.channel_warnings(groups, plan, channels), [])
        # không gom thì cùng kênh có thể rơi vào nhiều tập -> có cảnh báo
        plain = splits.propose(groups)
        self.assertTrue(any("nhiều tập" in w for w in splits.channel_warnings(groups, plain, channels)))

    def test_single_channel_falls_back_to_sources_with_warning(self):
        groups = [{"source": f"sao{i}", "clips": 40, "split": "unassigned", "instruments": "sao_truc"} for i in range(5)]
        channels = {f"sao{i}": "Sao Truc Tay Bac" for i in range(5)}
        plan = splits.propose(groups, channels=channels)
        self.assertEqual(set(plan.values()), set(splits.SPLITS))      # vẫn chia được theo nguồn
        warnings = splits.channel_warnings(groups, plan, channels)
        self.assertEqual(len(warnings), 1)
        self.assertIn("chỉ có 1 kênh", warnings[0])

    def test_load_source_channels(self):
        raw = self.root / "data" / "raw"
        (raw / "dan_bau" / "vid1").mkdir(parents=True)
        (raw / "dan_bau" / "vid1" / "source.json").write_text(json.dumps({"video_id": "vid1", "channel": "A"}), encoding="utf-8")
        (raw / "source_channels.json").write_text(json.dumps({"vid1": {"channel": "A"}, "vid2": {"channel": "B"},
                                                              "vid3": {"channel": None}}), encoding="utf-8")
        self.assertEqual(splits.load_source_channels(self.root / "data"), {"vid1": "A", "vid2": "B"})

    def test_duplicate_source_across_folders_is_one_group(self):
        duplicate = self.root / "duplicate"
        shutil.copytree(self.directories[0], duplicate)
        dirs = [self.directories[0], duplicate]
        groups, versions, _ = splits.snapshot(dirs)
        self.assertEqual(len(groups), 1)
        splits.apply_assignments(dirs, {"video0": "test"}, versions)
        self.assertEqual(splits.snapshot(dirs)[0][0]["split"], "test")

    def test_stale_preview_rejected_without_writes(self):
        groups, versions, _ = splits.snapshot(self.directories)
        path = self.directories[0] / "metadata.json"
        path.write_text(path.read_text() + "\n")
        before = [p.read_bytes() for d in self.directories for p in d.glob("*.csv")]
        with self.assertRaisesRegex(ValueError, "thay đổi"):
            splits.apply_assignments(self.directories, splits.propose(groups), versions)
        self.assertEqual(before, [p.read_bytes() for d in self.directories for p in d.glob("*.csv")])

    def test_preserves_unsaved_review_and_audio_and_blocks_unassigned_export(self):
        groups, versions, _ = splits.snapshot(self.directories)
        review = self.directories[0] / "review.csv"
        review.write_text(review.read_text(encoding="utf-8-sig").replace("Bamboo flute.", "My edited caption."))
        before = {p: p.read_bytes() for d in self.directories for p in d.iterdir() if p.suffix == ".wav" or p.name == "review.csv"}
        splits.apply_assignments(self.directories, {g["source"]: "unassigned" for g in groups}, versions)
        self.assertTrue(all(p.read_bytes() == value for p, value in before.items()))
        with self.assertRaisesRegex(ValueError, "chưa phân tập"):
            export_audiofolder(self.directories, self.root / "blocked")
        self.assertFalse((self.root / "blocked").exists())

    def test_write_failure_rolls_back_all_directories(self):
        groups, versions, _ = splits.snapshot(self.directories)
        before = {p: p.read_bytes() for d in self.directories for p in d.iterdir() if p.suffix in {".json", ".csv"}}
        original = splits.atomic_write
        calls = 0
        def failing(path, text):
            nonlocal calls
            calls += 1
            if calls == 3:
                raise OSError("disk error")
            original(path, text)
        with patch.object(splits, "atomic_write", side_effect=failing):
            with self.assertRaises(OSError):
                splits.apply_assignments(self.directories, {g["source"]: "test" for g in groups}, versions)
        self.assertTrue(all(p.read_bytes() == value for p, value in before.items()))
