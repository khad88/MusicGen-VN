#!/usr/bin/env python3
"""Pipeline Tiền Xử Lý Dữ Liệu Theo Đề Xuất 1 (Proposal 1):
Gán Nhãn Âm Sắc & Phân Đoạn 4 Giây Chuẩn Hóa Cho Nhạc Cụ Dân Tộc (Đàn Bầu).

Quy trình 4 bước:
    1. Trích xuất âm thanh từ Video/Audio, Resample về 24kHz Mono & Chuẩn hóa -16 LUFS (ITU-R BS.1770-4).
    2. Cắt phân đoạn 4 giây (gối đầu 2 giây) & Lọc nhiễu / Tĩnh lặng (VAD & RMS Energy).
    3. Trích xuất đặc trưng âm học: Cao độ cơ bản F0 (thuật toán pYIN) & Trọng tâm phổ (Spectral Centroid).
    4. Sinh văn bản mô tả chuẩn hóa (Structured Prompt: EN & VI) và chia tập train/val/test.
"""

from __future__ import annotations

import argparse
import csv
import json
import os
from pathlib import Path
import subprocess
import sys
import time
from typing import Any, Dict, List, Optional, Tuple

import numpy as np
import pyloudnorm as pyln
import soundfile as sf
import librosa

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

# Cố gắng nạp imageio_ffmpeg để có sẵn ffmpeg binary
try:
    import imageio_ffmpeg
    FFMPEG_EXE = imageio_ffmpeg.get_ffmpeg_exe()
except ImportError:
    FFMPEG_EXE = "ffmpeg"


PROJECT_DIR = Path(__file__).resolve().parents[1]
DEFAULT_RAW_DIR = PROJECT_DIR / "data" / "raw" / "dan_bau"
DEFAULT_OUTPUT_DIR = PROJECT_DIR / "data" / "processed" / "dan_bau"

NOTE_MAPPING_VI = {
    "C": "Đô",
    "C#": "Đô thăng",
    "C♯": "Đô thăng",
    "Db": "Rê giáng",
    "D♭": "Rê giáng",
    "D": "Rê",
    "D#": "Rê thăng",
    "D♯": "Rê thăng",
    "Eb": "Mi giáng",
    "E♭": "Mi giáng",
    "E": "Mi",
    "F": "Fa",
    "F#": "Fa thăng",
    "F♯": "Fa thăng",
    "Gb": "Sol giáng",
    "G♭": "Sol giáng",
    "G": "Sol",
    "G#": "Sol thăng",
    "G♯": "Sol thăng",
    "Ab": "La giáng",
    "A♭": "La giáng",
    "A": "La",
    "A#": "La thăng",
    "A♯": "La thăng",
    "Bb": "Si giáng",
    "B♭": "Si giáng",
    "B": "Si",
}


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


# =========================================================================
# BƯỚC 1: TRÍCH XUẤT ÂM THANH TỪ VIDEO & CHUẨN HÓA TÍN HIỆU SỐ
# =========================================================================
def extract_and_resample_audio(file_path: Path, target_sr: int = 24000) -> np.ndarray:
    """Trích xuất âm thanh từ file video/audio, chuyển về Mono 24kHz dạng float32."""
    cmd = [
        FFMPEG_EXE,
        "-y",
        "-i", str(file_path),
        "-vn",              # Bỏ luồng video
        "-ac", "1",         # Chuyển đổi kênh thành Mono (trung bình cộng kênh trái/phải)
        "-ar", str(target_sr), # Resample về 24kHz
        "-f", "f32le",      # Định dạng Raw PCM 32-bit float
        "-"                 # Đẩy trực tiếp vào stdout pipe
    ]
    try:
        proc = subprocess.Popen(cmd, stdout=subprocess.PIPE, stderr=subprocess.PIPE)
        raw_bytes, stderr = proc.communicate()
        if proc.returncode != 0:
            raise RuntimeError(f"FFmpeg lỗi khi trích xuất: {stderr.decode('utf-8', errors='ignore')}")
        audio = np.frombuffer(raw_bytes, dtype=np.float32)
        return audio
    except Exception as exc:
        # Fallback thử với librosa nếu ffmpeg gặp lỗi
        print(f"[Cảnh báo] Lỗi FFmpeg ({exc}), thử đọc bằng librosa...", file=sys.stderr)
        audio, _ = librosa.load(str(file_path), sr=target_sr, mono=True)
        return audio.astype(np.float32)


def normalize_loudness(audio: np.ndarray, target_sr: int = 24000, target_lufs: float = -16.0) -> np.ndarray:
    """Chuẩn hóa âm lượng theo tiêu chuẩn ITU-R BS.1770-4 (-16 LUFS)."""
    meter = pyln.Meter(target_sr)
    try:
        loudness = meter.integrated_loudness(audio)
        if not np.isfinite(loudness) or loudness < -70.0:
            print("[Cảnh báo] Tín hiệu âm thanh quá nhỏ hoặc im lặng, bỏ qua đo LUFS.")
            return audio
        normalized = pyln.normalize.loudness(audio, loudness, target_lufs)
    except Exception as exc:
        print(f"[Cảnh báo] Không thể chuẩn hóa LUFS: {exc}. Dùng chuẩn hóa biên độ cực đại.")
        peak = np.max(np.abs(audio))
        if peak > 0:
            normalized = audio / peak * 0.95
        else:
            normalized = audio

    # Tránh hiện tượng clipping vượt ngưỡng [-1.0, 1.0]
    peak = np.max(np.abs(normalized))
    if peak > 0.99:
        normalized = normalized / peak * 0.99
    return normalized.astype(np.float32)


# =========================================================================
# BƯỚC 2: CẮT PHÂN ĐOẠN 4 GIÂY & KHỬ NHIỄU / TĨNH LẶNG (VAD / RMS)
# =========================================================================
def segment_and_filter(
    audio: np.ndarray,
    target_sr: int = 24000,
    segment_duration: float = 4.0,
    hop_duration: float = 2.0,
    min_rms: float = 0.015,
) -> List[Tuple[int, int, np.ndarray, float]]:
    """Cắt phân đoạn 4 giây có gối đầu 2 giây, loại bỏ đoạn tĩnh lặng dựa trên RMS."""
    window_samples = int(segment_duration * target_sr)
    hop_samples = int(hop_duration * target_sr)
    total_samples = len(audio)

    valid_segments = []
    start_sample = 0
    seg_idx = 0

    while start_sample + window_samples <= total_samples:
        end_sample = start_sample + window_samples
        seg_audio = audio[start_sample:end_sample]

        # Tính năng lượng RMS của phân đoạn
        rms = float(np.sqrt(np.mean(seg_audio**2)))

        # Kiểm tra ngưỡng năng lượng tối thiểu (khử khoảng lặng ở đầu/cuối và giữa bài)
        if rms >= min_rms:
            valid_segments.append((seg_idx, start_sample, seg_audio, rms))

        start_sample += hop_samples
        seg_idx += 1

    return valid_segments


# =========================================================================
# BƯỚC 3: TRÍCH XUẤT THUỘC TÍNH ÂM HỌC (CAO ĐỘ F0 & ÂM SẮC & KỸ THUẬT)
# =========================================================================
def convert_note_to_vi(note_name: str) -> str:
    """Chuyển đổi tên nốt quốc tế sang hệ thống xướng âm Việt Nam (VD: C4 -> Đô 4, G#4 -> Sol thăng 4)."""
    # note_name thường có dạng: 'C4', 'A#3', 'Gb5'
    pitch_class = ""
    octave = ""
    for char in note_name:
        if char.isdigit():
            octave += char
        else:
            pitch_class += char
    vi_pitch = NOTE_MAPPING_VI.get(pitch_class, pitch_class)
    return f"{vi_pitch} {octave}".strip()


def extract_acoustic_features(
    seg_audio: np.ndarray,
    target_sr: int = 24000,
    min_voiced_ratio: float = 0.25,
) -> Optional[Dict[str, Any]]:
    """Ước lượng F0 (pYIN), Trọng tâm phổ (Spectral Centroid) và Kỹ thuật diễn tấu."""
    # 1. Ước lượng F0 bằng thuật toán pYIN
    # Đàn Bầu có dải cao độ thường gặp từ C2 (~65Hz) đến C6 (~1046Hz)
    f0, voiced_flag, voiced_probs = librosa.pyin(
        seg_audio,
        fmin=librosa.note_to_hz("C2"),
        fmax=librosa.note_to_hz("C6"),
        sr=target_sr,
    )
    voiced_f0 = f0[voiced_flag & ~np.isnan(f0)]
    voiced_ratio = len(voiced_f0) / len(f0) if len(f0) > 0 else 0.0

    # Nếu tỷ lệ khung chứa nốt nhạc quá thấp, loại bỏ đoạn này
    if voiced_ratio < min_voiced_ratio or len(voiced_f0) == 0:
        return None

    median_f0 = float(np.median(voiced_f0))
    std_f0 = float(np.std(voiced_f0))
    note_en = librosa.hz_to_note(median_f0)
    note_vi = convert_note_to_vi(note_en)

    # 2. Phân tích trọng tâm phổ (Spectral Centroid) - Đo độ sáng / ấm của âm sắc
    centroid = librosa.feature.spectral_centroid(y=seg_audio, sr=target_sr)
    mean_centroid = float(np.mean(centroid))

    if mean_centroid < 1500.0:
        timbre_en = "resonant warm"
        timbre_vi = "trầm ấm mộc mạc"
    elif mean_centroid <= 3000.0:
        timbre_en = "mellow resonant"
        timbre_vi = "ngân vang mượt mà"
    else:
        timbre_en = "bright harmonics"
        timbre_vi = "trong trẻo sáng rõ"

    # 3. Phân loại kỹ thuật diễn tấu đặc thù của Đàn Bầu dựa trên độ biến thiên cao độ
    # Đàn bầu dùng cần uốn linh hoạt: độ dao động F0 cao thể hiện kỹ thuật uốn cần rung luyến
    if std_f0 > 25.0:
        technique_en = "slow pitch-bend"
        technique_vi = "uốn cần luyến láy đặc trưng"
    elif std_f0 > 10.0:
        technique_en = "vibrato"
        technique_vi = "rung cần ngân nga"
    else:
        technique_en = "sustained note"
        technique_vi = "ngân dài tự nhiên"

    return {
        "f0_hz": round(median_f0, 2),
        "f0_std": round(std_f0, 2),
        "note_en": note_en,
        "note_vi": note_vi,
        "voiced_ratio": round(voiced_ratio, 3),
        "spectral_centroid": round(mean_centroid, 2),
        "timbre_en": timbre_en,
        "timbre_vi": timbre_vi,
        "technique_en": technique_en,
        "technique_vi": technique_vi,
    }


# =========================================================================
# BƯỚC 4: SINH CÂU MÔ TẢ (PROMPT) VÀ LƯU TRỮ BỘ DỮ LIỆU
# =========================================================================
def build_prompts(
    features: Dict[str, Any],
    instrument_en: str = "Dan Bau",
    instrument_vi: str = "Đàn Bầu",
) -> Tuple[str, str]:
    """Sinh văn bản mô tả cấu trúc theo đúng khung mẫu của Đề Xuất 1."""
    # Khung mẫu tiếng Anh (Proposal 1 chuẩn)
    prompt_en = (
        f"A clean solo recording of {instrument_en}, playing note {features['note_en']} "
        f"({features['f0_hz']:.1f} Hz) with a {features['timbre_en']} timbre and "
        f"{features['technique_en']} technique, traditional Vietnamese music style."
    )
    # Khung mẫu tiếng Việt
    prompt_vi = (
        f"Đoạn độc tấu {instrument_vi} nốt {features['note_vi']} ({features['f0_hz']:.1f} Hz) "
        f"với âm sắc {features['timbre_vi']} và kỹ thuật {features['technique_vi']}, "
        f"phong cách âm nhạc cổ truyền Việt Nam."
    )
    return prompt_en, prompt_vi


def assign_split(index: int, total: int, ratios: Tuple[float, float, float]) -> str:
    """Phân chia mẫu vào tập train, val hoặc test theo tỷ lệ."""
    r_train, r_val, _ = ratios
    pos = index / total
    if pos < r_train:
        return "train"
    elif pos < r_train + r_val:
        return "val"
    else:
        return "test"


def find_input_files(input_path: Path) -> List[Path]:
    """Tìm tất cả các file video/audio hợp lệ trong thư mục hoặc file chỉ định."""
    valid_exts = {".mp4", ".mkv", ".avi", ".mov", ".wav", ".flac", ".mp3", ".m4a"}
    if input_path.is_file():
        return [input_path]
    elif input_path.is_dir():
        found = []
        for p in sorted(input_path.rglob("*")):
            if p.is_file() and p.suffix.lower() in valid_exts:
                found.append(p)
        return found
    else:
        # Nếu đường dẫn không tồn tại, thử tìm ở project_dir/data/raw
        alt_path = PROJECT_DIR / "data" / "raw"
        found = [p for p in alt_path.rglob("*") if p.is_file() and p.suffix.lower() in valid_exts]
        return sorted(found)


def main() -> int:
    args = parse_args()
    print("=" * 70)
    print("   PIPELINE TIỀN XỬ LÝ DỮ LIỆU ĐÀN BẦU - THEO ĐỀ XUẤT 1 (PROPOSAL 1)   ")
    print("=" * 70)

    # 1. Tìm file đầu vào
    files = find_input_files(args.input)
    if not files:
        print(f"[Lỗi] Không tìm thấy file âm thanh/video nào tại: {args.input}", file=sys.stderr)
        return 1

    print(f"[*] Tìm thấy {len(files)} file đầu vào:")
    for f in files:
        print(f"    - {f.name} ({f.stat().st_size / (1024*1024):.2f} MB)")

    # 2. Thiết lập thư mục đầu ra
    audio_out_dir = args.output_dir / "audio"
    audio_out_dir.mkdir(parents=True, exist_ok=True)

    try:
        r_parts = [float(x.strip()) for x in args.split_ratio.split(",")]
        r_sum = sum(r_parts)
        split_ratios = (r_parts[0] / r_sum, r_parts[1] / r_sum, r_parts[2] / r_sum)
    except Exception:
        split_ratios = (0.8, 0.1, 0.1)

    start_total_time = time.perf_counter()
    all_dataset_records: List[Dict[str, Any]] = []
    clip_counter = 0

    for file_idx, file_path in enumerate(files, 1):
        print(f"\n[{file_idx}/{len(files)}] Đang xử lý: {file_path.name}")
        
        # BƯỚC 1: Trích xuất & Chuẩn hóa 24kHz -16 LUFS
        print("  -> Bước 1: Trích xuất âm thanh, Resample về 24kHz Mono...")
        t0 = time.perf_counter()
        raw_audio = extract_and_resample_audio(file_path, target_sr=args.target_sr)
        duration_sec = len(raw_audio) / args.target_sr
        print(f"     Thời lượng gốc: {duration_sec:.2f}s ({len(raw_audio)} mẫu)")

        print("  -> Bước 1b: Chuẩn hóa âm lượng ITU-R BS.1770-4 (-16 LUFS)...")
        norm_audio = normalize_loudness(raw_audio, target_sr=args.target_sr, target_lufs=args.target_lufs)
        print(f"     Hoàn tất chuẩn hóa trong {time.perf_counter() - t0:.2f}s.")

        # BƯỚC 2: Cắt phân đoạn 4 giây (gối đầu 2 giây) & Lọc tĩnh lặng
        print("  -> Bước 2: Cắt phân đoạn 4.0s (gối đầu 2.0s) & Lọc đoạn tĩnh lặng/RMS...")
        valid_segments = segment_and_filter(
            norm_audio,
            target_sr=args.target_sr,
            segment_duration=args.segment_duration,
            hop_duration=args.hop_duration,
            min_rms=args.min_rms,
        )
        print(f"     Cắt được {len(valid_segments)} phân đoạn đạt tiêu chuẩn RMS >= {args.min_rms}.")

        # BƯỚC 3 & 4: Trích xuất F0, Âm sắc, Kỹ thuật và Sinh Prompt
        print("  -> Bước 3 & 4: Ước lượng F0 (pYIN), Trọng tâm phổ & Sinh prompt...")
        for seg_idx, start_sample, seg_audio, rms_val in valid_segments:
            features = extract_acoustic_features(
                seg_audio,
                target_sr=args.target_sr,
                min_voiced_ratio=args.min_voiced_ratio,
            )
            if features is None:
                # Bỏ qua đoạn không phát hiện được nốt hoặc tiếng thở/im lặng
                continue

            clip_counter += 1
            clip_name = f"dan_bau_{clip_counter:04d}.wav"
            clip_file_path = audio_out_dir / clip_name

            # Lưu file WAV 24kHz Mono 16-bit PCM (chuẩn huấn luyện)
            sf.write(str(clip_file_path), seg_audio, args.target_sr, subtype="PCM_16")

            # Sinh prompt mô tả
            prompt_en, prompt_vi = build_prompts(
                features,
                instrument_en=args.instrument_en,
                instrument_vi=args.instrument_vi,
            )

            start_time_sec = start_sample / args.target_sr
            record = {
                "id": f"dan_bau_{clip_counter:04d}",
                "audio_filename": clip_name,
                "relative_path": f"audio/{clip_name}",
                "source_file": file_path.name,
                "start_time_s": round(start_time_sec, 2),
                "end_time_s": round(start_time_sec + args.segment_duration, 2),
                "duration_s": args.segment_duration,
                "sample_rate": args.target_sr,
                "note_en": features["note_en"],
                "note_vi": features["note_vi"],
                "f0_hz": features["f0_hz"],
                "f0_std": features["f0_std"],
                "voiced_ratio": features["voiced_ratio"],
                "spectral_centroid_hz": features["spectral_centroid"],
                "timbre_en": features["timbre_en"],
                "timbre_vi": features["timbre_vi"],
                "technique_en": features["technique_en"],
                "technique_vi": features["technique_vi"],
                "rms_energy": round(rms_val, 4),
                "prompt_en": prompt_en,
                "prompt_vi": prompt_vi,
            }
            all_dataset_records.append(record)

            if args.limit and clip_counter >= args.limit:
                print(f"     Đã đạt giới hạn {args.limit} đoạn theo tùy chọn --limit.")
                break

        if args.limit and clip_counter >= args.limit:
            break

    # Phân chia train/val/test
    total_clips = len(all_dataset_records)
    if total_clips == 0:
        print("[Lỗi] Không có phân đoạn nào hợp lệ sau các bước lọc.", file=sys.stderr)
        return 1

    for idx, rec in enumerate(all_dataset_records):
        rec["split"] = assign_split(idx, total_clips, split_ratios)

    # Xuất metadata.json
    meta_json_path = args.output_dir / "metadata.json"
    with open(meta_json_path, "w", encoding="utf-8") as f:
        json.dump(
            {
                "dataset_name": "MusicGen-VN-DanBau",
                "proposal": "Proposal 1: Timbre Labeling & Standardized 4-Second Segmentation",
                "instrument": "Đàn Bầu",
                "sample_rate": args.target_sr,
                "segment_duration_seconds": args.segment_duration,
                "hop_duration_seconds": args.hop_duration,
                "target_lufs": args.target_lufs,
                "total_valid_segments": total_clips,
                "split_counts": {
                    "train": sum(1 for r in all_dataset_records if r["split"] == "train"),
                    "val": sum(1 for r in all_dataset_records if r["split"] == "val"),
                    "test": sum(1 for r in all_dataset_records if r["split"] == "test"),
                },
                "records": all_dataset_records,
            },
            f,
            ensure_ascii=False,
            indent=2,
        )

    # Xuất metadata.csv
    meta_csv_path = args.output_dir / "metadata.csv"
    with open(meta_csv_path, "w", encoding="utf-8", newline="") as f:
        fieldnames = list(all_dataset_records[0].keys())
        writer = csv.DictWriter(f, fieldnames=fieldnames)
        writer.writeheader()
        writer.writerows(all_dataset_records)

    elapsed_all = time.perf_counter() - start_total_time
    train_count = sum(1 for r in all_dataset_records if r["split"] == "train")
    val_count = sum(1 for r in all_dataset_records if r["split"] == "val")
    test_count = sum(1 for r in all_dataset_records if r["split"] == "test")

    print("\n" + "=" * 70)
    print("                      KẾT QUẢ THỰC THI PIPELINE                      ")
    print("=" * 70)
    print(f"- Tổng số đoạn 4 giây hợp lệ: {total_clips} đoạn (~{total_clips * 4 / 60:.2f} phút âm thanh chuẩn)")
    print(f"- Phân chia bộ dữ liệu: Train: {train_count} | Val: {val_count} | Test: {test_count}")
    print(f"- Thư mục audio:        {audio_out_dir}")
    print(f"- File Metadata JSON:   {meta_json_path}")
    print(f"- File Metadata CSV:    {meta_csv_path}")
    print(f"- Tổng thời gian chạy:  {elapsed_all:.2f} giây")

    # In mẫu một bản ghi đầu tiên
    if all_dataset_records:
        sample = all_dataset_records[0]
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
