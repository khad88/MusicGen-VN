#!/usr/bin/env python3
"""Trình điều phối Pipeline Tiền Xử Lý Dữ Liệu Theo Đề Xuất 1 (Proposal 1).

Thực hiện 4 bước chuẩn hóa dữ liệu âm thanh nhạc cụ dân tộc (Đàn Bầu):
    Bước 1: Trích xuất âm thanh từ Video/Audio & Chuẩn hóa ITU -16 LUFS (audio_io.py)
    Bước 2: Cắt phân đoạn 4.0s (gối đầu 2.0s) & Lọc tĩnh lặng (segmenter.py)
    Bước 3: Trích xuất F0 qua pYIN, Trọng tâm phổ & Kỹ thuật diễn tấu (feature_extractor.py)
    Bước 4: Sinh Prompt phân cấp song ngữ EN/VI & Xuất Dataset (prompt_builder.py & dataset_writer.py)
"""

from __future__ import annotations

import argparse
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
)

DEFAULT_RAW_DIR = PROJECT_DIR / "data" / "raw" / "dan_bau"
DEFAULT_OUTPUT_DIR = PROJECT_DIR / "data" / "processed" / "dan_bau"


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Pipeline tiền xử lý dữ liệu Đàn Bầu theo Đề Xuất 1 (Proposal 1)."
    )
    parser.add_argument(
        "--input",
        type=Path,
        default=DEFAULT_RAW_DIR,
        help=f"Đường dẫn file video/audio hoặc thư mục chứa dữ liệu thô (mặc định: {DEFAULT_RAW_DIR}).",
    )
    parser.add_argument(
        "--output-dir",
        type=Path,
        default=DEFAULT_OUTPUT_DIR,
        help=f"Thư mục lưu trữ dữ liệu sau xử lý (mặc định: {DEFAULT_OUTPUT_DIR}).",
    )
    parser.add_argument(
        "--target-sr",
        type=int,
        default=24000,
        help="Tần số lấy mẫu chuẩn của MusicGen/EnCodec (mặc định: 24000 Hz).",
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
        help="Bước trượt cắt đoạn, tương đương độ gối đầu 50% (mặc định: 2.0 giây).",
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
        default="Dan Bau",
        help="Tên nhạc cụ tiếng Anh (mặc định: 'Dan Bau').",
    )
    parser.add_argument(
        "--instrument-vi",
        type=str,
        default="Đàn Bầu",
        help="Tên nhạc cụ tiếng Việt (mặc định: 'Đàn Bầu').",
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
    return parser.parse_args()


def find_input_files(input_path: Path) -> List[Path]:
    """Tìm tất cả các file video/audio hợp lệ từ đường dẫn chỉ định."""
    valid_exts = {".mp4", ".mkv", ".avi", ".mov", ".wav", ".flac", ".mp3", ".m4a"}
    if input_path.is_file():
        return [input_path]
    elif input_path.is_dir():
        found = [p for p in sorted(input_path.rglob("*")) if p.is_file() and p.suffix.lower() in valid_exts]
        return found
    else:
        alt_path = PROJECT_DIR / "data" / "raw"
        return sorted([p for p in alt_path.rglob("*") if p.is_file() and p.suffix.lower() in valid_exts])


def main() -> int:
    args = parse_args()
    print("=" * 70)
    print("   PIPELINE TIỀN XỬ LÝ DỮ LIỆU ĐÀN BẦU - THEO ĐỀ XUẤT 1 (PROPOSAL 1)   ")
    print("=" * 70)

    files = find_input_files(args.input)
    if not files:
        print(f"[Lỗi] Không tìm thấy file âm thanh/video nào tại: {args.input}", file=sys.stderr)
        return 1

    print(f"[*] Tìm thấy {len(files)} file đầu vào:")
    for f in files:
        print(f"    - {f.name} ({f.stat().st_size / (1024*1024):.2f} MB)")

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

        # BƯỚC 1: Trích xuất & Chuẩn hóa 24kHz -16 LUFS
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
            )
            if features is None:
                continue

            clip_counter += 1
            clip_name = f"dan_bau_{clip_counter:04d}.wav"
            clip_file_path = audio_out_dir / clip_name

            # Lưu file WAV Mono 24kHz 16-bit PCM
            save_audio_clip(clip_file_path, seg.audio, sample_rate=args.target_sr)

            # Sinh prompt mô tả song ngữ
            prompt_en, prompt_vi, note_vi = build_prompts(
                features,
                instrument_en=args.instrument_en,
                instrument_vi=args.instrument_vi,
            )

            record = {
                "id": f"dan_bau_{clip_counter:04d}",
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
                "spectral_centroid_hz": features["spectral_centroid_hz"],
                "timbre_en": features["timbre_en"],
                "timbre_vi": features["timbre_vi"],
                "technique_en": features["technique_en"],
                "technique_vi": features["technique_vi"],
                "rms_energy": seg.rms_energy,
                "prompt_en": prompt_en,
                "prompt_vi": prompt_vi,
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
    print(f"- Tổng thời gian chạy:  {elapsed_all:.2f} giây")

    sample = records[0]
    print("\n[*] Mẫu dữ liệu cặp đôi (Text - Audio Pair) đầu tiên:")
    print(f"    + File:       {sample['audio_filename']} (Nốt {sample['note_en']} / {sample['note_vi']} - {sample['f0_hz']} Hz)")
    print(f"    + Âm sắc:     {sample['timbre_en']} ({sample['spectral_centroid_hz']} Hz)")
    print(f"    + Kỹ thuật:   {sample['technique_en']}")
    print(f"    + Prompt EN:  \"{sample['prompt_en']}\"")
    print(f"    + Prompt VI:  \"{sample['prompt_vi']}\"")
    print("=" * 70)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
