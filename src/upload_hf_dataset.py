#!/usr/bin/env python3
"""Upload bản export AudioFolder vào một dataset repository đã tạo trên Hugging Face.

Đăng nhập trước bằng: .venv/bin/hf auth login
--check-only kiểm tra tại máy, không truy cập mạng.
Mặc định yêu cầu bản export chứa cả dữ liệu cũ nếu repository đã có dữ liệu.
--replace thay nội dung repository bằng bản export, giữ .gitattributes.
"""

from __future__ import annotations

import argparse
from collections import Counter
import json
import math
from pathlib import Path, PurePosixPath
import re
import sys

import soundfile as sf

FIELDS = {"file_name", "id", "text", "text_vi", "instrument", "source_id", "start_time_s",
          "end_time_s", "duration_s", "f0_hz", "note_en", "pitch_status", "voiced_ratio",
          "spectral_centroid_hz"}
# Trường bổ sung mà export_hf_dataset.py có thể ghi (đường F0, thuộc tính, captions_en).
from export_hf_dataset import OPTIONAL_EXPORT_FIELDS  # noqa: E402
DATA_SUFFIXES = {".wav", ".flac", ".mp3", ".ogg", ".opus", ".m4a", ".webm", ".mp4",
                 ".json", ".jsonl", ".csv", ".parquet", ".arrow", ".zip", ".tar", ".gz"}


def validate_export(directory: Path) -> tuple[dict[str, Path], dict[str, int]]:
    """Chỉ cho phép README và WAV được metadata tham chiếu; không upload file phụ."""
    directory = directory.resolve()

    def checked_file(path: Path) -> Path:
        if (not path.is_file() or not path.resolve().is_relative_to(directory)
                or path.is_symlink() or any(p.is_symlink() for p in path.parents if p != directory.parent)):
            raise ValueError(f"File thiếu hoặc đường dẫn không hợp lệ: {path}")
        return path

    files = {"README.md": checked_file(directory / "README.md")}
    counts = Counter()
    ids, windows = set(), set()
    source_splits = {}
    for split in ("train", "validation", "test"):
        metadata_path = directory / split / "metadata.jsonl"
        if not metadata_path.exists():
            continue
        checked_file(metadata_path)
        rows = [json.loads(line) for line in metadata_path.read_text(encoding="utf-8").splitlines() if line.strip()]
        if not rows:
            raise ValueError(f"Metadata rỗng: {split}")
        for row in rows:
            if not isinstance(row, dict) or not FIELDS <= set(row) <= FIELDS | OPTIONAL_EXPORT_FIELDS:
                raise ValueError(f"Schema {split} khác bản export. Hãy chạy export_hf_dataset.py trước.")
            captions = row.get("captions_en", [])
            if not isinstance(captions, list) or any(not isinstance(c, str) or not c.strip() for c in captions):
                raise ValueError(f"captions_en không hợp lệ: {row['id']}")
            contour = row.get("f0_contour_hz")
            if contour is not None and (not isinstance(contour, list) or len(contour) != 200):
                raise ValueError(f"f0_contour_hz cần đúng 200 giá trị (4 s × 50 khung/s): {row['id']}")
            clip_id = row["id"]
            if not isinstance(clip_id, str) or not re.fullmatch(r"[A-Za-z0-9_-]+", clip_id) or clip_id in ids:
                raise ValueError(f"ID không hợp lệ hoặc trùng: {clip_id}")
            ids.add(clip_id)
            if row["file_name"] != f"audio/{clip_id}.wav":
                raise ValueError(f"Đường dẫn audio không khớp ID: {clip_id}")
            if any(not isinstance(row[key], str) or not row[key].strip() for key in ("text", "text_vi", "source_id")):
                raise ValueError(f"Thiếu caption hoặc nguồn: {clip_id}")
            if row["instrument"] not in {"sao_truc", "dan_bau", "dan_tranh"}:
                raise ValueError(f"Nhạc cụ không hợp lệ: {clip_id}")
            start, end, duration = (float(row[key]) for key in ("start_time_s", "end_time_s", "duration_s"))
            if not all(map(math.isfinite, (start, end, duration))) or start < 0 or abs(end - start - 4) > 1/32000 or abs(duration - 4) > 1/32000:
                raise ValueError(f"Thời gian không hợp lệ: {clip_id}")
            source = row["source_id"]
            if source in source_splits and source_splits[source] != split:
                raise ValueError(f"Nguồn {source} nằm ở nhiều split.")
            source_splits[source] = split
            window = (source, start, end)
            if window in windows:
                raise ValueError(f"Đoạn nguồn bị lặp: {clip_id}")
            windows.add(window)
            json.dumps(row, allow_nan=False)
            name = f"{split}/{row['file_name']}"
            audio = checked_file(directory / name)
            info = sf.info(audio)
            if (info.samplerate, info.channels, info.frames) != (32000, 1, 128000):
                raise ValueError(f"WAV phải mono 32 kHz, 4 giây: {clip_id}")
            files[name] = audio
            counts[split] += 1
        files[f"{split}/metadata.jsonl"] = metadata_path
    if not counts:
        raise ValueError("Không có split hợp lệ. --input phải trỏ tới thư mục do export_hf_dataset.py tạo.")
    return files, dict(counts)


def upload_export(api, repo_id: str, files: dict[str, Path], replace: bool = False,
                  message: str = "Upload reviewed Vietnamese instrument dataset"):
    from huggingface_hub import CommitOperationAdd, CommitOperationDelete

    info = api.repo_info(repo_id=repo_id, repo_type="dataset", revision="main")
    remote_files = {item.rfilename for item in info.siblings}
    stale = remote_files - set(files) - {".gitattributes"}
    stale_data = {name for name in stale if PurePosixPath(name).suffix.lower() in DATA_SUFFIXES}
    if stale_data and not replace:
        raise ValueError(
            "Repository có file dữ liệu không nằm trong bản export này. "
            "Để bổ sung: export lại gồm cả nguồn cũ và mới. "
            "Để thay toàn bộ: dùng --replace. File cũ: " + ", ".join(sorted(stale_data)[:8])
        )
    # Tất cả thao tác trong một commit, gắn với revision đã kiểm tra để tránh ghi đè cập nhật đồng thời.
    operations = [CommitOperationAdd(path_in_repo=name, path_or_fileobj=str(path)) for name, path in sorted(files.items())]
    if replace:
        operations.extend(CommitOperationDelete(path_in_repo=name) for name in sorted(stale))
    print(f"Upload {len(files)} file; xóa {len(stale) if replace else 0} file cũ.", flush=True)
    return api.create_commit(repo_id=repo_id, repo_type="dataset", revision="main",
                             operations=operations, commit_message=message, parent_commit=info.sha)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--input", type=Path, required=True, help="Thư mục export có README.md và các split.")
    parser.add_argument("--repo-id", required=True, help="Ví dụ vn-traditional-instruments/vietnamese-traditional-instruments.")
    parser.add_argument("--check-only", action="store_true", help="Chỉ kiểm tra dữ liệu tại máy; không upload, không cần đăng nhập.")
    parser.add_argument("--replace", action="store_true", help="Thay toàn bộ nội dung repo bằng bản export; giữ .gitattributes và lịch sử commit.")
    parser.add_argument("--commit-message", default="Upload reviewed Vietnamese instrument dataset")
    args = parser.parse_args(argv)
    try:
        from huggingface_hub import HfApi, get_token
        from huggingface_hub.utils import validate_repo_id
        validate_repo_id(args.repo_id)
        if args.repo_id.count("/") != 1:
            raise ValueError("--repo-id cần dạng username/dataset-name.")
        files, counts = validate_export(args.input)
        print(json.dumps({"repo_id": args.repo_id, "files": len(files), "splits": counts,
                          "mode": "replace" if args.replace else "update"}, ensure_ascii=False, indent=2))
        if args.check_only:
            print("Kiểm tra tại máy thành công. Chưa kiểm tra repository hoặc quyền upload.")
            return 0
        token = get_token()
        if not token:
            raise ValueError("Chưa đăng nhập. Chạy .venv/bin/hf auth login với token có quyền ghi dataset.")
        commit = upload_export(HfApi(token=token), args.repo_id, files, args.replace, args.commit_message)
        print(f"Upload thành công: https://huggingface.co/datasets/{args.repo_id}")
        print(f"Commit: {commit.commit_url}")
        return 0
    except ImportError:
        print("[Lỗi] Thiếu phụ thuộc. Chạy .venv/bin/python -m pip install -r requirements.txt", file=sys.stderr)
        return 1
    except Exception as exc:
        # Không in token; lỗi HTTP SDK gồm trạng thái/quyền để người dùng xử lý.
        print(f"[Lỗi] {exc}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
