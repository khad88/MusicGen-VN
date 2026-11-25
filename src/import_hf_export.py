#!/usr/bin/env python3
"""Dựng lại thư mục nguồn (data/processed/<nhạc cụ>/<video_id>/) từ một bản export AudioFolder.

Dùng khi máy hiện tại không có thư mục processed gốc nhưng có bản export đã upload lên HF:
các clip trong export đều đã approved + caption reviewed, nên dựng lại giữ nguyên kết quả nghe duyệt
mà không phải tải lại YouTube và duyệt lại từ đầu. Clip đã bị reject không có trong export.

- Không ghi đè: nguồn đã có thư mục processed thì bỏ qua (báo lại).
- Mỗi bản ghi đánh dấu review_method = "imported_from_export" và import_source để truy vết.

Ví dụ:
    .venv/bin/python src/import_hf_export.py --export data/hf_snapshot/<thư mục> --data-dir data
"""

from __future__ import annotations

import argparse
from collections import defaultdict
from datetime import datetime, timezone
import json
from pathlib import Path
import re
import shutil
import sys

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
sys.path.insert(0, str(Path(__file__).resolve().parent))

import soundfile as sf  # noqa: E402

from preprocess.dataset_writer import atomic_write, render_metadata_files, update_review_summary  # noqa: E402
from preprocess.instruments import INSTRUMENTS, SAMPLE_RATE  # noqa: E402

LEGACY_FIELDS = ("f0_hz", "note_en", "pitch_status", "voiced_ratio", "spectral_centroid_hz")
SPLIT_NAMES = {"train": "train", "validation": "val", "test": "test"}


def import_export(export_dir: Path, data_dir: Path, label: str | None = None) -> dict:
    export_dir, processed = export_dir.resolve(), (data_dir / "processed").resolve()
    label = label or export_dir.name
    by_source: dict[tuple[str, str], list[dict]] = defaultdict(list)
    for folder, split in SPLIT_NAMES.items():
        meta = export_dir / folder / "metadata.jsonl"
        if not meta.is_file():
            continue
        for line in meta.read_text(encoding="utf-8").splitlines():
            if line.strip():
                row = json.loads(line)
                row["_split"], row["_folder"] = split, folder
                by_source[(row["instrument"], row["source_id"])].append(row)
    if not by_source:
        raise ValueError(f"Không tìm thấy metadata.jsonl trong {export_dir}")

    imported, skipped = [], []
    now = datetime.now(timezone.utc).isoformat()
    for (instrument, source), rows in sorted(by_source.items()):
        if instrument not in INSTRUMENTS or not re.fullmatch(r"[A-Za-z0-9_-]+", source):
            raise ValueError(f"Nhạc cụ hoặc source_id không hợp lệ: {instrument}/{source}")
        target = processed / instrument / source
        if target.exists():
            skipped.append({"source": source, "instrument": instrument, "reason": "đã có thư mục processed", "clips": len(rows)})
            continue
        profile = INSTRUMENTS[instrument]
        staging = target.with_name(f".{source}.importing")
        if staging.exists():
            shutil.rmtree(staging)
        (staging / "audio").mkdir(parents=True)
        records = []
        try:
            for row in sorted(rows, key=lambda r: r["start_time_s"]):
                clip_id = row["id"]
                if not re.fullmatch(r"[A-Za-z0-9_-]+", clip_id) or row["file_name"] != f"audio/{clip_id}.wav":
                    raise ValueError(f"ID hoặc file_name không hợp lệ: {clip_id}")
                audio = (export_dir / row["_folder"] / row["file_name"]).resolve()
                if not audio.is_relative_to(export_dir) or not audio.is_file():
                    raise ValueError(f"Thiếu WAV: {audio}")
                info = sf.info(audio)
                if (info.samplerate, info.channels, info.frames) != (SAMPLE_RATE, 1, 4 * SAMPLE_RATE):
                    raise ValueError(f"{clip_id}: cần WAV mono 32 kHz, 4 giây")
                shutil.copyfile(audio, staging / "audio" / f"{clip_id}.wav")
                records.append({
                    "id": clip_id, "instrument_id": instrument,
                    "instrument_en": profile["en"], "instrument_vi": profile["vi"],
                    "audio_filename": f"{clip_id}.wav", "relative_path": f"audio/{clip_id}.wav",
                    "source_file": source, "start_time_s": row["start_time_s"], "end_time_s": row["end_time_s"],
                    "duration_s": row.get("duration_s", 4.0), "sample_rate": SAMPLE_RATE,
                    **{key: row.get(key) for key in LEGACY_FIELDS},
                    "timbre_status": "not_inferred", "technique_status": "not_inferred",
                    "prompt_en": row["text"], "prompt_vi": row["text_vi"],
                    "caption_status": "reviewed", "review_status": "approved", "review_note": "",
                    "review_method": "imported_from_export", "import_source": label, "imported_at": now,
                    "split": row["_split"],
                })
            metadata = {
                "dataset_name": f"MusicGen-VN-{profile['vi']}", "instrument": profile["vi"],
                "sample_rate": SAMPLE_RATE, "segment_duration_seconds": 4.0, "hop_duration_seconds": 2.0,
                "caption_schema_version": 2, "imported_from": label, "imported_at": now,
                "total_valid_segments": len(records), "records": records,
            }
            update_review_summary(metadata)
            for name, text in render_metadata_files(metadata).items():
                atomic_write(staging / name, text)
            target.parent.mkdir(parents=True, exist_ok=True)
            staging.rename(target)
        finally:
            if staging.exists():
                shutil.rmtree(staging)
        imported.append({"source": source, "instrument": instrument, "clips": len(records)})
    return {"imported": imported, "skipped": skipped}


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--export", type=Path, required=True, help="Thư mục export AudioFolder (có train/validation/test).")
    parser.add_argument("--data-dir", type=Path, default=Path(__file__).resolve().parents[1] / "data")
    parser.add_argument("--label", help="Nhãn truy vết, vd. tên repo HF + ngày.")
    args = parser.parse_args()
    try:
        result = import_export(args.export, args.data_dir, args.label)
    except (OSError, ValueError, KeyError) as exc:
        parser.exit(1, f"[Lỗi] {exc}\n")
    print(json.dumps(result, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
