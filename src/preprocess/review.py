"""Làm mới caption từ metadata có sẵn và áp dụng quyết định nghe duyệt từ CSV."""

from __future__ import annotations

import csv
from datetime import datetime, timezone
import json
from pathlib import Path
import re
import shutil
from uuid import uuid4

from .dataset_writer import atomic_write, render_metadata_files, review_rows, update_review_summary
from .prompt_builder import build_prompts


def _load_metadata(directory: Path) -> dict:
    metadata = json.loads((directory / "metadata.json").read_text(encoding="utf-8"))
    if not isinstance(metadata, dict) or not isinstance(metadata.get("records"), list) or not metadata["records"]:
        raise ValueError("metadata.json cần có danh sách records không rỗng.")
    seen = set()
    for record in metadata["records"]:
        segment_id = record.get("id", "")
        if not isinstance(segment_id, str) or not re.fullmatch(r"[A-Za-z0-9_-]+", segment_id) or segment_id in seen:
            raise ValueError("ID clip trống, không hợp lệ hoặc trùng lặp.")
        seen.add(segment_id)
        path = (directory / record["relative_path"]).resolve()
        if not path.is_relative_to(directory.resolve()) or not path.is_file():
            raise ValueError(f"Tham chiếu WAV không hợp lệ: {segment_id}")
    return metadata


def _read_review(path: Path) -> list[dict]:
    with path.open(encoding="utf-8-sig", newline="") as stream:
        reader = csv.DictReader(stream)
        if not {"id", "relative_path", "decision", "prompt_en", "prompt_vi", "review_note"}.issubset(reader.fieldnames or []):
            raise ValueError("review.csv thiếu cột bắt buộc.")
        try:
            rows = list(reader)
        except csv.Error as exc:
            raise ValueError(f"review.csv không đúng định dạng CSV: {exc}") from exc
        if any(None in row or any(value is None for value in row.values()) for row in rows):
            raise ValueError("review.csv có hàng thừa/thiếu cột.")
        return rows


def _save_with_backup(directory: Path, metadata: dict) -> Path:
    # Chuẩn bị toàn bộ nội dung trước khi viết; nếu có lỗi thì khôi phục file đã viết.
    update_review_summary(metadata)
    texts = render_metadata_files(metadata)
    originals = {name: (directory / name).read_bytes() if (directory / name).is_file() else None for name in texts}
    backup = directory / "review_backups" / (datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%S") + "_" + uuid4().hex[:8])
    backup.mkdir(parents=True)
    for name, original in originals.items():
        if original is not None:
            shutil.copy2(directory / name, backup / name)
    written = []
    try:
        for name, text in texts.items():
            atomic_write(directory / name, text)
            written.append(name)
    except OSError:
        for name in reversed(written):
            if originals[name] is None:
                (directory / name).unlink(missing_ok=True)
            else:
                atomic_write(directory / name, originals[name].decode("utf-8"))
        raise
    return backup


def refresh_captions(directory: Path) -> dict:
    """Dùng số đo đã có để viết lại caption nháp; không đọc hoặc cắt lại audio."""
    directory = directory.resolve()
    metadata = _load_metadata(directory)
    review_file = directory / "review.csv"
    if review_file.exists() and _read_review(review_file) != review_rows(metadata["records"]):
        raise ValueError("review.csv có sửa đổi chưa áp dụng; chạy --apply-review trước để giữ quyết định của bạn.")
    refreshed = 0
    names = {"sáo trúc": "Vietnamese bamboo flute", "đàn bầu": "Dan Bau", "đàn tranh": "Dan Tranh"}
    for record in metadata["records"]:
        if record.get("caption_status") == "reviewed":
            continue
        vi = record.get("instrument_vi") or metadata.get("instrument")
        en = record.get("instrument_en") or names.get((vi or "").casefold())
        if not vi or not en:
            raise ValueError(f"Thiếu tên nhạc cụ của clip {record['id']}.")
        for field in ("timbre", "technique"):
            if record.get(f"{field}_status") != "reviewed":
                record.update({f"{field}_en": None, f"{field}_vi": None, f"{field}_status": "not_inferred"})
        record.update(pitch_status="estimated", caption_status="draft")
        record.setdefault("review_status", "pending")
        record["prompt_en"], record["prompt_vi"], record["note_vi"] = build_prompts(record, en, vi)
        refreshed += 1
    metadata["caption_schema_version"] = 2
    backup = _save_with_backup(directory, metadata)
    return {"refreshed_captions": refreshed, "review_csv": str(review_file), "backup_dir": str(backup),
            "review_counts": metadata["review_counts"]}


def apply_review(review_file: Path, reviewer: str) -> dict:
    """keep = đã nghe và xác nhận clip cùng caption; reject = loại, pending = chưa quyết định."""
    reviewer = reviewer.strip()
    if not reviewer:
        raise ValueError("Cần --reviewer để ghi người nghe duyệt.")
    review_file = review_file.resolve()
    directory = review_file.parent
    metadata = _load_metadata(directory)
    rows = _read_review(review_file)
    records = {r["id"]: r for r in metadata["records"]}
    ids = [row["id"] for row in rows]
    if len(set(ids)) != len(ids) or set(ids) != set(records):
        raise ValueError("review.csv cần chứa đúng một hàng cho mỗi clip; không xóa hàng để loại đoạn.")
    reviewed_at = datetime.now(timezone.utc).isoformat()
    changed = 0
    for row in rows:
        record = records[row["id"]]
        if row["relative_path"] != record["relative_path"]:
            raise ValueError("Không được sửa relative_path hoặc đổi ID clip trong review.csv.")
        decision = row["decision"].strip().lower()
        if decision not in {"pending", "keep", "reject"}:
            raise ValueError(f"decision của {record['id']} cần pending, keep hoặc reject.")
        en, vi = row["prompt_en"].strip(), row["prompt_vi"].strip()
        if decision == "keep" and (not en or not vi):
            raise ValueError(f"Clip giữ lại cần có cả caption EN/VI: {record['id']}")
        updates = {"prompt_en": en, "prompt_vi": vi, "review_note": row["review_note"],
                   "review_status": {"pending": "pending", "keep": "approved", "reject": "rejected"}[decision],
                   "caption_status": "reviewed" if decision == "keep" else "draft"}
        if any(record.get(key, "") != value for key, value in updates.items()):
            record.update(updates, reviewer=reviewer, reviewed_at=reviewed_at, review_method="csv_listening_review")
            changed += 1
    if not changed:
        update_review_summary(metadata)
        return {"changed_segments": 0, "review_counts": metadata["review_counts"]}
    metadata["last_review"] = {"reviewer": reviewer, "reviewed_at": reviewed_at}
    backup = _save_with_backup(directory, metadata)
    return {"changed_segments": changed, "review_counts": metadata["review_counts"],
            "training_ready_segments": metadata["training_ready_segments"], "backup_dir": str(backup)}
