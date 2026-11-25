"""Duyệt tự động clip đang pending bằng tỉ lệ năng lượng hài âm (thay cho nghe duyệt thủ công).

Chỉ dùng khi người phụ trách dữ liệu đồng ý duyệt tự động. Mỗi bản ghi được đánh dấu rõ
review_method = "auto_harmonic_filter", reviewer = "auto:harmonic_ratio>=<ngưỡng>" và lưu
harmonic_ratio, để luôn phân biệt được với clip người nghe đã duyệt. Clip đã có quyết định
(approved/rejected) không bị đổi. Ghi theo snapshot-compare-write có sao lưu.
"""

from __future__ import annotations

from datetime import datetime, timezone
import hashlib
from pathlib import Path

import soundfile as sf

from .dataset_writer import review_rows
from .review import _load_metadata, _read_review, _save_with_backup
from .solo_check import harmonic_ratio

DEFAULT_MIN_HARMONIC_RATIO = 0.72


def auto_review(directory: Path, min_ratio: float = DEFAULT_MIN_HARMONIC_RATIO) -> dict:
    directory = directory.resolve()
    before = hashlib.sha256((directory / "metadata.json").read_bytes()).hexdigest()
    metadata = _load_metadata(directory)
    review_file = directory / "review.csv"
    if review_file.exists() and _read_review(review_file) != review_rows(metadata["records"]):
        raise ValueError("review.csv có sửa đổi chưa áp dụng; chạy --apply-review trước để giữ quyết định của bạn.")
    reviewer = f"auto:harmonic_ratio>={min_ratio}"
    now = datetime.now(timezone.utc).isoformat()
    counts = {"approved": 0, "rejected": 0, "unchanged": 0}
    for record in metadata["records"]:
        if record.get("review_status", "pending") != "pending":
            counts["unchanged"] += 1
            continue
        if not record.get("f0_contour_hz"):
            raise ValueError(f"{record['id']}: thiếu f0_contour_hz; chạy refresh_features.py trước.")
        audio, sr = sf.read(directory / record["relative_path"], dtype="float32", always_2d=True)
        ratio = harmonic_ratio(audio.mean(axis=1), sr, record["f0_contour_hz"])
        keep = ratio is not None and ratio >= min_ratio
        record.update(
            harmonic_ratio=ratio,
            review_status="approved" if keep else "rejected",
            caption_status="reviewed" if keep else "draft",
            review_note=("" if keep else f"auto: harmonic_ratio={ratio} < {min_ratio} (nghi lẫn nhạc đệm/tạp âm)"),
            reviewer=reviewer, reviewed_at=now, review_method="auto_harmonic_filter",
        )
        counts["approved" if keep else "rejected"] += 1
    if counts["approved"] + counts["rejected"] == 0:
        return {"directory": str(directory), **counts, "backup_dir": None}
    if hashlib.sha256((directory / "metadata.json").read_bytes()).hexdigest() != before:
        raise ValueError("metadata.json đã thay đổi trong lúc duyệt tự động; không ghi.")
    metadata["last_review"] = {"reviewer": reviewer, "reviewed_at": now}
    backup = _save_with_backup(directory, metadata)
    return {"directory": str(directory), **counts, "backup_dir": str(backup)}
