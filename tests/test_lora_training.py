"""Kiểm tra cấu hình LoRA, nguyên tắc Stratified Piece-Wise Invariant và forward/backward."""

import json
from pathlib import Path
import sys
import unittest

import torch
from peft import LoraConfig, get_peft_model
from transformers import MusicgenDecoderConfig
from transformers.models.musicgen.modeling_musicgen import MusicgenDecoder, MusicgenForCausalLM

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from train_lora import split_records_piece_wise_invariant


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

    def test_stratified_piece_wise_invariant_few_sources(self):
        """Kiểm tra phân chia theo khối thời gian liên tục khi chỉ có 1 video mỗi nhạc cụ."""
        records = []
        # Giả lập 2 nhạc cụ, mỗi nhạc cụ có đúng 1 video dài (như tình trạng hiện tại)
        for i in range(100):
            records.append({
                "id": f"dan_bau_{i:04d}",
                "source_id": "video_dan_bau_1",
                "instrument_id": "dan_bau",
            })
        for i in range(100):
            records.append({
                "id": f"dan_tranh_{i:04d}",
                "source_id": "video_dan_tranh_1",
                "instrument_id": "dan_tranh",
            })

        train_recs, val_recs = split_records_piece_wise_invariant(records, val_ratio=0.15)

        # Cả 2 nhạc cụ PHẢI có mặt ở cả Train và Val!
        train_insts = set(r["instrument_id"] for r in train_recs)
        val_insts = set(r["instrument_id"] for r in val_recs)
        self.assertEqual(train_insts, {"dan_bau", "dan_tranh"})
        self.assertEqual(val_insts, {"dan_bau", "dan_tranh"})

        # Đảm bảo tính liên tục (không bị xáo trộn đan xen)
        dan_bau_train_ids = [int(r["id"].split("_")[-1]) for r in train_recs if r["instrument_id"] == "dan_bau"]
        dan_bau_val_ids = [int(r["id"].split("_")[-1]) for r in val_recs if r["instrument_id"] == "dan_bau"]
        self.assertLess(max(dan_bau_train_ids), min(dan_bau_val_ids))

    def test_stratified_piece_wise_invariant_many_sources(self):
        """Kiểm tra phân chia theo source_id khi có nhiều bản thu độc lập."""
        records = [
            {"id": f"clip_{i}", "source_id": f"track_{i // 5}", "instrument_id": "sao_truc"}
            for i in range(30)
        ]
        train_recs, val_recs = split_records_piece_wise_invariant(records, val_ratio=0.2)
        train_srcs = set(r["source_id"] for r in train_recs)
        val_srcs = set(r["source_id"] for r in val_recs)
        self.assertEqual(len(train_srcs.intersection(val_srcs)), 0)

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
        grads = [p.grad for p in lm.parameters() if p.requires_grad]
        self.assertTrue(all(g is not None for g in grads))


if __name__ == "__main__":
    unittest.main()
