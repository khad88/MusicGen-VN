"""Kiểm tra luồng YouTube bằng downloader giả lập; không truy cập mạng/dataset thật."""

import contextlib
import io
import json
from pathlib import Path
import sys
import tempfile
from types import SimpleNamespace
import unittest
from unittest.mock import patch

import numpy as np
import soundfile as sf

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
import build_dataset_youtube as youtube


class YoutubePipelineTest(unittest.TestCase):
    def test_video_urls_and_rejected_urls(self):
        for url in (
            "https://www.youtube.com/watch?v=5o8ETE7DaFA&list=playlist&index=5",
            "https://youtu.be/5o8ETE7DaFA?t=30",
            "https://youtube.com/shorts/5o8ETE7DaFA",
            "https://youtube.com/live/5o8ETE7DaFA",
        ):
            self.assertEqual(youtube.youtube_id(url), "5o8ETE7DaFA")
        for url in ("https://youtube.com/playlist?list=abc", "https://youtube.com.evil/watch?v=5o8ETE7DaFA", "file:///video", "https://youtu.be/../../bad"):
            with self.assertRaises(ValueError):
                youtube.youtube_id(url)

    def test_existing_dataset_blocks_before_downloading(self):
        with tempfile.TemporaryDirectory() as temp:
            output = Path(temp) / "processed/sao_truc/5o8ETE7DaFA"
            output.mkdir(parents=True)
            sentinel = output / "metadata.json"
            sentinel.write_text("existing dataset")
            with patch.object(youtube, "download_audio") as download, contextlib.redirect_stderr(io.StringIO()):
                code = youtube.main(["--url", "https://youtu.be/5o8ETE7DaFA", "--data-dir", temp])
            self.assertEqual(code, 1)
            download.assert_not_called()
            self.assertEqual(sentinel.read_text(), "existing dataset")

    def test_downloader_options_audio_path_and_provenance(self):
        with tempfile.TemporaryDirectory() as temp:
            directory = Path(temp)
            audio = directory / "5o8ETE7DaFA.webm"
            options = {}

            class FakeDownloader:
                def __init__(self, opts):
                    options.update(opts)
                def __enter__(self):
                    return self
                def __exit__(self, *args):
                    return False
                def extract_info(self, url, download):
                    audio.write_bytes(b"mock download")
                    return {"id": "5o8ETE7DaFA", "title": "Test flute", "requested_downloads": [{"filepath": str(audio)}]}

            fake_module = SimpleNamespace(YoutubeDL=FakeDownloader, utils=SimpleNamespace(DownloadError=RuntimeError))
            with patch.dict(sys.modules, {"yt_dlp": fake_module}), patch.object(youtube.shutil, "which", return_value="/mock/deno"):
                result = youtube.download_audio("https://www.youtube.com/watch?v=5o8ETE7DaFA", "5o8ETE7DaFA", directory)
            self.assertEqual(result, audio.resolve())
            self.assertTrue(options["noplaylist"])
            self.assertFalse(options["overwrites"])
            self.assertEqual(options["format"], "bestaudio")
            source = json.loads((directory / "source.json").read_text())
            self.assertEqual(source["video_id"], "5o8ETE7DaFA")
            self.assertEqual(source["title"], "Test flute")

    def test_full_pipeline_with_synthetic_download(self):
        def synthetic_download(url, video_id, directory):
            self.assertEqual(url, "https://www.youtube.com/watch?v=5o8ETE7DaFA")
            directory.mkdir(parents=True)
            audio = directory / f"{video_id}.wav"
            sr = 32000
            time = np.arange(6 * sr) / sr
            sf.write(audio, 0.1 * np.sin(2 * np.pi * 440 * time), sr)
            return audio

        with tempfile.TemporaryDirectory() as temp:
            with patch.object(youtube, "download_audio", side_effect=synthetic_download):
                code = youtube.main(["--url", "https://youtu.be/5o8ETE7DaFA?t=30", "--data-dir", temp])
            self.assertEqual(code, 0)
            output = Path(temp) / "processed/sao_truc/5o8ETE7DaFA"
            metadata = json.loads((output / "metadata.json").read_text())
            self.assertEqual(len(metadata["records"]), 2)
            self.assertEqual(metadata["training_ready_segments"], 0)
            self.assertEqual(metadata["review_counts"], {"pending": 2})
            for record in metadata["records"]:
                self.assertTrue(record["id"].startswith("sao_truc_5o8ETE7DaFA_"))
                self.assertEqual(record["split"], "train")
                audio = sf.info(output / record["relative_path"])
                self.assertEqual((audio.samplerate, audio.frames, audio.channels), (32000, 128000, 1))
            self.assertTrue((output / "review.csv").is_file())


if __name__ == "__main__":
    unittest.main()
