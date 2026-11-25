"""Bước 4b: Lưu trữ dữ liệu chuẩn hóa và xuất Metadata.

- Ghi WAV mono PCM16 theo sample rate được truyền vào.
- Phân chia tập Train / Val / Test (tuân thủ nguyên tắc chống rò rỉ phòng thu - Piece-Wise Invariant).
- Xuất metadata.json, metadata.csv và review.csv để nghe duyệt.
"""

from __future__ import annotations

import csv
from collections import Counter
import io
import json
import os
from pathlib import Path
import tempfile
from typing import Any, Dict, List, Tuple

import soundfile as sf


REVIEW_FIELDS = ["id", "relative_path", "decision", "prompt_en", "prompt_vi", "review_note",
                 "source_file", "start_time_s", "end_time_s", "note_en", "note_vi", "f0_hz",
                 "f0_std", "voiced_ratio", "spectral_centroid_hz"]


def review_rows(records: List[Dict[str, Any]]) -> List[Dict[str, str]]:
    decisions = {"pending": "pending", "approved": "keep", "rejected": "reject"}
    rows = []
    for record in records:
        row = {key: str(record[key]) if record.get(key) is not None else "" for key in REVIEW_FIELDS}
        row["decision"] = decisions[record.get("review_status", "pending")]
        rows.append(row)
    return rows


def _csv_text(rows: List[Dict[str, Any]], fields: List[str]) -> str:
    stream = io.StringIO(newline="")
    writer = csv.DictWriter(stream, fieldnames=fields, extrasaction="ignore")
    writer.writeheader()
    writer.writerows(rows)
    return stream.getvalue()


def render_metadata_files(metadata: Dict[str, Any]) -> Dict[str, str]:
    records = metadata["records"]
    # metadata.csv chỉ giữ cột vô hướng; trường dạng danh sách (vd. f0_contour_hz, 200 giá trị) chỉ có trong JSON.
    fields = list(dict.fromkeys(key for record in records for key, value in record.items()
                                if not isinstance(value, (list, dict))))
    return {
        "metadata.json": json.dumps(metadata, ensure_ascii=False, indent=2, allow_nan=False) + "\n",
        "metadata.csv": _csv_text(records, fields),
        "review.csv": "\ufeff" + _csv_text(review_rows(records), REVIEW_FIELDS),
    }


def atomic_write(path: Path, text: str) -> None:
    with tempfile.NamedTemporaryFile(mode="w", encoding="utf-8", dir=path.parent,
                                     newline="", delete=False) as stream:
        temporary = Path(stream.name)
        stream.write(text)
    try:
        os.replace(temporary, path)
    finally:
        temporary.unlink(missing_ok=True)


def update_review_summary(metadata: Dict[str, Any]) -> None:
    records = metadata["records"]
    metadata["review_counts"] = dict(Counter(r.get("review_status", "pending") for r in records))
    metadata["caption_status_counts"] = dict(Counter(r.get("caption_status", "draft") for r in records))
    metadata["training_ready_segments"] = sum(r.get("review_status") == "approved" and r.get("caption_status") == "reviewed" for r in records)


def assign_splits(
    records: List[Dict[str, Any]],
    ratios: Tuple[float, float, float] = (0.8, 0.1, 0.1),
) -> None:
    """Gán nhãn tập (train / val / test) cho từng bản ghi.
    
    Nếu có nhiều file gốc, phân chia theo file. Một nguồn không được chia các
    cửa sổ gối đầu sang nhiều tập; ưu tiên train, hoặc val/test nếu train có tỷ lệ 0.
    """
    total = len(records)
    if total == 0:
        return

    r_train, r_val, _ = ratios
    source_files = list(dict.fromkeys(r["source_file"] for r in records))

    if len(source_files) > 1:
        # Phân chia cấp độ File (Chống rò rỉ)
        n_files = len(source_files)
        file_to_split: Dict[str, str] = {}
        for idx, sfile in enumerate(source_files):
            pos = idx / n_files
            if pos < r_train:
                file_to_split[sfile] = "train"
            elif pos < r_train + r_val:
                file_to_split[sfile] = "val"
            else:
                file_to_split[sfile] = "test"
        for r in records:
            r["split"] = file_to_split[r["source_file"]]
    else:
        selected_split = "train" if r_train > 0 else "val" if r_val > 0 else "test"
        for record in records:
            record["split"] = selected_split


def export_dataset(
    records: List[Dict[str, Any]],
    output_dir: Path,
    target_sr: int = 32000,
    segment_duration: float = 4.0,
    hop_duration: float = 2.0,
    target_lufs: float = -16.0,
    split_ratios: Tuple[float, float, float] = (0.8, 0.1, 0.1),
    instrument_name: str = "Sáo trúc",
) -> Tuple[Path, Path]:
    """Phân chia split và xuất file metadata.json + metadata.csv.
    
    Args:
        records: Danh sách bản ghi metadata.
        output_dir: Thư mục gốc lưu trữ dữ liệu đã xử lý.
        target_sr: Tần số lấy mẫu (Hz).
        segment_duration: Độ dài phân đoạn (s).
        hop_duration: Độ trượt phân đoạn (s).
        target_lufs: Mức âm lượng chuẩn hóa (LUFS).
        split_ratios: Tỷ lệ phân chia (train, val, test).
        instrument_name: Tên nhạc cụ.
        
    Returns:
        Tuple chứa: (đường_dẫn_json, đường_dẫn_csv).
    """
    output_dir.mkdir(parents=True, exist_ok=True)
    assign_splits(records, split_ratios)

    metadata = {
        "dataset_name": f"MusicGen-VN-{instrument_name}",
        "proposal": "Proposal 1: Timbre Labeling & Standardized 4-Second Segmentation",
        "instrument": instrument_name,
        "sample_rate": target_sr,
        "segment_duration_seconds": segment_duration,
        "hop_duration_seconds": hop_duration,
        "target_lufs": target_lufs,
        "caption_schema_version": 2,
        "total_valid_segments": len(records),
        "split_counts": {
            "train": sum(1 for r in records if r.get("split") == "train"),
            "val": sum(1 for r in records if r.get("split") == "val"),
            "test": sum(1 for r in records if r.get("split") == "test"),
        },
        "records": records,
    }
    update_review_summary(metadata)
    for filename, text in render_metadata_files(metadata).items():
        atomic_write(output_dir / filename, text)
    return output_dir / "metadata.json", output_dir / "metadata.csv"


def save_audio_clip(
    file_path: Path,
    audio_data: Any,
    sample_rate: int = 32000,
) -> None:
    """Lưu phân đoạn âm thanh dưới định dạng WAV 16-bit PCM tiêu chuẩn."""
    file_path.parent.mkdir(parents=True, exist_ok=True)
    sf.write(str(file_path), audio_data, sample_rate, subtype="PCM_16")
