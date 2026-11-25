#!/usr/bin/env python3
"""Trình điều phối Pipeline Tiền Xử Lý Dữ Liệu Theo Đề Xuất 1 (Proposal 1).

Thực hiện 4 bước chuẩn hóa dữ liệu âm thanh nhạc cụ dân tộc (mặc định Sáo Trúc):
    Bước 1: Trích xuất âm thanh từ Video/Audio & Chuẩn hóa ITU -16 LUFS (audio_io.py)
    Bước 2: Cắt phân đoạn 4.0s (gối đầu 2.0s) & Lọc tĩnh lặng (segmenter.py)
    Bước 3: Trích xuất F0 qua pYIN, Trọng tâm phổ & Kỹ thuật diễn tấu (feature_extractor.py)
    Bước 4: Sinh Prompt phân cấp song ngữ EN/VI & Xuất Dataset (prompt_builder.py & dataset_writer.py)
"""

from __future__ import annotations

import argparse
import json
import re
from pathlib import Path
import sys
import time
from typing import Any, Dict, List, Tuple

# Cấu hình mã hóa hiển thị an toàn trên console Windows
if hasattr(sys.stdout, "reconfigure"):
    try:
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    except Exception:
        pass
if hasattr(sys.stderr, "reconfigure"):
    try:
        sys.stderr.reconfigure(encoding="utf-8", errors="replace")
    except Exception:
        pass

# Đảm bảo import được package preprocess ở cả chế độ chạy trực tiếp hoặc qua module
CURRENT_DIR = Path(__file__).resolve().parent
PROJECT_DIR = CURRENT_DIR.parent
if str(CURRENT_DIR) not in sys.path:
    sys.path.insert(0, str(CURRENT_DIR))
if str(PROJECT_DIR) not in sys.path:
    sys.path.insert(0, str(PROJECT_DIR))

from preprocess import (
    extract_and_resample_audio,
    normalize_loudness,
    segment_and_filter,
    extract_acoustic_features,
    build_prompts,
    export_dataset,
    save_audio_clip,
    refresh_captions,
    apply_review,
)

# Hồ sơ nhạc cụ (tên, dải tìm F0) lấy từ một nơi duy nhất: preprocess/instruments.py
from preprocess.instruments import INSTRUMENTS, SAMPLE_RATE
from preprocess.pitch_features import CONTOUR_FIELDS
DEFAULT_INSTRUMENT = "sao_truc"
DEFAULT_RAW_DIR = PROJECT_DIR / "data" / "raw" / DEFAULT_INSTRUMENT
DEFAULT_OUTPUT_DIR = PROJECT_DIR / "data" / "processed" / DEFAULT_INSTRUMENT


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Pipeline tiền xử lý nhạc cụ theo Đề Xuất 1; mặc định sáo trúc."
    )
    review_actions = parser.add_mutually_exclusive_group()
    review_actions.add_argument("--refresh-captions", type=Path, metavar="DATASET_DIR",
                                help="Viết lại caption nháp từ metadata đã có, tạo review.csv; không cắt lại WAV.")
    review_actions.add_argument("--apply-review", type=Path, metavar="REVIEW_CSV",
                                help="Áp dụng review.csv: keep xác nhận clip + caption, reject loại đoạn.")
    parser.add_argument("--reviewer", help="Người nghe duyệt; bắt buộc khi dùng --apply-review.")
    parser.add_argument("--id-prefix", help="Tiền tố ID clip riêng cho từng nguồn; chỉ dùng chữ, số, dấu _ hoặc -.")
    parser.add_argument(
        "--instrument", choices=tuple(INSTRUMENTS), default=None,
        help="Nhạc cụ dùng cho tên file, đường dẫn và prompt (mặc định: sao_truc).",
    )
    parser.add_argument(
        "--input",
        type=Path,
        default=None,
        help="File hoặc thư mục đầu vào; mặc định data/raw/<instrument>/.",
    )
    parser.add_argument(
        "--output-dir",
        type=Path,
        default=None,
        help="Thư mục đầu ra; mặc định data/processed/<instrument>/.",
    )
    parser.add_argument(
        "--target-sr",
        type=int,
        default=SAMPLE_RATE,
        help="Tần số lấy mẫu; EnCodec của musicgen-small chạy ở 32000 Hz và bước export chỉ nhận 32000 (mặc định: 32000).",
    )
    parser.add_argument(
        "--segment-duration",
        type=float,
        default=4.0,
        help="Độ dài mỗi phân đoạn âm thanh (mặc định: 4.0 giây).",
    )
    parser.add_argument(
        "--hop-duration",
        type=float,
        default=2.0,
        help="Bước trượt cắt đoạn, tương đương độ gối đầu 50%% (mặc định: 2.0 giây).",
    )
    parser.add_argument(
        "--target-lufs",
        type=float,
        default=-16.0,
        help="Mức âm lượng chuẩn hóa ITU-R BS.1770-4 (mặc định: -16.0 LUFS).",
    )
    parser.add_argument(
        "--min-rms",
        type=float,
        default=0.015,
        help="Ngưỡng năng lượng RMS tối thiểu để loại bỏ phân đoạn im lặng (mặc định: 0.015).",
    )
    parser.add_argument(
        "--min-voiced-ratio",
        type=float,
        default=0.25,
        help="Tỷ lệ khung thời gian có nốt nhạc (voiced frame ratio) tối thiểu (mặc định: 0.25).",
    )
    parser.add_argument(
        "--instrument-en",
        type=str,
        default=None,
        help="Tên nhạc cụ tiếng Anh; mặc định theo --instrument.",
    )
    parser.add_argument(
        "--instrument-vi",
        type=str,
        default=None,
        help="Tên nhạc cụ tiếng Việt; mặc định theo --instrument.",
    )
    parser.add_argument(
        "--split-ratio",
        type=str,
        default="0.8,0.1,0.1",
        help="Tỷ lệ chia tập Train, Val, Test (mặc định: 0.8,0.1,0.1).",
    )
    parser.add_argument(
        "--limit",
        type=int,
        default=None,
        help="Giới hạn số đoạn âm thanh trích xuất (để chạy thử nghiệm nhanh).",
    )
    args = parser.parse_args()
    if args.id_prefix is not None and not re.fullmatch(r"[A-Za-z0-9_-]+", args.id_prefix):
        parser.error("--id-prefix chỉ được chứa chữ, số, dấu _ hoặc -.")
    if args.apply_review and not (args.reviewer or "").strip():
        parser.error("--apply-review cần --reviewer.")
    if args.reviewer and not args.apply_review:
        parser.error("--reviewer chỉ dùng cùng --apply-review.")
    # Nhận diện các tên chuẩn của lệnh cũ để tên file và prompt luôn cùng nhạc cụ.
    aliases = {name.casefold(): key for key, profile in INSTRUMENTS.items()
               for name in (key, profile["en"], profile["vi"])}
    aliases.update({"sao truc": "sao_truc"})
    named_instruments = {aliases[value.strip().casefold()] for value in (args.instrument_en, args.instrument_vi)
                         if value and value.strip().casefold() in aliases}
    if len(named_instruments) > 1 or (args.instrument and named_instruments and args.instrument not in named_instruments):
        parser.error("Tên tiếng Anh/Việt và --instrument phải cùng một nhạc cụ.")
    args.instrument = args.instrument or next(iter(named_instruments), DEFAULT_INSTRUMENT)
    profile = INSTRUMENTS[args.instrument]
    args.instrument_en = args.instrument_en or profile["en"]
    args.instrument_vi = args.instrument_vi or profile["vi"]
    args.input = args.input if args.input is not None else PROJECT_DIR / "data" / "raw" / args.instrument
    args.output_dir = args.output_dir if args.output_dir is not None else PROJECT_DIR / "data" / "processed" / args.instrument
    args.fmin_note, args.fmax_note = profile["fmin"], profile["fmax"]
    return args


def find_input_files(input_path: Path) -> List[Path]:
    """Tìm tất cả các file video/audio hợp lệ từ đường dẫn chỉ định."""
    valid_exts = {".mp4", ".mkv", ".avi", ".mov", ".wav", ".flac", ".mp3", ".m4a", ".webm", ".opus", ".ogg"}
    if input_path.is_file():
        return [input_path]
    elif input_path.is_dir():
        found = [p for p in sorted(input_path.rglob("*")) if p.is_file() and p.suffix.lower() in valid_exts]
        return found
    else:
        # Không quét nguồn của nhạc cụ khác khi người chạy nhập sai đường dẫn.
        return []


def main() -> int:
    args = parse_args()
    if args.refresh_captions or args.apply_review:
        try:
            result = refresh_captions(args.refresh_captions) if args.refresh_captions else apply_review(args.apply_review, args.reviewer)
        except (OSError, ValueError, KeyError) as exc:
            print(f"[Lỗi] {exc}", file=sys.stderr)
            return 1
        print(json.dumps(result, ensure_ascii=False, indent=2))
        return 0
    print("=" * 70)
    print(f"   PIPELINE TIỀN XỬ LÝ {args.instrument_vi.upper()} - ĐỀ XUẤT 1   ")
    print("=" * 70)

    files = find_input_files(args.input)
    if not files:
        print(f"[Lỗi] Không tìm thấy file âm thanh/video nào tại: {args.input}", file=sys.stderr)
        return 1

    print(f"[*] Tìm thấy {len(files)} file đầu vào:")
    for f in files:
        print(f"    - {f.name} ({f.stat().st_size / (1024*1024):.2f} MB)")

    if args.output_dir.exists() and any(args.output_dir.iterdir()):
        print("[Lỗi] Thư mục đầu ra đã có dữ liệu. Dùng thư mục mới, hoặc --refresh-captions để chỉ sửa caption.", file=sys.stderr)
        return 1

    # Chuẩn bị thư mục audio
    audio_out_dir = args.output_dir / "audio"
    audio_out_dir.mkdir(parents=True, exist_ok=True)

    # Phân tích tỷ lệ chia split
    try:
        r_parts = [float(x.strip()) for x in args.split_ratio.split(",")]
        r_sum = sum(r_parts)
        split_ratios: Tuple[float, float, float] = (r_parts[0] / r_sum, r_parts[1] / r_sum, r_parts[2] / r_sum)
    except Exception:
        split_ratios = (0.8, 0.1, 0.1)

    start_total_time = time.perf_counter()
    records: List[Dict[str, Any]] = []
    clip_counter = 0

    for file_idx, file_path in enumerate(files, 1):
        print(f"\n[{file_idx}/{len(files)}] Đang xử lý: {file_path.name}")

        # BƯỚC 1: Trích xuất & chuẩn hóa -16 LUFS (sample rate theo --target-sr)
        print("  -> Bước 1: Trích xuất âm thanh và chuẩn hóa -16 LUFS...")
        t0 = time.perf_counter()
        raw_audio = extract_and_resample_audio(file_path, target_sr=args.target_sr)
        duration_sec = len(raw_audio) / args.target_sr
        print(f"     Thời lượng gốc: {duration_sec:.2f}s ({len(raw_audio)} mẫu)")

        norm_audio = normalize_loudness(raw_audio, target_sr=args.target_sr, target_lufs=args.target_lufs)
        print(f"     Hoàn tất chuẩn hóa trong {time.perf_counter() - t0:.2f}s.")

        # BƯỚC 2: Cắt phân đoạn 4.0s (gối đầu 2.0s) & Lọc tĩnh lặng RMS
        print("  -> Bước 2: Cắt phân đoạn 4.0s (gối đầu 2.0s) & Lọc tĩnh lặng...")
        segments = segment_and_filter(
            norm_audio,
            target_sr=args.target_sr,
            segment_duration=args.segment_duration,
            hop_duration=args.hop_duration,
            min_rms=args.min_rms,
        )
        print(f"     Cắt được {len(segments)} phân đoạn đạt tiêu chuẩn RMS >= {args.min_rms}.")

        # BƯỚC 3 & 4: Trích xuất đặc trưng âm học & Sinh Prompt
        print("  -> Bước 3 & 4: Ước lượng F0 (pYIN), Trọng tâm phổ & Sinh prompt...")
        for seg in segments:
            features = extract_acoustic_features(
                seg.audio,
                target_sr=args.target_sr,
                min_voiced_ratio=args.min_voiced_ratio,
                fmin_note=args.fmin_note,
                fmax_note=args.fmax_note,
                instrument_id=args.instrument,
            )
            if features is None:
                continue

            clip_counter += 1
            clip_id = f"{args.id_prefix or args.instrument}_{clip_counter:04d}"
            clip_name = f"{clip_id}.wav"
            clip_file_path = audio_out_dir / clip_name

            # Lưu file WAV mono 16-bit PCM
            save_audio_clip(clip_file_path, seg.audio, sample_rate=args.target_sr)

            # Sinh prompt mô tả song ngữ
            prompt_en, prompt_vi, note_vi = build_prompts(
                features,
                instrument_en=args.instrument_en,
                instrument_vi=args.instrument_vi,
            )

            record = {
                "id": clip_id,
                "instrument_id": args.instrument,
                "instrument_en": args.instrument_en,
                "instrument_vi": args.instrument_vi,
                "audio_filename": clip_name,
                "relative_path": f"audio/{clip_name}",
                "source_file": file_path.name,
                "start_time_s": seg.start_time_s,
                "end_time_s": seg.end_time_s,
                "duration_s": seg.duration_s,
                "sample_rate": args.target_sr,
                "note_en": features["note_en"],
                "note_vi": note_vi,
                "f0_hz": features["f0_hz"],
                "f0_std": features["f0_std"],
                "voiced_ratio": features["voiced_ratio"],
                "mean_voiced_probability": features["mean_voiced_probability"],
                "f0_p10_hz": features["f0_p10_hz"],
                "f0_p90_hz": features["f0_p90_hz"],
                "pitch_status": features["pitch_status"],
                "spectral_centroid_hz": features["spectral_centroid_hz"],
                "timbre_en": features["timbre_en"],
                "timbre_vi": features["timbre_vi"],
                "timbre_status": features["timbre_status"],
                "technique_en": features["technique_en"],
                "technique_vi": features["technique_vi"],
                "technique_status": features["technique_status"],
                "rms_energy": seg.rms_energy,
                "rms_db": features["rms_db"],
                **{key: features[key] for key in CONTOUR_FIELDS},
                "prompt_en": prompt_en,
                "prompt_vi": prompt_vi,
                "caption_status": "draft",
                "review_status": "pending",
                "review_note": "",
            }
            records.append(record)

            if args.limit and clip_counter >= args.limit:
                print(f"     Đã đạt giới hạn {args.limit} đoạn theo tùy chọn --limit.")
                break

        if args.limit and clip_counter >= args.limit:
            break

    if not records:
        print("[Lỗi] Không có phân đoạn nào hợp lệ sau các bước lọc.", file=sys.stderr)
        return 1

    # BƯỚC 4b: Phân chia tập Train/Val/Test và xuất Metadata JSON & CSV
    json_path, csv_path = export_dataset(
        records=records,
        output_dir=args.output_dir,
        target_sr=args.target_sr,
        segment_duration=args.segment_duration,
        hop_duration=args.hop_duration,
        target_lufs=args.target_lufs,
        split_ratios=split_ratios,
        instrument_name=args.instrument_vi,
    )

    elapsed_all = time.perf_counter() - start_total_time
    train_count = sum(1 for r in records if r["split"] == "train")
    val_count = sum(1 for r in records if r["split"] == "val")
    test_count = sum(1 for r in records if r["split"] == "test")

    print("\n" + "=" * 70)
    print("                      KẾT QUẢ THỰC THI PIPELINE                      ")
    print("=" * 70)
    print(f"- Tổng số đoạn 4 giây hợp lệ: {len(records)} đoạn (~{len(records) * 4 / 60:.2f} phút âm thanh chuẩn)")
    print(f"- Phân chia bộ dữ liệu: Train: {train_count} | Val: {val_count} | Test: {test_count}")
    print(f"- Thư mục audio:        {audio_out_dir}")
    print(f"- File Metadata JSON:   {json_path}")
    print(f"- File Metadata CSV:    {csv_path}")
    print(f"- File nghe duyệt:      {args.output_dir / 'review.csv'}")
    print("- Caption đang là nháp. Trong review.csv: keep = đã nghe và xác nhận clip/caption, reject = loại.")
    print(f"- Tổng thời gian chạy:  {elapsed_all:.2f} giây")

    sample = records[0]
    print("\n[*] Mẫu dữ liệu cặp đôi (Text - Audio Pair) đầu tiên:")
    print(f"    + File:       {sample['audio_filename']} (F0 trung vị ước lượng {sample['f0_hz']} Hz, nốt gần nhất {sample['note_vi']})")
    print(f"    + Centroid:   {sample['spectral_centroid_hz']} Hz (chưa xác minh nhãn âm sắc)")
    print(f"    + Kỹ thuật:   {sample['technique_en'] or 'chưa xác minh'}")
    print(f"    + Prompt EN:  \"{sample['prompt_en']}\"")
    print(f"    + Prompt VI:  \"{sample['prompt_vi']}\"")
    print("=" * 70)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
