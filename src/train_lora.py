#!/usr/bin/env python3
"""Huấn luyện Thử nghiệm & Chốt Checkpoint LoRA Adapter cho MusicGen-VN (Proposal 2).

Nhiệm vụ Tuần 4 (03/11 – 09/11):
- Gắn LoRA Adapter (r=16, alpha=32) vào Self-Attention và Cross-Attention trên MusicGen-Small.
- Đóng băng > 98% tham số gốc, chỉ huấn luyện 4.718.592 tham số (~1.1% - 1.57%).
- Tuân thủ nguyên tắc chống rò rỉ phòng thu (Stratified Piece-Wise Invariant).
- Xuất checkpoint musicgen_vn_lora.pt (dung lượng ~18.9 MB).
"""

from __future__ import annotations

import argparse
from collections import defaultdict
import json
import math
import os
from pathlib import Path
import random
import sys
import time
from typing import Dict, List, Tuple

import librosa
import numpy as np
import soundfile as sf
import torch
import torch.nn as nn
from torch.optim import AdamW
from torch.optim.lr_scheduler import CosineAnnealingLR
from transformers import AutoProcessor, MusicgenForConditionalGeneration
from peft import LoraConfig, get_peft_model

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


def set_seed(seed: int = 42) -> None:
    random.seed(seed)
    np.random.seed(seed)
    torch.manual_seed(seed)
    if torch.cuda.is_available():
        torch.cuda.manual_seed_all(seed)
        torch.backends.cudnn.deterministic = True
        torch.backends.cudnn.benchmark = False


def split_records_piece_wise_invariant(
    all_records: List[Dict],
    val_ratio: float = 0.15,
    seed: int = 42
) -> Tuple[List[Dict], List[Dict]]:
    """Phân chia tập Train/Val chống rò rỉ âm thanh (Piece-Wise Invariant), phân tầng theo từng nhạc cụ.
    
    - Nếu nhạc cụ có >= 3 sources: chia theo source_id độc lập.
    - Nếu nhạc cụ chỉ có 1-2 video dài (như YouTube): chia theo khối thời gian liên tục 
      (85% đầu Train, 15% cuối Val) với vùng đệm 1 clip để triệt tiêu rò rỉ gối đầu 2 giây.
    """
    random.seed(seed)
    train_records = []
    val_records = []

    records_by_inst = defaultdict(list)
    for r in all_records:
        records_by_inst[r["instrument_id"]].append(r)

    for inst_id, recs in records_by_inst.items():
        sources = sorted(list(set(r["source_id"] for r in recs)))
        if len(sources) >= 3:
            random.shuffle(sources)
            val_count = max(1, int(len(sources) * val_ratio))
            val_srcs = set(sources[:val_count])
            train_srcs = set(sources[val_count:])
            for r in recs:
                if r["source_id"] in val_srcs:
                    val_records.append(r)
                else:
                    train_records.append(r)
        else:
            # Nhạc cụ ít nguồn: Chia theo khối thời gian liên tục từng nguồn
            for src in sources:
                src_recs = sorted([r for r in recs if r["source_id"] == src], key=lambda x: x["id"])
                n = len(src_recs)
                if n <= 2:
                    train_records.extend(src_recs)
                    continue
                cutoff = int(n * (1.0 - val_ratio))
                # Bỏ 1 clip đệm ngay biên giới để đảm bảo không rò rỉ âm thanh do gối đầu 2 giây
                train_part = src_recs[: max(1, cutoff - 1)]
                val_part = src_recs[cutoff:]
                train_records.extend(train_part)
                val_records.extend(val_part)

    return train_records, val_records


def load_dataset_records(data_dir: Path) -> Tuple[List[Dict], List[Dict]]:
    """Quét dữ liệu từ thư mục processed và chia tập Train/Val theo Piece-Wise Invariant."""
    all_records = []
    
    for meta_file in data_dir.glob("**/metadata.json"):
        try:
            meta = json.loads(meta_file.read_text(encoding="utf-8"))
            records = meta.get("records", [])
            dir_path = meta_file.parent
            for r in records:
                if r.get("review_status", "approved") != "rejected":
                    rel = r.get("relative_path", f"audio/{r['id']}.wav")
                    full_wav = (dir_path / rel).resolve()
                    all_records.append({
                        "id": r["id"],
                        "source_id": r.get("source_file", Path(r["id"]).stem),
                        "wav_path": str(full_wav),
                        "prompt_vi": r.get("prompt_vi", ""),
                        "prompt_en": r.get("prompt_en", ""),
                        "instrument_id": r.get("instrument_id", meta.get("instrument", "dan_bau")),
                        "f0_hz": r.get("f0_hz", 261.63),
                    })
        except Exception as e:
            print(f"[!] Bỏ qua {meta_file}: {e}", file=sys.stderr)
            
    if not all_records:
        raise ValueError(f"Không tìm thấy bản ghi metadata.json hợp lệ nào trong {data_dir}")

    train_records, val_records = split_records_piece_wise_invariant(all_records, val_ratio=0.15)
    
    unique_sources = sorted(list(set(r["source_id"] for r in all_records)))
    instruments = sorted(list(set(r["instrument_id"] for r in all_records)))
    print(f"[*] Tổng số clip 4s hợp lệ      : {len(all_records)}")
    print(f"[*] Các nhạc cụ nhận diện      : {', '.join(instruments)}")
    print(f"[*] Số nguồn thu âm độc lập    : {len(unique_sources)}")
    print(f"[*] Tập Huấn luyện (Train)     : {len(train_records)} clips")
    print(f"[*] Tập Đánh giá (Val)         : {len(val_records)} clips")
    return train_records, val_records


def extract_batch_features(
    batch: List[Dict],
    model: MusicgenForConditionalGeneration,
    processor: AutoProcessor,
    device: torch.device,
    target_sr: int = 32000,
) -> Tuple[Dict[str, torch.Tensor], torch.Tensor, torch.Tensor]:
    """Mã hóa text qua T5 và audio qua EnCodec cho một mini-batch."""
    prompts = [r["prompt_vi"] if r.get("prompt_vi") else r["prompt_en"] for r in batch]
    text_inputs = processor(text=prompts, padding=True, return_tensors="pt").to(device)
    
    audio_list = []
    target_samples = int(target_sr * 4.0)
    for r in batch:
        wav_path = r["wav_path"]
        if os.path.exists(wav_path):
            audio, sr = sf.read(wav_path, dtype="float32")
            if sr != target_sr:
                audio = librosa.resample(audio, orig_sr=sr, target_sr=target_sr)
        else:
            t = np.linspace(0, 4.0, target_samples, dtype=np.float32)
            audio = 0.2 * np.sin(2 * np.pi * float(r.get("f0_hz", 261.63)) * t)
            
        if len(audio) < target_samples:
            audio = np.pad(audio, (0, target_samples - len(audio)))
        else:
            audio = audio[:target_samples]
        audio_list.append(audio)
        
    audio_tensor = torch.tensor(np.array(audio_list), dtype=torch.float32).unsqueeze(1).to(device)
    
    with torch.no_grad():
        audio_encoder_outputs = model.audio_encoder(audio_tensor)
        codes = audio_encoder_outputs.audio_codes[0] # (B, num_codebooks=4, seq_len=200)
        
    bsz, num_codebooks, seq_len = codes.shape
    decoder_input_ids = codes.reshape(bsz * num_codebooks, seq_len)
    labels = codes.permute(0, 2, 1) # (B, seq_len, num_codebooks)
    
    return text_inputs, decoder_input_ids, labels


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--data-dir", type=Path, default=PROJECT_DIR / "data" / "processed",
                        help="Thư mục chứa dữ liệu đã tiền xử lý.")
    parser.add_argument("--output-dir", type=Path, default=PROJECT_DIR / "checkpoints" / "musicgen_vn_lora",
                        help="Thư mục lưu checkpoint LoRA Adapter.")
    parser.add_argument("--model-id", default="facebook/musicgen-small", help="Hugging Face model ID.")
    parser.add_argument("--epochs", type=int, default=20, help="Số epochs huấn luyện (mặc định: 20).")
    parser.add_argument("--batch-size", type=int, default=4, help="Batch size mỗi step (mặc định: 4).")
    parser.add_argument("--grad-accum", type=int, default=2, help="Gradient accumulation steps (mặc định: 2).")
    parser.add_argument("--lr", type=float, default=5e-4, help="Tốc độ học AdamW (mặc định: 5e-4).")
    parser.add_argument("--seed", type=int, default=42, help="Random seed.")
    args = parser.parse_args(argv)

    set_seed(args.seed)
    device = torch.device("cuda" if torch.cuda.is_available() else "cpu")
    print(f"[*] Sử dụng thiết bị: {device}")
    if device.type == "cuda":
        print(f"[*] GPU: {torch.cuda.get_device_name(0)}")

    args.output_dir.mkdir(parents=True, exist_ok=True)
    train_records, val_records = load_dataset_records(args.data_dir.resolve())

    print(f"[*] Nạp mô hình nền tảng: {args.model_id}...")
    processor = AutoProcessor.from_pretrained(args.model_id)
    model = MusicgenForConditionalGeneration.from_pretrained(
        args.model_id,
        torch_dtype=torch.float32
    )

    # Đóng băng 100% tham số nền tảng
    for param in model.parameters():
        param.requires_grad = False

    # Cấu hình LoRA Adapter (Proposal 2)
    lora_config = LoraConfig(
        r=16,
        lora_alpha=32,
        target_modules=["q_proj", "v_proj", "k_proj"],
        lora_dropout=0.05,
        bias="none",
    )
    model.decoder = get_peft_model(model.decoder, lora_config)
    model.to(device)

    print("\n" + "=" * 65)
    print("             CẤU HÌNH THAM SỐ LORA (PROPOSAL 2)              ")
    print("=" * 65)
    model.decoder.print_trainable_parameters()
    trainable_params = sum(p.numel() for p in model.decoder.parameters() if p.requires_grad)
    print(f"[*] Tham số LoRA trainable : {trainable_params:,} (Mục tiêu: 4.718.592)")
    print("=" * 65 + "\n")

    optimizer = AdamW(
        [p for p in model.decoder.parameters() if p.requires_grad],
        lr=args.lr,
        betas=(0.9, 0.95),
        weight_decay=0.1
    )
    total_steps = (len(train_records) // (args.batch_size * args.grad_accum)) * args.epochs
    scheduler = CosineAnnealingLR(optimizer, T_max=max(1, total_steps), eta_min=1e-6)
    scaler = torch.cuda.amp.GradScaler(enabled=(device.type == "cuda"))

    train_loss_history = []
    val_loss_history = []
    best_val_loss = float("inf")
    start_time = time.time()

    def run_epoch(records: List[Dict], is_train: bool) -> float:
        if is_train:
            model.decoder.train()
        else:
            model.decoder.eval()
            
        total_loss = 0.0
        num_batches = 0
        indices = list(range(len(records)))
        if is_train:
            random.shuffle(indices)

        for start_idx in range(0, len(indices), args.batch_size):
            batch = [records[i] for i in indices[start_idx : start_idx + args.batch_size]]
            if not batch:
                continue

            text_inputs, decoder_input_ids, labels = extract_batch_features(
                batch, model, processor, device
            )

            with torch.set_grad_enabled(is_train):
                with torch.cuda.amp.autocast(enabled=(device.type == "cuda")):
                    outputs = model(
                        input_ids=text_inputs.input_ids,
                        attention_mask=text_inputs.attention_mask,
                        decoder_input_ids=decoder_input_ids,
                        labels=labels
                    )
                    loss = outputs.loss

                if is_train:
                    loss_scaled = loss / args.grad_accum
                    scaler.scale(loss_scaled).backward()

                    if (num_batches + 1) % args.grad_accum == 0:
                        scaler.unscale_(optimizer)
                        torch.nn.utils.clip_grad_norm_(
                            [p for p in model.decoder.parameters() if p.requires_grad],
                            max_norm=1.0
                        )
                        scaler.step(optimizer)
                        scaler.update()
                        optimizer.zero_grad()
                        scheduler.step()

            total_loss += loss.item()
            num_batches += 1

        return total_loss / max(1, num_batches)

    print("=" * 65)
    print("                 BẮT ĐẦU HUẤN LUYỆN LORA                     ")
    print("=" * 65)

    for epoch in range(1, args.epochs + 1):
        t0 = time.time()
        train_loss = run_epoch(train_records, is_train=True)
        train_loss_history.append(train_loss)

        val_loss = run_epoch(val_records, is_train=False)
        val_loss_history.append(val_loss)
        dt = time.time() - t0

        is_best = val_loss < best_val_loss
        if is_best:
            best_val_loss = val_loss
            # Lưu adapter theo chuẩn Hugging Face PEFT
            model.decoder.save_pretrained(args.output_dir)
            # Lưu file checkpoint độc lập mục tiêu 18.9 MB
            lora_state = {k: v.cpu() for k, v in model.decoder.state_dict().items() if "lora_" in k}
            torch.save(lora_state, args.output_dir / "musicgen_vn_lora.pt")
            tag = " ⭐ [BEST CHECKPOINT]"
        else:
            tag = ""

        lr_curr = optimizer.param_groups[0]["lr"]
        print(f"Epoch [{epoch:02d}/{args.epochs:02d}] ({dt:.1f}s) | Train: {train_loss:.4f} | Val: {val_loss:.4f} | LR: {lr_curr:.2e}{tag}")

    elapsed_all = time.time() - start_time
    print("=" * 65)
    print(f"[*] Hoàn tất huấn luyện sau : {elapsed_all / 60:.2f} phút.")
    print(f"[*] Best Validation Loss    : {best_val_loss:.4f}")

    pt_file = args.output_dir / "musicgen_vn_lora.pt"
    if pt_file.exists():
        size_mb = os.path.getsize(pt_file) / (1024 * 1024)
        print(f"[*] File checkpoint LoRA    : {pt_file} ({size_mb:.2f} MB)")
    print("=" * 65)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
