"""Kiểm tra cấu hình LoRA, nguyên tắc Piece-Wise Invariant và quá trình forward/backward."""

import json
from pathlib import Path
import tempfile
import unittest

import torch
from peft import LoraConfig, get_peft_model
from transformers import MusicgenDecoderConfig
from transformers.models.musicgen.modeling_musicgen import MusicgenDecoder, MusicgenForCausalLM


class LoraTrainingTest(unittest.TestCase):
    def test_lora_trainable_parameters_count(self):
        """Kiểm tra số tham số trainable đúng 4.718.592 theo Proposal 2."""
        cfg = MusicgenDecoderConfig()
        dec = MusicgenDecoder(cfg)
        lora_config = LoraConfig(
            r=16,
            lora_alpha=32,
            target_modules=["q_proj", "v_proj", "k_proj"],
            lora_dropout=0.05,
            bias="none",
        )
        peft_dec = get_peft_model(dec, lora_config)
        trainable = sum(p.numel() for p in peft_dec.parameters() if p.requires_grad)
        self.assertEqual(trainable, 4_718_592)

    def test_piece_wise_invariant_splitting(self):
        """Kiểm tra nguyên tắc bất biến không rò rỉ dữ liệu cùng nguồn."""
        records = [
            {"id": f"clip_{i}", "source_id": f"track_{i // 5}", "wav_path": f"dummy_{i}.wav"}
            for i in range(30)
        ]
        unique_sources = sorted(list(set(r["source_id"] for r in records)))
        val_cutoff = max(1, int(len(unique_sources) * 0.2))
        val_sources = set(unique_sources[:val_cutoff])
        train_sources = set(unique_sources[val_cutoff:])

        # Đảm bảo không có source_id nào giao nhau giữa 2 tập
        self.assertEqual(len(val_sources.intersection(train_sources)), 0)

        train_records = [r for r in records if r["source_id"] in train_sources]
        val_records = [r for r in records if r["source_id"] in val_sources]
        self.assertEqual(len(train_records) + len(val_records), len(records))

    def test_causal_lm_forward_loss_and_backward(self):
        """Kiểm tra tính loss đa tầng RVQ và lan truyền ngược gradient trên LoRA."""
        cfg = MusicgenDecoderConfig()
        lm = MusicgenForCausalLM(cfg)
        lora_config = LoraConfig(
            r=16,
            lora_alpha=32,
            target_modules=["q_proj", "v_proj", "k_proj"],
            lora_dropout=0.05,
            bias="none",
        )
        lm = get_peft_model(lm, lora_config)

        bsz = 2
        codebooks = cfg.num_codebooks
        seq_len = 10
        input_ids = torch.randint(0, 2048, (bsz * codebooks, seq_len))
        encoder_hidden_states = torch.randn(bsz, 5, cfg.hidden_size)
        labels = torch.randint(0, 2048, (bsz, seq_len, codebooks))

        out = lm(input_ids=input_ids, encoder_hidden_states=encoder_hidden_states, labels=labels)
        self.assertIsNotNone(out.loss)
        self.assertTrue(torch.isfinite(out.loss))

        out.loss.backward()
        # Đảm bảo các tham số LoRA nhận gradient
        grads = [p.grad for p in lm.parameters() if p.requires_grad]
        self.assertTrue(all(g is not None for g in grads))


if __name__ == "__main__":
    unittest.main()

