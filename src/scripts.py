#!/usr/bin/env python3
"""Tách giọng hát và nhạc đệm bằng Demucs đã huấn luyện.

Thử nhanh:
    .venv/bin/python src/tests/scripts.py --check
    .venv/bin/python src/tests/scripts.py --seconds 8 --shifts 0

Mặc định, script dùng audio_0_001.wav ở gốc dự án.
"""

from __future__ import annotations

import argparse
from importlib.metadata import version
import importlib.util
import json
import os
from pathlib import Path
import sys
import time


PROJECT_DIR = Path(__file__).resolve().parents[2]
DEFAULT_INPUT = PROJECT_DIR / "audio_0_001.wav"
DEFAULT_OUTPUT = PROJECT_DIR / "data" / "processed" / "demucs_test"
MODEL_CACHE = PROJECT_DIR / "models_cache"


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Tách WAV thành vocals.wav và instrumental.wav bằng Demucs."
    )
    parser.add_argument(
        "input",
        nargs="?",
        type=Path,
        default=DEFAULT_INPUT,
        help=f"File WAV đầu vào (mặc định: {DEFAULT_INPUT}).",
    )
    parser.add_argument(
        "--output",
        type=Path,
        default=DEFAULT_OUTPUT,
        help=f"Thư mục lưu kết quả (mặc định: {DEFAULT_OUTPUT}).",
    )
    parser.add_argument(
        "--device",
        choices=("cpu", "mps", "cuda"),
        default="cpu",
        help="Thiết bị tính toán; mặc định là CPU.",
    )
    parser.add_argument(
        "--model",
        choices=("htdemucs", "htdemucs_ft", "htdemucs_6s"),
        default="htdemucs",
        help="htdemucs_6s có thêm nhóm guitar và piano, không có nhạc cụ Việt riêng.",
    )
    parser.add_argument(
        "--all-stems",
        action="store_true",
        help="Xuất các nhóm nguồn riêng của mô hình (drums, bass, other, vocals...).",
    )
    parser.add_argument(
        "--shifts",
        type=int,
        default=0,
        help="Số lần dịch thời gian. 0 chạy nhanh để thử; 1 có thể cải thiện chất lượng.",
    )
    parser.add_argument(
        "--threads",
        type=int,
        default=4,
        help="Số luồng CPU.",
    )
    parser.add_argument(
        "--seconds",
        type=float,
        default=None,
        help="Chỉ tách N giây đầu để thử nhanh; mặc định là toàn bộ file.",
    )
    parser.add_argument(
        "--check",
        action="store_true",
        help="Kiểm tra file, thư viện và thiết bị mà không tải mô hình.",
    )
    parser.add_argument(
        "--overwrite",
        action="store_true",
        help="Cho phép ghi đè kết quả đã có.",
    )
    args = parser.parse_args()
    if args.shifts < 0:
        parser.error("--shifts phải >= 0")
    if args.threads < 1:
        parser.error("--threads phải >= 1")
    if args.seconds is not None and args.seconds <= 0:
        parser.error("--seconds phải > 0")
    return args


def main() -> int:
    args = parse_args()
    source = args.input.expanduser().resolve()
    if not source.is_file():
        print(f"Không tìm thấy audio: {source}", file=sys.stderr)
        return 2

    missing = [
        name
        for name in ("demucs", "torch", "torchaudio", "soundfile")
        if importlib.util.find_spec(name) is None
    ]
    if missing:
        print(
            "Thiếu thư viện: "
            + ", ".join(missing)
            + "\nCài bằng: .venv/bin/python -m pip install 'demucs==4.0.1' soundfile",
            file=sys.stderr,
        )
        return 2

    import soundfile as sf
    import torch

    try:
        input_info = sf.info(source)
    except (RuntimeError, OSError) as exc:
        print(f"Không đọc được audio: {exc}", file=sys.stderr)
        return 2
    if input_info.frames <= 0:
        print("File audio không có mẫu âm thanh.", file=sys.stderr)
        return 2

    if args.device == "mps" and not torch.backends.mps.is_available():
        print("PyTorch hiện không dùng được GPU MPS; hãy chọn --device cpu.", file=sys.stderr)
        return 2
    if args.device == "cuda" and not torch.cuda.is_available():
        print("PyTorch hiện không dùng được GPU CUDA; hãy chọn --device cpu.", file=sys.stderr)
        return 2

    duration = min(args.seconds or input_info.duration, input_info.duration)
    print(f"Đầu vào: {source}", flush=True)
    print(
        f"Thời lượng file: {input_info.duration:.2f}s | "
        f"Đoạn sẽ tách: {duration:.2f}s | "
        f"Sample rate: {input_info.samplerate} Hz | "
        f"Kênh: {input_info.channels}",
        flush=True,
    )
    print(
        f"Demucs {version('demucs')} | {args.model} | "
        f"thiết bị {args.device} | {args.threads} luồng",
        flush=True,
    )
    if args.check:
        print("Kiểm tra đạt. Chạy không có --check để tách âm thanh.")
        return 0

    target_dir = args.output.expanduser().resolve() / source.stem
    output_names = ["vocals.wav", "instrumental.wav", "run_info.json"]
    if args.all_stems:
        output_names.extend(["drums.wav", "bass.wav", "other.wav"])
        if args.model == "htdemucs_6s":
            output_names.extend(["guitar.wav", "piano.wav"])
    if not args.overwrite and any((target_dir / name).exists() for name in output_names):
        print(
            f"Đã có kết quả trong {target_dir}. "
            "Thêm --overwrite hoặc đổi --output để chạy lại.",
            file=sys.stderr,
        )
        return 2

    # soundfile đọc được WAV mà không cần ffmpeg hoặc TorchCodec.
    from demucs.apply import apply_model
    from demucs.audio import convert_audio
    from demucs.pretrained import get_model

    MODEL_CACHE.mkdir(parents=True, exist_ok=True)
    os.environ["TORCH_HOME"] = str(MODEL_CACHE)
    torch.set_num_threads(args.threads)
    started = time.perf_counter()

    try:
        print(f"Đang nạp {args.model}; lần đầu sẽ tải trọng số qua Internet...", flush=True)
        model = get_model(args.model)
        model.eval()
        frames_to_read = min(input_info.frames, round(duration * input_info.samplerate))
        audio, sample_rate = sf.read(
            source,
            frames=frames_to_read,
            dtype="float32",
            always_2d=True,
        )
        # soundfile: [time, channel] -> Demucs: [channel, time].
        wave = torch.from_numpy(audio.T.copy())
        wave = convert_audio(
            wave,
            sample_rate,
            model.samplerate,
            model.audio_channels,
        )
        reference = wave.mean(dim=0)
        mean = reference.mean()
        std = reference.std()
        if not torch.isfinite(std) or std.item() < 1e-8:
            print("Đoạn âm thanh quá nhỏ hoặc im lặng để tách.", file=sys.stderr)
            return 2
        normalized = (wave - mean) / std

        print("Đang tách giọng và nhạc đệm...", flush=True)
        with torch.no_grad():
            sources = apply_model(
                model,
                normalized[None],
                device=args.device,
                shifts=args.shifts,
                split=True,
                overlap=0.25,
                progress=True,
                segment=7,
            )[0]
        sources = sources * std + mean
        names = tuple(model.sources)
        vocals = sources[names.index("vocals")]
        instrumental = sum(
            (sources[index] for index, name in enumerate(names) if name != "vocals"),
            torch.zeros_like(vocals),
        )
    except KeyboardInterrupt:
        print("\nĐã dừng quá trình tách.", file=sys.stderr)
        return 130
    except Exception as exc:
        print(
            f"Demucs chưa chạy thành công: {type(exc).__name__}: {exc}\n"
            "Nếu lỗi khi tải trọng số, hãy kiểm tra Internet rồi chạy lại. "
            "Nếu lỗi MPS, thử --device cpu.",
            file=sys.stderr,
        )
        return 1

    target_dir.mkdir(parents=True, exist_ok=True)
    raw_outputs = {
        "vocals.wav": vocals,
        "instrumental.wav": instrumental,
    }
    if args.all_stems:
        raw_outputs.update(
            {f"{name}.wav": sources[index] for index, name in enumerate(names)
             if name != "vocals"}
        )
    for name, tensor in raw_outputs.items():
        # WAV FLOAT giữ biên độ mà Demucs trả về, không ép cắt về PCM 16-bit.
        sf.write(
            target_dir / name,
            tensor.cpu().numpy().T,
            model.samplerate,
            subtype="FLOAT",
        )

    elapsed = time.perf_counter() - started
    metadata = {
        "input_filename": source.name,
        "input_duration_seconds": input_info.duration,
        "processed_duration_seconds": duration,
        "input_sample_rate": input_info.samplerate,
        "input_channels": input_info.channels,
        "model": args.model,
        "demucs_version": version("demucs"),
        "torch_version": version("torch"),
        "device": args.device,
        "shifts": args.shifts,
        "all_stems": args.all_stems,
        "threads": args.threads,
        "elapsed_seconds_including_model_load": round(elapsed, 3),
        "outputs": {},
        "note": (
            "Instrumental là nhạc đệm tổng hợp, có thể chứa nhiều nhạc cụ "
            "hoặc giọng hát còn sót. Stem 'other' cũng có thể chứa nhiều nhạc cụ; "
            "Demucs không tách riêng Đàn Bầu, Đàn Tranh hay Sáo Trúc. "
            "Cần nghe kiểm tra trước khi dùng làm dữ liệu."
        ),
    }
    for name in raw_outputs:
        output_info = sf.info(target_dir / name)
        if output_info.frames <= 0 or abs(output_info.duration - duration) > 0.05:
            print(f"Kết quả {name} có thời lượng không hợp lệ.", file=sys.stderr)
            return 1
        metadata["outputs"][name] = {
            "sample_rate": output_info.samplerate,
            "channels": output_info.channels,
            "duration_seconds": output_info.duration,
            "subtype": output_info.subtype,
        }
    (target_dir / "run_info.json").write_text(
        json.dumps(metadata, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8",
    )
    print(f"\nĐã tách xong trong {elapsed:.1f}s.")
    print(f"Giọng hát: {target_dir / 'vocals.wav'}")
    print(f"Nhạc đệm: {target_dir / 'instrumental.wav'}")
    if args.all_stems:
        print("Các nhóm nguồn: " + ", ".join(name for name in raw_outputs
                                          if name not in ("vocals.wav", "instrumental.wav")))
    print("Hãy nghe đối chiếu hai file với bản gốc để đánh giá chất lượng.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())