import os
import sys
import json
import time
import argparse

# Tránh lỗi encoding khi in ký tự tiếng Việt trên Windows console
if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")
if hasattr(sys.stderr, "reconfigure"):
    sys.stderr.reconfigure(encoding="utf-8")

import torch
import soundfile as sf
from transformers import AutoProcessor, MusicgenForConditionalGeneration


def load_prompts(prompts_path):
    with open(prompts_path, "r", encoding="utf-8") as f:
        return json.load(f)


def run_zero_shot_baseline(device=None, prompts_path=None, single_prompt=None):
    # Tự động nhận diện GPU hoặc fallback CPU
    if device is None:
        device = "cuda" if torch.cuda.is_available() else "cpu"

    print(f"Using device: {device}")
    if device == "cuda":
        print(f"GPU: {torch.cuda.get_device_name(0)}")

    base_dir = os.path.dirname(os.path.dirname(__file__))
    output_dir = os.path.join(base_dir, "outputs", "baseline_zero_shot")
    os.makedirs(output_dir, exist_ok=True)

    # Nạp prompt từ file cấu hình hoặc prompt lẻ truyền vào
    if single_prompt:
        prompts = [{"id": "custom_sample", "prompt": single_prompt}]
    else:
        if prompts_path is None:
            prompts_path = os.path.join(base_dir, "configs", "prompts.json")
        prompts = load_prompts(prompts_path)

    model_id = "facebook/musicgen-small"
    print(f"Loading {model_id}...")
    
    # Dùng fp16 trên GPU để tiết kiệm VRAM (phù hợp card 2GB)
    try:
        processor = AutoProcessor.from_pretrained(model_id)
        torch_dtype = torch.float16 if device == "cuda" else torch.float32
        model = MusicgenForConditionalGeneration.from_pretrained(
            model_id,
            torch_dtype=torch_dtype
        )
        model.to(device)
    except (torch.cuda.OutOfMemoryError, RuntimeError) as e:
        print(f"CUDA memory error ({e}), switching to CPU...")
        device = "cpu"
        processor = AutoProcessor.from_pretrained(model_id)
        model = MusicgenForConditionalGeneration.from_pretrained(
            model_id,
            torch_dtype=torch_dtype
        ).to("cpu")

    model.eval()

    sampling_rate = model.config.audio_encoder.sampling_rate
    # 200 tokens tương đương ~4 giây âm thanh (ở tần số khung 50Hz)
    max_new_tokens = 200

    for idx, item in enumerate(prompts, start=1):
        tag = item.get("id", f"sample_{idx}")
        prompt_text = item["prompt"]

        print(f"[{idx}/{len(prompts)}] Generating: {tag}")
        print(f"Prompt: {prompt_text}")
        start_time = time.time()

        inputs = processor(
            text=[prompt_text],
            padding=True,
            return_tensors="pt"
        ).to(device)

        try:
            with torch.no_grad():
                audio_values = model.generate(
                    **inputs,
                    max_new_tokens=max_new_tokens,
                    do_sample=True,
                    guidance_scale=3.0
                )
        except torch.cuda.OutOfMemoryError:
            print("CUDA OOM during generation, falling back to CPU...")
            model_cpu = model.to("cpu").to(torch.float32)
            inputs_cpu = processor(text=[prompt_text], padding=True, return_tensors="pt").to("cpu")
            with torch.no_grad():
                audio_values = model_cpu.generate(
                    **inputs_cpu,
                    max_new_tokens=max_new_tokens,
                    do_sample=True,
                    guidance_scale=3.0
                )

        elapsed = time.time() - start_time
        audio_data = audio_values[0, 0].cpu().float().numpy()

        # Xuất file WAV chuẩn
        output_path = os.path.join(output_dir, f"{tag}_baseline.wav")
        sf.write(output_path, audio_data, sampling_rate)
        print(f"Saved: {output_path} ({elapsed:.2f}s)")

    print(f"Done. Outputs saved to {output_dir}")


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--device", choices=["cuda", "cpu"], default=None, help="Device to use")
    parser.add_argument("--prompts", default=None, help="Path to prompts JSON file")
    parser.add_argument("--prompt", default=None, help="Single custom text prompt to test")
    args = parser.parse_args()
    run_zero_shot_baseline(device=args.device, prompts_path=args.prompts, single_prompt=args.prompt)
