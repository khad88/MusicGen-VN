"""Kiểm tra điều phối giao diện trên dữ liệu tạm; không tải video hoặc upload thật."""

import io
import json
from pathlib import Path
import sys
from unittest import TestCase
from unittest.mock import Mock, patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
import dataset_workflow as workflow
import test_hf_export as fixtures
from preprocess.dataset_writer import export_dataset


class DatasetWorkflowTest(TestCase):
    def setUp(self):
        self.fixture = fixtures.HfExportTest()
        self.fixture.setUp()
        self.addCleanup(self.fixture.doCleanups)
        self.root = self.fixture.root.resolve()
        self.data_dir = self.root / "data"
        self.directory = self.data_dir / "processed/sao_truc/7kaU8h_d73U"
        self.directory.parent.mkdir(parents=True)
        self.fixture.source.rename(self.directory)
        export_dataset(self.fixture.records, self.directory, target_sr=32000, instrument_name="Sáo trúc", split_ratios=(1, 0, 0))

    def test_open_existing_video_without_running_pipeline(self):
        with patch.object(workflow.subprocess, "Popen") as popen:
            directory, reused = workflow.process_video("https://youtu.be/7kaU8h_d73U", "sao_truc", self.data_dir)
        self.assertEqual(directory, self.directory)
        self.assertTrue(reused)
        popen.assert_not_called()

    def test_history_does_not_include_backups(self):
        backup = self.directory / "review_backups/old"
        backup.mkdir(parents=True)
        (backup / "metadata.json").write_text('{}')
        self.assertEqual(workflow.discover_datasets(self.data_dir), [self.directory])

    def test_save_manual_captions_and_export_preserves_audio(self):
        _, rows, revision = workflow.load_review(self.directory)
        waves = {p: p.read_bytes() for p in self.directory.glob("*.wav")}
        for row in rows:
            row["decision"] = "keep"
        rows[0]["prompt_vi"] = "Caption đã được tôi sửa."
        result = workflow.save_review(self.directory, rows, "test_reviewer", revision)
        self.assertEqual(result["training_ready_segments"], 3)
        metadata, saved, _ = workflow.load_review(self.directory)
        self.assertEqual(saved[0]["prompt_vi"], "Caption đã được tôi sửa.")
        self.assertEqual(metadata["records"][0]["caption_status"], "reviewed")
        exported = workflow.export_selection([self.directory], self.data_dir)
        self.assertEqual(exported["exported"], 3)
        self.assertTrue((Path(exported["output_dir"]) / "train/metadata.jsonl").is_file())
        for path, content in waves.items():
            self.assertEqual(path.read_bytes(), content)
        self.assertEqual(list(self.directory.glob(".review-ui-*")), [])

    def test_stale_or_invalid_edits_leave_review_untouched(self):
        _, rows, revision = workflow.load_review(self.directory)
        before = (self.directory / "review.csv").read_bytes()
        rows[0]["decision"] = "invalid"
        with self.assertRaises(ValueError):
            workflow.save_review(self.directory, rows, "test_reviewer", revision)
        self.assertEqual(before, (self.directory / "review.csv").read_bytes())
        metadata = self.directory / "metadata.json"
        metadata.write_text(metadata.read_text() + "\n")
        with self.assertRaisesRegex(ValueError, "thay đổi"):
            workflow.save_review(self.directory, rows, "test_reviewer", revision)
        self.assertEqual(before, (self.directory / "review.csv").read_bytes())

    def test_partial_attempt_uses_new_directory_and_writes_log(self):
        partial = self.directory.with_name("5o8ETE7DaFA")
        partial.mkdir()
        (partial / "keep.txt").write_text("old attempt")
        process = Mock(stdout=io.StringIO("processing\nfinished\n"))
        process.wait.return_value = 0
        process.poll.return_value = 0
        lines = []
        with patch.object(workflow.subprocess, "Popen", return_value=process) as popen, patch.object(workflow, "load_review"), \
                patch("dataset_splits.snapshot", return_value=([{"source": "5o8ETE7DaFA"}], {}, {})), \
                patch("dataset_splits.apply_assignments") as assign:
            directory, reused = workflow.process_video("https://youtu.be/5o8ETE7DaFA", "sao_truc", self.data_dir, lines.append)
        assign.assert_called_once_with([directory], {"5o8ETE7DaFA": "unassigned"}, {})
        self.assertEqual(directory.name, "5o8ETE7DaFA_run2")
        self.assertFalse(reused)
        self.assertEqual((partial / "keep.txt").read_text(), "old attempt")
        self.assertIn("--output-dir", popen.call_args.args[0])
        self.assertEqual(lines, ["processing", "finished"])
        self.assertIn("finished", (self.data_dir / "raw/sao_truc/5o8ETE7DaFA/pipeline.log").read_text())

    def test_failed_processing_reports_error(self):
        process = Mock(stdout=io.StringIO("download failed\n"))
        process.wait.return_value = 1
        process.poll.return_value = 1
        with patch.object(workflow.subprocess, "Popen", return_value=process):
            with self.assertRaisesRegex(RuntimeError, "download failed"):
                workflow.process_video("https://youtu.be/5o8ETE7DaFA", "sao_truc", self.data_dir)
