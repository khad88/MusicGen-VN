"""Tính lại đặc trưng đường cao độ (features v3) cho dữ liệu đã xử lý, không cắt lại audio.

Chỉ THÊM/CẬP NHẬT các trường đặc trưng mới (CONTOUR_FIELDS, rms_db). Không đổi WAV, caption,
quyết định nghe duyệt, split, hay các số đo cũ (f0_hz, note_en...) mà caption đã duyệt có thể
đang trích dẫn. Ghi theo quy tắc snapshot-compare-write: so hash metadata.json trước/sau khi
tính, sao lưu vào review_backups/, ghi nguyên tử và khôi phục nếu lỗi.
"""

from __future__ import annotations

import hashlib
from pathlib import Path
from typing import Callable, Optional

import numpy as np
import soundfile as sf

from .dataset_writer import review_rows
from .instruments import INSTRUMENTS, SAMPLE_RATE, f0_search_range
from .pitch_features import CONTOUR_FIELDS, FEATURES_VERSION, contour_features
from .review import _load_metadata, _read_review, _save_with_backup


def _digest(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def refresh_features(directory: Path, force: bool = False,
                     on_progress: Optional[Callable[[int, int], None]] = None) -> dict:
    directory = directory.resolve()
    before = _digest(directory / "metadata.json")
    metadata = _load_metadata(directory)
    review_file = directory / "review.csv"
    if review_file.exists() and _read_review(review_file) != review_rows(metadata["records"]):
        raise ValueError("review.csv có sửa đổi chưa áp dụng; chạy --apply-review trước để giữ quyết định của bạn.")

    todo = [r for r in metadata["records"]
            if force or int(r.get("features_version") or 0) < FEATURES_VERSION]
    for done, record in enumerate(todo, 1):
        instrument = record.get("instrument_id")
        if instrument not in INSTRUMENTS:
            raise ValueError(f"Nhạc cụ không hợp lệ ở clip {record['id']}: {instrument}")
        audio, sr = sf.read(directory / record["relative_path"], dtype="float32", always_2d=True)
        if sr != SAMPLE_RATE:
            raise ValueError(f"{record['id']}: cần WAV {SAMPLE_RATE} Hz, gặp {sr} Hz. Xử lý lại nguồn ở 32 kHz.")
        audio = audio.mean(axis=1)
        fmin, fmax = f0_search_range(instrument)
        features = contour_features(audio, sr, fmin, fmax)
        record.update({key: features[key] for key in CONTOUR_FIELDS})
        record["rms_db"] = round(float(20 * np.log10(np.sqrt(np.mean(np.square(audio))) + 1e-9)), 2)
        if on_progress:
            on_progress(done, len(todo))

    if not todo:
        return {"directory": str(directory), "updated": 0, "backup_dir": None}
    if _digest(directory / "metadata.json") != before:
        raise ValueError("metadata.json đã thay đổi trong lúc tính đặc trưng; không ghi. Hãy chạy lại.")
    metadata["features_version"] = FEATURES_VERSION
    backup = _save_with_backup(directory, metadata)
    return {"directory": str(directory), "updated": len(todo), "backup_dir": str(backup)}
