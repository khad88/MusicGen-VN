#!/usr/bin/env python3
"""Pipeline suy luận sinh âm thanh nhạc cụ dân tộc Việt Nam với Checkpoint LoRA (MusicGen-VN).

Nhiệm vụ Tuần 4 (03/11 – 09/11):
- Nạp trọng số LoRA Adapter từ checkpoints/musicgen_vn_lora/
- Tích hợp Classifier-Free Guidance (CFG gamma = 3.5), Top-p = 0.92, Temperature = 0.85.
- Sinh file WAV 4 giây mono 32kHz cho Đàn Bầu, Đàn Tranh, Sáo Trúc.
- Hỗ trợ so sánh trực tiếp với Baseline Zero-shot (--compare-zero-shot).
"""

from __future__ import annotations

import argparse
import json
import os
from pathlib import Path
import sys
import time
from typing import Dict, List, Tuple

import numpy as np
import soundfile as sf
import torch
from transformers import AutoProcessor, MusicgenForConditionalGeneration
from peft import PeftModel, LoraConfig, get_peft_model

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

PROJECT_DIR = Path(__file__).resolve().parents[1]

DEFAULT_PROMPTS = [
    {
        "id": "dan_bau_sample",
        "instrument": "Đàn Bầu",
        "prompt": "Tiếng đàn bầu Việt Nam da diết, nốt uốn cần ngân nga truyền thống, phong cách cổ truyền."
    },
    {
        "id": "dan_tranh_sample",
        "instrument": "Đàn Tranh",
        "prompt": "Tiếng đàn tranh Việt Nam gảy thánh thót, vuốt dây trong trẻo, giai điệu ngũ cung mượt mà."
    },
    {
        "id": "sao_truc_sample",
        "instrument": "Sáo Trúc",
        "prompt": "Tiếng sáo trúc Việt Nam thổi giai điệu quê hương mộc mạc, ngân vang tiếng xì hơi tự nhiên."
    }
]


def load_model_with_lora(
    model_id: str,
    checkpoint_dir: Path,
    device: torch.device,
    pt_file: Path | None = None
) -> Tuple[MusicgenForConditionalGeneration, AutoProcessor]:
    """Khởi tạo mô hình MusicGen-Small và nạp trọng số LoRA Adapter."""
    print(f"[*] Đang tải mô hình nền tảng {model_id}...")
    processor = AutoProcessor.from_pretrained(model_id)
    model = MusicgenForConditionalGeneration.from_pretrained(
        model_id,
        torch_dtype=torch.float16 if device.type == "cuda" else torch.float32
    )

    if (checkpoint_dir / "adapter_config.json").exists():
        print(f"[*] Nạp LoRA Adapter từ thư mục PEFT: {checkpoint_dir}")
        model.decoder = PeftModel.from_pretrained(model.decoder, checkpoint_dir)
    elif pt_file and pt_file.exists():
        print(f"[*] Nạp LoRA Adapter từ file state_dict: {pt_file}")
        lora_config = LoraConfig(
            r=16,
            lora_alpha=32,
            target_modules=["q_proj", "v_proj", "k_proj"],
            lora_dropout=0.05,
            bias="none",
        )
        model.decoder = get_peft_model(model.decoder, lora_config)
        state_dict = torch.load(pt_file, map_location="cpu")
        model.decoder.load_state_dict(state_dict, strict=False)
    else:
        print("[!] Không tìm thấy checkpoint LoRA đã huấn luyện. Khởi tạo cấu hình LoRA mặc định (Zero-shot test)...")
        lora_config = LoraConfig(
            r=16,
            lora_alpha=32,
            target_modules=["q_proj", "v_proj", "k_proj"],
            lora_dropout=0.05,
            bias="none",
        )
        model.decoder = get_peft_model(model.decoder, lora_config)

    model.to(device)
    model.eval()
    return model, processor


def generate_audio(
    model: MusicgenForConditionalGeneration,
    processor: AutoProcessor,
    prompt: str,
    device: torch.device,
    duration_s: float = 4.0,
    guidance_scale: float = 3.5,
    temperature: float = 0.85,
    top_p: float = 0.92,
) -> Tuple[np.ndarray, int]:
    """Sinh âm thanh 4 giây từ văn bản mô tả."""
    sr = model.config.audio_encoder.sampling_rate
    max_tokens = int(duration_s * 50) # 50 Hz frame rate

    inputs = processor(text=[prompt], padding=True, return_tensors="pt").to(device)

    with torch.no_grad():
        audio_values = model.generate(
            **inputs,
            max_new_tokens=max_tokens,
            do_sample=True,
            guidance_scale=guidance_scale,
            temperature=temperature,
            top_p=top_p
        )

    audio_data = audio_values[0, 0].cpu().float().numpy()
    return audio_data, sr


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--checkpoint-dir", type=Path, default=PROJECT_DIR / "checkpoints" / "musicgen_vn_lora",
                        help="Thư mục chứa adapter_model.safetensors hoặc musicgen_vn_lora.pt.")
    parser.add_argument("--output-dir", type=Path, default=PROJECT_DIR / "outputs" / "lora_inference",
                        help="Thư mục lưu file WAV sinh ra.")
    parser.add_argument("--prompt", type=str, default=None, help="Câu lệnh tùy chỉnh.")
    parser.add_argument("--prompts-file", type=Path, default=None, help="File JSON chứa danh sách câu lệnh mẫu.")
    parser.add_argument("--guidance-scale", type=float, default=3.5, help="Hệ số Classifier-Free Guidance (mặc định: 3.5).")
    parser.add_argument("--temperature", type=float, default=0.85, help="Nhiệt độ lấy mẫu (mặc định: 0.85).")
    parser.add_argument("--top-p", type=float, default=0.92, help="Top-p Nucleus Sampling (mặc định: 0.92).")
    parser.add_argument("--duration", type=float, default=4.0, help="Thời lượng âm thanh (giây, mặc định: 4.0).")
    parser.add_argument("--compare-zero-shot", action="store_true", help="Sinh thêm mẫu từ mô hình gốc Base để so sánh đối chuẩn.")
    args = parser.parse_args(argv)

    device = torch.device("cuda" if torch.cuda.is_available() else "cpu")
    print(f"[*] Sử dụng thiết bị: {device}")

    args.output_dir.mkdir(parents=True, exist_ok=True)
    pt_file = args.checkpoint_dir / "musicgen_vn_lora.pt"
    model, processor = load_model_with_lora(
        model_id="facebook/musicgen-small",
        checkpoint_dir=args.checkpoint_dir,
        device=device,
        pt_file=pt_file
    )

    if args.prompt:
        prompts_to_run = [{"id": "custom_sample", "instrument": "Tùy biến", "prompt": args.prompt}]
    elif args.prompts_file and args.prompts_file.exists():
        with open(args.prompts_file, "r", encoding="utf-8") as f:
            prompts_to_run = json.load(f)
    else:
        prompts_to_run = DEFAULT_PROMPTS

    print("\n" + "=" * 70)
    print("        TIẾN TRÌNH SUY LUẬN SINH ÂM THANH (MUSICGEN-VN LORA)         ")
    print("=" * 70)

    for idx, item in enumerate(prompts_to_run, start=1):
        tag = item.get("id", f"sample_{idx}")
        inst = item.get("instrument", "Nhạc cụ")
        prompt_text = item["prompt"]

        print(f"\n[{idx}/{len(prompts_to_run)}] Nhạc cụ: {inst} | Tag: {tag}")
        print(f"    Prompt: \"{prompt_text}\"")

        # 1. Sinh âm thanh với LoRA Adapter
        t0 = time.time()
        audio, sr = generate_audio(
            model=model,
            processor=processor,
            prompt=prompt_text,
            device=device,
            duration_s=args.duration,
            guidance_scale=args.guidance_scale,
            temperature=args.temperature,
            top_p=args.top_p
        )
        elapsed = time.time() - t0
        rtf = elapsed / args.duration

        out_path = args.output_dir / f"{tag}_lora.wav"
        sf.write(out_path, audio, sr)
        print(f"    -> [LoRA] Đã xuất: {out_path} ({elapsed:.2f}s | RTF: {rtf:.2f})")

        # 2. Sinh âm thanh Baseline Zero-shot để so sánh (nếu được yêu cầu)
        if args.compare_zero_shot and hasattr(model.decoder, "disable_adapter_layers"):
            with model.decoder.disable_adapter_layers():
                t0_base = time.time()
                audio_base, _ = generate_audio(
                    model=model,
                    processor=processor,
                    prompt=prompt_text,
                    device=device,
                    duration_s=args.duration,
                    guidance_scale=args.guidance_scale,
                    temperature=args.temperature,
                    top_p=args.top_p
                )
                base_elapsed = time.time() - t0_base
                base_out_path = args.output_dir / f"{tag}_base_zeroshot.wav"
                sf.write(base_out_path, audio_base, sr)
                print(f"    -> [Base] Đã xuất: {base_out_path} ({base_elapsed:.2f}s | Đối chuẩn)")

    print("\n" + "=" * 70)
    print(f"[*] Hoàn tất suy luận. Các file WAV được lưu tại: {args.output_dir}")
    print("=" * 70)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
