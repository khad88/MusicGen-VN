"""Bước 4b: Lưu trữ dữ liệu chuẩn hóa và xuất Metadata.

- Ghi file âm thanh WAV Mono 24kHz 16-bit PCM (chuẩn huấn luyện MusicGen).
- Phân chia tập Train / Val / Test (tuân thủ nguyên tắc chống rò rỉ phòng thu - Piece-Wise Invariant).
- Xuất file siêu dữ liệu metadata.json và metadata.csv.
"""

from __future__ import annotations

import csv
import json
from pathlib import Path
from typing import Any, Dict, List, Tuple

import soundfile as sf


def assign_splits(
    records: List[Dict[str, Any]],
    ratios: Tuple[float, float, float] = (0.8, 0.1, 0.1),
) -> None:
    """Gán nhãn tập (train / val / test) cho từng bản ghi.
    
    Nếu có nhiều file gốc, áp dụng cơ chế phân chia theo file (Piece-Wise Invariant)
    để chống rò rỉ âm học phòng thu (Data Leakage). Nếu chỉ có 1 file, chia theo trục thời gian.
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
        # 1 file duy nhất: chia theo phân đoạn thời gian tuần tự
        for idx, r in enumerate(records):
            pos = idx / total
            if pos < r_train:
                r["split"] = "train"
            elif pos < r_train + r_val:
                r["split"] = "val"
            else:
                r["split"] = "test"


def export_dataset(
    records: List[Dict[str, Any]],
    output_dir: Path,
    target_sr: int = 24000,
    segment_duration: float = 4.0,
    hop_duration: float = 2.0,
    target_lufs: float = -16.0,
    split_ratios: Tuple[float, float, float] = (0.8, 0.1, 0.1),
    instrument_name: str = "Đàn Bầu",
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

    # 1. Xuất metadata.json
    json_path = output_dir / "metadata.json"
    with open(json_path, "w", encoding="utf-8") as f:
        json.dump(
            {
                "dataset_name": f"MusicGen-VN-{instrument_name}",
                "proposal": "Proposal 1: Timbre Labeling & Standardized 4-Second Segmentation",
                "instrument": instrument_name,
                "sample_rate": target_sr,
                "segment_duration_seconds": segment_duration,
                "hop_duration_seconds": hop_duration,
                "target_lufs": target_lufs,
                "total_valid_segments": len(records),
                "split_counts": {
                    "train": sum(1 for r in records if r.get("split") == "train"),
                    "val": sum(1 for r in records if r.get("split") == "val"),
                    "test": sum(1 for r in records if r.get("split") == "test"),
                },
                "records": records,
            },
            f,
            ensure_ascii=False,
            indent=2,
        )

    # 2. Xuất metadata.csv
    csv_path = output_dir / "metadata.csv"
    if records:
        with open(csv_path, "w", encoding="utf-8", newline="") as f:
            fieldnames = list(records[0].keys())
            writer = csv.DictWriter(f, fieldnames=fieldnames)
            writer.writeheader()
            writer.writerows(records)

    return json_path, csv_path


def save_audio_clip(
    file_path: Path,
    audio_data: Any,
    sample_rate: int = 24000,
) -> None:
    """Lưu phân đoạn âm thanh dưới định dạng WAV 16-bit PCM tiêu chuẩn."""
    file_path.parent.mkdir(parents=True, exist_ok=True)
    sf.write(str(file_path), audio_data, sample_rate, subtype="PCM_16")
