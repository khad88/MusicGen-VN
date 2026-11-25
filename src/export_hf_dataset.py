#!/usr/bin/env python3
"""Xuất các clip đã duyệt thành AudioFolder để tự upload lên Hugging Face.

--input nhận một hoặc nhiều thư mục có metadata.json.
Chỉ xuất approved + reviewed; không truy cập mạng hoặc thay đổi dữ liệu nguồn.
"""

from __future__ import annotations

import argparse
from collections import Counter
import json
import math
from pathlib import Path
import re
import shutil
import tempfile

import soundfile as sf

from preprocess.captions import relative_attributes, relative_cutpoints, training_captions
from preprocess.pitch_features import CONTOUR_FIELDS

# Trường đặc trưng chép từ metadata sang metadata.jsonl khi có (nguồn cũ cần chạy refresh_features.py).
FEATURE_FIELDS = (*CONTOUR_FIELDS, "rms_db", "f0_std", "f0_p10_hz", "f0_p90_hz")
# Mọi trường ngoài bộ bắt buộc mà export có thể ghi; upload_hf_dataset.py chỉ chấp nhận các trường này.
OPTIONAL_EXPORT_FIELDS = frozenset({*FEATURE_FIELDS, "register", "pace", "brightness", "dynamics",
                                    "captions_en", "technique_en", "technique_status"})


def _drop_eval_overlap(selected: list[dict]) -> tuple[list[dict], int]:
    """Val/test chỉ giữ các cửa sổ không chồng nhau trong cùng nguồn (clip gối 50% không thêm thông tin đánh giá)."""
    kept, dropped, last_end = [], 0, {}
    for item in sorted(selected, key=lambda i: (i["split"], i["row"]["source_id"], i["row"]["start_time_s"])):
        row = item["row"]
        if item["split"] in ("validation", "test"):
            key = (item["split"], row["source_id"])
            if row["start_time_s"] < last_end.get(key, float("-inf")) - 1e-6:
                dropped += 1
                continue
            last_end[key] = row["end_time_s"]
        kept.append(item)
    return kept, dropped


def export_audiofolder(inputs: list[Path], output: Path, keep_eval_overlap: bool = False) -> dict:
    output = output.resolve()
    if output.exists():
        raise ValueError(f"Đầu ra đã tồn tại: {output}. Hãy chọn thư mục mới.")
    selected = []
    ids, windows = set(), set()
    source_splits = {}
    skipped = 0
    for directory in inputs:
        directory = directory.resolve()
        if output.is_relative_to(directory) or directory.is_relative_to(output):
            raise ValueError("Thư mục export phải tách khỏi thư mục dữ liệu nguồn.")
        metadata = json.loads((directory / "metadata.json").read_text(encoding="utf-8"))
        for record in metadata["records"]:
            if record.get("review_status") != "approved" or record.get("caption_status") != "reviewed":
                skipped += 1
                continue
            clip_id = record["id"]
            if not re.fullmatch(r"[A-Za-z0-9_-]+", clip_id) or clip_id in ids:
                raise ValueError(f"ID không hợp lệ hoặc bị trùng: {clip_id}")
            ids.add(clip_id)
            audio = (directory / record["relative_path"]).resolve()
            if not audio.is_relative_to(directory) or not audio.is_file() or audio.suffix.lower() != ".wav":
                raise ValueError(f"Đường dẫn WAV không hợp lệ: {clip_id}")
            info = sf.info(audio)
            if (info.samplerate, info.channels, info.frames) != (32000, 1, 128000):
                raise ValueError(f"{clip_id}: cần WAV mono 32 kHz, dài 4 giây; hãy xử lý lại nguồn nếu khác chuẩn.")
            text, text_vi = record["prompt_en"].strip(), record["prompt_vi"].strip()
            if not text or not text_vi:
                raise ValueError(f"Caption EN/VI trống: {clip_id}")
            instrument = record["instrument_id"]
            if instrument not in {"sao_truc", "dan_bau", "dan_tranh"}:
                raise ValueError(f"Nhạc cụ không hợp lệ: {clip_id}")
            source_id = Path(record["source_file"]).stem
            if not source_id:
                raise ValueError(f"Thiếu nguồn: {clip_id}")
            start, end = float(record["start_time_s"]), float(record["end_time_s"])
            if not all(map(math.isfinite, (start, end))) or start < 0 or abs(end - start - 4) > 1 / 32000:
                raise ValueError(f"Mốc thời gian không hợp lệ: {clip_id}")
            window = (source_id, start, end)
            if window in windows:
                raise ValueError(f"Đoạn nguồn bị lặp giữa các bộ dữ liệu: {clip_id}")
            windows.add(window)
            split = record.get("split", "train")
            if split == "unassigned":
                raise ValueError(f"Nguồn {source_id} chưa phân tập. Xác nhận chia tập trước khi export.")
            split = "validation" if split == "val" else split
            if split not in {"train", "validation", "test"}:
                raise ValueError(f"Split không hợp lệ: {clip_id}")
            if source_id in source_splits and source_splits[source_id] != split:
                raise ValueError(f"Nguồn {source_id} đang nằm ở nhiều split; cần chia lại theo bản thu.")
            source_splits[source_id] = split
            row = {
                "file_name": f"audio/{clip_id}.wav", "id": clip_id,
                "text": text, "text_vi": text_vi, "instrument": instrument,
                "source_id": source_id, "start_time_s": start, "end_time_s": end,
                "duration_s": info.duration, "f0_hz": record.get("f0_hz"),
                "note_en": record.get("note_en"), "pitch_status": record.get("pitch_status", "estimated"),
                "voiced_ratio": record.get("voiced_ratio"),
                "spectral_centroid_hz": record.get("spectral_centroid_hz"),
            }
            row.update({key: record[key] for key in FEATURE_FIELDS if record.get(key) is not None})
            if record.get("technique_status") == "reviewed" and record.get("technique_en"):
                row.update(technique_en=record["technique_en"], technique_status="reviewed")
            selected.append({"split": split, "audio": audio, "row": row})
    if not selected:
        raise ValueError("Chưa có mẫu approved + reviewed. Nghe duyệt review.csv rồi chạy --apply-review trước.")

    dropped_overlap = 0
    if not keep_eval_overlap:
        selected, dropped_overlap = _drop_eval_overlap(selected)

    # Âm vực / tốc độ / độ sáng / cường độ là tương đối trong từng nhạc cụ; ngưỡng lấy từ TẬP TRAIN
    # (nhạc cụ không có clip train thì lấy trên toàn bộ clip của nó) rồi áp cho mọi tập.
    rows = [item["row"] for item in selected]
    cuts = relative_cutpoints(item["row"] for item in selected if item["split"] == "train")
    for instrument, fallback in relative_cutpoints(rows).items():
        cuts.setdefault(instrument, fallback)
    for row in rows:
        row.update(relative_attributes(row, cuts))
        row["captions_en"] = training_captions(row, cuts)
    missing_features = sum("f0_contour_hz" not in r for r in rows)
    selected = [(i["split"], i["audio"], i["row"]["file_name"],
                 json.dumps(i["row"], ensure_ascii=False, allow_nan=False)) for i in selected]

    counts = dict(Counter(item[0] for item in selected))
    output.parent.mkdir(parents=True, exist_ok=True)
    staging = Path(tempfile.mkdtemp(prefix=".hf-export-", dir=output.parent))
    try:
        for split, audio, relative, serialized in selected:
            destination = staging / split / relative
            destination.parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(audio, destination)
            with (staging / split / "metadata.jsonl").open("a", encoding="utf-8") as stream:
                stream.write(serialized + "\n")
        cut_lines = "\n".join(
            f"- {instrument}: " + "; ".join(f"`{field}` < {lo} / > {hi}" for field, (lo, hi) in sorted(fields.items()))
            for instrument, fields in sorted(cuts.items())) or "- (chưa có số đo)"
        card = """---
language:
- en
- vi
task_categories:
- text-to-audio
tags:
- audio
- musicgen
- vietnamese-instruments
---

# Vietnamese traditional instruments

Các cặp audio–caption phục vụ nghiên cứu MusicGen với nhạc cụ truyền thống Việt Nam.
WAV mono 32 kHz, dài 4 giây; pipeline dùng bước dịch 2 giây và lọc RMS/pYIN.
Chỉ xuất mẫu được người dùng đánh dấu approved và caption reviewed.

Caption tiếng Anh ở `text`, tiếng Việt ở `text_vi`; `instrument` do người thu thập cung cấp.
Các trường F0, tên nốt gần nhất và centroid là số đo/ước lượng tự động, không phải nhãn cao độ chuẩn.
F0 là trung vị của các khung có cao độ, không có nghĩa cả đoạn chỉ chơi một nốt.
`source_id`, `start_time_s`, `end_time_s` giúp truy vết từng đoạn.
Các đoạn cùng nguồn được giữ trong cùng một split. Một nguồn chưa tạo được bộ đánh giá độc lập.

## Số mẫu trong bản export

"""
        card += "\n".join(f"- {split}: {count}" for split, count in sorted(counts.items())) + "\n"
        card += """
## Cách đọc

```python
from datasets import load_dataset
dataset = load_dataset("vn-traditional-instruments/vietnamese-traditional-instruments")
```

AudioFolder liên kết `file_name` trong metadata.jsonl với WAV và tạo cột `audio`.
Số giây cộng từ các clip có gối đầu không phải thời lượng bản thu độc lập.

## Đường cao độ và thuộc tính (features v3, đều là ước lượng tự động)

- `f0_contour_hz`: 200 giá trị F0 (Hz) cho 4 giây, 50 khung/giây — khớp lưới token EnCodec; 0 = khung vô thanh.
  Đã làm sạch (bỏ đoạn < 60 ms, sửa lỗi nhảy quãng tám cục bộ, lọc trung vị). Dải tìm ở `f0_search_hz`.
- `pitch_range_semitones`, `n_notes_est`, `contour_class` (steady/rising/falling/winding),
  `melodic_class` (single_note/few_notes/melodic), `has_vibrato`, `vibrato_rate_hz`, `vibrato_extent_cents`,
  `onset_rate_hz`, `rms_db`.
- `register`, `pace`, `brightness`, `dynamics`: mức tương đối trong từng nhạc cụ (tam phân vị trên tập train).
- `captions_en`: vài câu mô tả tiếng Anh sinh từ các thuộc tính trên (câu đầu là caption cố định cũ),
  để huấn luyện với caption đa dạng thay vì một câu cho mỗi nhạc cụ.
- Validation/test chỉ giữ các cửa sổ không chồng nhau trong cùng nguồn.

Ngưỡng tam phân vị theo nhạc cụ:

"""
        card += cut_lines + "\n"
        (staging / "README.md").write_text(card, encoding="utf-8")
        if output.exists():
            raise ValueError("Đầu ra vừa được tạo bởi tiến trình khác; dừng để tránh ghi đè.")
        staging.rename(output)
    finally:
        if staging.exists():
            shutil.rmtree(staging)
    return {"output_dir": str(output), "exported": len(selected), "skipped": skipped, "splits": counts,
            "dropped_eval_overlap": dropped_overlap, "missing_features": missing_features}


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--input", type=Path, nargs="+", required=True, help="Các thư mục chứa metadata.json đã duyệt.")
    parser.add_argument("--output-dir", type=Path, required=True, help="Thư mục export mới, chưa tồn tại.")
    parser.add_argument("--keep-eval-overlap", action="store_true",
                        help="Giữ cả các cửa sổ gối đầu trong validation/test (mặc định: bỏ, chỉ giữ cửa sổ không chồng nhau).")
    args = parser.parse_args()
    try:
        result = export_audiofolder(args.input, args.output_dir, keep_eval_overlap=args.keep_eval_overlap)
    except (OSError, ValueError, KeyError, TypeError, sf.LibsndfileError) as exc:
        parser.exit(1, f"[Lỗi] {exc}\n")
    print(json.dumps(result, ensure_ascii=False, indent=2))
    if result["missing_features"]:
        print(f"[!] {result['missing_features']} clip chưa có đường F0 (features v3). "
              "Chạy src/refresh_features.py --all rồi export lại.")
    print("Upload README.md và các thư mục split bên trong đầu ra lên gốc repository dataset.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
