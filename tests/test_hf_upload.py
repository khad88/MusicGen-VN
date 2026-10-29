"""Kiểm tra upload bằng API giả lập, không sử dụng tài khoản hoặc mạng thật."""

import contextlib
import io
from pathlib import Path
import sys
from types import SimpleNamespace
import unittest
from unittest.mock import Mock, patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
import export_hf_dataset as exporter
import upload_hf_dataset as uploader
import test_hf_export as fixtures


class HfUploadTest(unittest.TestCase):
    def setUp(self):
        self.fixture = fixtures.HfExportTest()
        self.fixture.setUp()
        self.addCleanup(self.fixture.doCleanups)
        exporter.export_audiofolder([self.fixture.source], self.fixture.output)
        self.output = self.fixture.output
        self.api = Mock()
        self.api.repo_info.return_value = SimpleNamespace(
            sha="old-sha", siblings=[SimpleNamespace(rfilename=".gitattributes"), SimpleNamespace(rfilename="README.md")])
        self.api.create_commit.return_value = SimpleNamespace(commit_url="https://example.test/commit")

    def test_upload_only_selected_files_with_dataset_type_and_parent_commit(self):
        (self.output / ".env").write_text("DO_NOT_UPLOAD=secret")
        files, counts = uploader.validate_export(self.output)
        self.assertEqual(counts, {"train": 1})
        self.assertNotIn(".env", files)
        uploader.upload_export(self.api, "tester/dataset", files)
        kwargs = self.api.create_commit.call_args.kwargs
        self.assertEqual(kwargs["repo_type"], "dataset")
        self.assertEqual(kwargs["parent_commit"], "old-sha")
        self.assertEqual({op.path_in_repo for op in kwargs["operations"]}, set(files))
        self.assertEqual(len(kwargs["operations"]), 3)

    def test_existing_remote_data_requires_explicit_replace(self):
        self.api.repo_info.return_value.siblings.append(SimpleNamespace(rfilename="train/audio/old.wav"))
        files, _ = uploader.validate_export(self.output)
        with self.assertRaisesRegex(ValueError, "--replace"):
            uploader.upload_export(self.api, "tester/dataset", files)
        self.api.create_commit.assert_not_called()
        uploader.upload_export(self.api, "tester/dataset", files, replace=True)
        from huggingface_hub import CommitOperationDelete
        deleted = {op.path_in_repo for op in self.api.create_commit.call_args.kwargs["operations"] if isinstance(op, CommitOperationDelete)}
        self.assertEqual(deleted, {"train/audio/old.wav"})

    def test_default_keeps_unrelated_remote_documents(self):
        self.api.repo_info.return_value.siblings.append(SimpleNamespace(rfilename="LICENSE"))
        files, _ = uploader.validate_export(self.output)
        uploader.upload_export(self.api, "tester/dataset", files)
        self.assertEqual(len(self.api.create_commit.call_args.kwargs["operations"]), len(files))

    def test_missing_wav_and_symlink_rejected(self):
        wav = next((self.output / "train/audio").glob("*.wav"))
        wav.unlink()
        with self.assertRaisesRegex(ValueError, "File thiếu"):
            uploader.validate_export(self.output)
        wav.symlink_to(self.fixture.source / wav.name)
        with self.assertRaisesRegex(ValueError, "đường dẫn"):
            uploader.validate_export(self.output)

    def test_check_only_does_not_read_token_or_access_hub(self):
        with patch("huggingface_hub.get_token", side_effect=AssertionError("token read")), patch("huggingface_hub.HfApi") as api, contextlib.redirect_stdout(io.StringIO()):
            result = uploader.main(["--input", str(self.output), "--repo-id", "tester/dataset", "--check-only"])
        self.assertEqual(result, 0)
        api.assert_not_called()

    def test_missing_login_has_no_remote_side_effect(self):
        with patch("huggingface_hub.get_token", return_value=None), patch("huggingface_hub.HfApi") as api, contextlib.redirect_stdout(io.StringIO()), contextlib.redirect_stderr(io.StringIO()) as errors:
            result = uploader.main(["--input", str(self.output), "--repo-id", "tester/dataset"])
        self.assertEqual(result, 1)
        self.assertIn("hf auth login", errors.getvalue())
        api.assert_not_called()


if __name__ == "__main__":
    unittest.main()
