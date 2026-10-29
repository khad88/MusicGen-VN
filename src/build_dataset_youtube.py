#!/usr/bin/env python3
"""Tải một video YouTube và tạo dataset 4 giây, gối đầu 2 giây.

Ví dụ:
    .venv/bin/python src/build_dataset_youtube.py --url "https://youtu.be/VIDEO_ID"
    # Mặc định sáo trúc; đổi bằng --instrument dan_bau hoặc dan_tranh.
"""

from __future__ import annotations

import argparse
from datetime import datetime, timezone
import json
from pathlib import Path
import re
import shutil
import subprocess
import sys
from urllib.parse import parse_qs, urlparse

PROJECT_DIR = Path(__file__).resolve().parents[1]


def youtube_id(url: str) -> str:
    """Chỉ nhận link video; bỏ playlist và thời điểm để xử lý toàn bài."""
    parsed = urlparse(url.strip())
    host = (parsed.hostname or "").lower()
    parts = parsed.path.strip("/").split("/")
    video_id = ""
    if parsed.scheme in {"http", "https"}:
        if host == "youtu.be" and len(parts) == 1:
            video_id = parts[0]
        elif host in {"youtube.com", "www.youtube.com", "m.youtube.com", "music.youtube.com"}:
            if parsed.path == "/watch":
                video_id = parse_qs(parsed.query).get("v", [""])[0]
            elif len(parts) == 2 and parts[0] in {"shorts", "live", "embed"}:
                video_id = parts[1]
    if not re.fullmatch(r"[A-Za-z0-9_-]{11}", video_id):
        raise ValueError("Cần link một video YouTube hợp lệ, không phải link kênh hoặc playlist.")
    return video_id


def download_audio(url: str, video_id: str, directory: Path) -> Path:
    try:
        import yt_dlp
    except ImportError as exc:
        raise RuntimeError('Thiếu yt-dlp. Chạy: .venv/bin/python -m pip install -U "yt-dlp[default]"') from exc
    runtimes = {name: {} for name in ("deno", "node", "bun") if shutil.which(name)}
    if not runtimes:
        raise RuntimeError("Cần JavaScript runtime để tải YouTube. Trên macOS có Homebrew: brew install deno")
    import imageio_ffmpeg

    directory.mkdir(parents=True, exist_ok=True)
    options = {
        "format": "bestaudio",
        "noplaylist": True,
        "overwrites": False,
        "outtmpl": str(directory / "%(id)s.%(ext)s"),
        "ffmpeg_location": imageio_ffmpeg.get_ffmpeg_exe(),
        "js_runtimes": runtimes,
    }
    try:
        with yt_dlp.YoutubeDL(options) as downloader:
            info = downloader.extract_info(url, download=True)
            if not info or info.get("id") != video_id or info.get("entries") is not None:
                raise RuntimeError("YouTube không trả về đúng video được yêu cầu.")
            downloads = info.get("requested_downloads") or []
            filename = downloads[0].get("filepath") if downloads else None
            audio = Path(filename or downloader.prepare_filename(info)).resolve()
    except yt_dlp.utils.DownloadError as exc:
        raise RuntimeError(f"Không tải được audio: {exc}") from exc
    if not audio.is_relative_to(directory.resolve()) or not audio.is_file():
        raise RuntimeError("Không tìm thấy file audio sau khi tải.")
    source = {
        "video_id": video_id, "url": url, "title": info.get("title"),
        "channel": info.get("channel"), "duration_seconds": info.get("duration"),
        "audio_filename": audio.name, "downloaded_at": datetime.now(timezone.utc).isoformat(),
    }
    (directory / "source.json").write_text(json.dumps(source, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    return audio


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--url", required=True, help="Link một video YouTube, đặt trong dấu ngoặc kép.")
    parser.add_argument("--instrument", choices=("sao_truc", "dan_bau", "dan_tranh"), default="sao_truc")
    parser.add_argument("--data-dir", type=Path, default=PROJECT_DIR / "data", help="Thư mục dữ liệu gốc.")
    parser.add_argument("--output-dir", type=Path, help="Thư mục mới nếu muốn xử lý lại cùng video.")
    args = parser.parse_args(argv)
    try:
        video_id = youtube_id(args.url)
        url = f"https://www.youtube.com/watch?v={video_id}"
        raw = args.data_dir.resolve() / "raw" / args.instrument / video_id
        output = (args.output_dir or args.data_dir / "processed" / args.instrument / video_id).resolve()
        if output.exists() and (not output.is_dir() or any(output.iterdir())):
            raise ValueError(f"Đầu ra đã có dữ liệu: {output}. Dùng --output-dir với thư mục mới nếu muốn chạy lại.")
        print(f"[1/2] Tải audio: {url}", flush=True)
        audio = download_audio(url, video_id, raw)
        print(f"[2/2] Xử lý toàn bài → {output}", flush=True)
        command = [
            sys.executable, str(PROJECT_DIR / "src" / "preprocess_proposal_1.py"),
            "--input", str(audio), "--output-dir", str(output),
            "--instrument", args.instrument, "--id-prefix", f"{args.instrument}_{video_id}",
            "--target-sr", "32000", "--segment-duration", "4", "--hop-duration", "2",
            "--split-ratio", "1,0,0",
        ]
        result = subprocess.run(command, check=False)
        if result.returncode:
            print("Pipeline chưa hoàn tất. Xem lỗi phía trên; audio gốc được giữ để chạy lại.", file=sys.stderr)
            return result.returncode
        print(f"\nĐã tạo dataset. Mở {output / 'review.csv'} để nghe duyệt.")
        print("Các mẫu đang pending. Mỗi video ở tập train; cần bản thu khác cho validation/test.")
        return 0
    except (ValueError, RuntimeError, OSError) as exc:
        print(f"[Lỗi] {exc}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
