"""Các thao tác dữ liệu cho giao diện; dùng lại pipeline CLI, review và export."""

from __future__ import annotations

import csv
from datetime import datetime, timezone
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
from uuid import uuid4

from build_dataset_youtube import PROJECT_DIR, youtube_id
from export_hf_dataset import export_audiofolder

EDIT_FIELDS = ("id", "decision", "prompt_en", "prompt_vi", "review_note")


def discover_datasets(data_dir: Path) -> list[Path]:
    root = (data_dir / "processed").resolve()
    paths = {p.parent.resolve() for p in root.rglob("metadata.json")
             if "review_backups" not in p.relative_to(root).parts and p.resolve().is_relative_to(root)}
    return sorted(paths, key=lambda p: (p / "metadata.json").stat().st_mtime_ns, reverse=True)


def review_revision(directory: Path) -> tuple:
    return tuple((p.stat().st_mtime_ns, p.stat().st_size) for p in
                 (directory / "metadata.json", directory / "review.csv"))


def load_review(directory: Path) -> tuple[dict, list[dict], tuple]:
    metadata = json.loads((directory / "metadata.json").read_text(encoding="utf-8"))
    records = metadata.get("records") if isinstance(metadata, dict) else None
    if not records or not isinstance(records, list):
        raise ValueError("Nguồn này chưa có các đoạn audio hợp lệ.")
    ids = [r["id"] for r in records]
    if len(set(ids)) != len(ids):
        raise ValueError("Metadata có ID trùng lặp.")
    with (directory / "review.csv").open(encoding="utf-8-sig", newline="") as stream:
        reader = csv.DictReader(stream)
        if not set(EDIT_FIELDS).issubset(reader.fieldnames or []):
            raise ValueError("review.csv thiếu cột cần thiết. Hãy làm mới caption bằng CLI.")
        rows = list(reader)
    if len(rows) != len(ids) or {r.get("id") for r in rows} != set(ids):
        raise ValueError("Danh sách clip trong review.csv không khớp metadata.")
    if any(row.get("decision") not in {"keep", "reject", "pending"} for row in rows):
        raise ValueError("Cột decision cần là pending, keep hoặc reject.")
    return metadata, [{key: row.get(key, "") for key in EDIT_FIELDS} for row in rows], review_revision(directory)


def clip_path(directory: Path, record: dict) -> Path:
    path = (directory / record["relative_path"]).resolve()
    if not path.is_relative_to(directory.resolve()) or not path.is_file():
        raise ValueError("Không tìm thấy audio trong thư mục nguồn.")
    return path


def save_review(directory: Path, edits: list[dict], reviewer: str, expected_revision: tuple) -> dict:
    """Gửi CSV tạm cho apply_review; file thật chỉ đổi sau khi xác thực thành công."""
    if not reviewer.strip():
        raise ValueError("Hãy nhập tên người duyệt.")
    if review_revision(directory) != expected_revision:
        raise ValueError("Dữ liệu đã thay đổi bên ngoài giao diện. Mở lại nguồn trước khi lưu.")
    with (directory / "review.csv").open(encoding="utf-8-sig", newline="") as stream:
        reader = csv.DictReader(stream)
        fields, rows = reader.fieldnames, list(reader)
    updates = {r["id"]: r for r in edits}
    if len(updates) != len(edits) or len(edits) != len(rows) or set(updates) != {r["id"] for r in rows}:
        raise ValueError("Không được thêm, xóa hoặc đổi ID clip trong bảng duyệt.")
    for row in rows:
        row.update({key: updates[row["id"]].get(key, "") for key in EDIT_FIELDS if key != "id"})
    temporary = None
    try:
        with tempfile.NamedTemporaryFile(mode="w", encoding="utf-8-sig", newline="", dir=directory,
                                         prefix=".review-ui-", suffix=".csv", delete=False) as stream:
            temporary = Path(stream.name)
            writer = csv.DictWriter(stream, fieldnames=fields)
            writer.writeheader()
            writer.writerows(rows)
        from preprocess.review import apply_review
        return apply_review(temporary, reviewer)
    finally:
        if temporary:
            temporary.unlink(missing_ok=True)


def export_selection(directories: list[Path], data_dir: Path) -> dict:
    if not directories:
        raise ValueError("Hãy chọn ít nhất một nguồn để export.")
    version = datetime.now(timezone.utc).strftime("%Y%m%d_%H%M%S") + "_" + uuid4().hex[:6]
    output = data_dir / "exports" / f"vietnamese-traditional-instruments_{version}"
    return export_audiofolder(directories, output)


def process_video(url: str, instrument: str, data_dir: Path, on_line=None) -> tuple[Path, bool]:
    """Chạy CLI có log, hoặc mở kết quả đã hoàn tất; không ghi đè lần chạy lỗi."""
    if instrument not in {"sao_truc", "dan_bau", "dan_tranh"}:
        raise ValueError("Nhạc cụ không hợp lệ.")
    video_id = youtube_id(url)
    output = data_dir.resolve() / "processed" / instrument / video_id
    if (output / "metadata.json").is_file() and (output / "review.csv").is_file():
        load_review(output)
        return output, True
    base, attempt = output, 2
    while output.exists():
        output = base.with_name(f"{base.name}_run{attempt}")
        attempt += 1
    command = [sys.executable, str(PROJECT_DIR / "src/build_dataset_youtube.py"),
               "--url", url, "--instrument", instrument, "--data-dir", str(data_dir.resolve()),
               "--output-dir", str(output)]
    log_dir = data_dir.resolve() / "raw" / instrument / video_id
    log_dir.mkdir(parents=True, exist_ok=True)
    tail = []
    with (log_dir / "pipeline.log").open("w", encoding="utf-8") as log:
        process = subprocess.Popen(command, stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
                                   text=True, encoding="utf-8", errors="replace",
                                   env={**os.environ, "PYTHONUNBUFFERED": "1"})
        try:
            for line in process.stdout:
                log.write(line)
                log.flush()
                tail = (tail + [line.rstrip()])[-60:]
                if on_line:
                    on_line(line.rstrip())
            returncode = process.wait()
        finally:
            if process.poll() is None:
                process.terminate()
                try:
                    process.wait(timeout=10)
                except subprocess.TimeoutExpired:
                    process.kill()
                    process.wait()
            if process.stdout:
                process.stdout.close()
    if returncode:
        raise RuntimeError("Xử lý chưa hoàn tất.\n" + "\n".join(tail))
    load_review(output)
    from dataset_splits import snapshot, apply_assignments
    groups, versions, _ = snapshot([output])
    apply_assignments([output], {g["source"]: "unassigned" for g in groups}, versions)
    return output, False
