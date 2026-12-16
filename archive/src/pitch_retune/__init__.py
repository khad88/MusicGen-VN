"""Chỉnh cao độ sau khi sinh (tách riêng khỏi mô hình).

MusicGen + LoRA chỉ lo âm sắc; cao độ mục tiêu (mô tả bằng nốt / bán cung) được áp lên audio đã sinh bằng
xử lý tín hiệu: PSOLA (Praat) hoặc vocoder WORLD. Mô-đun không dùng bộ điều kiện cao độ của mô hình.

    from pitch_retune import build_target, retune, pitch_accuracy
    target = build_target("glide:Hò4>Xê4", duration=4.0)
    y, report = retune(audio, 32000, target, instrument="dan_bau")
"""

from .notes import PitchTarget, build_target, note_to_midi
from .retune import measure_pitch, pitch_accuracy, retune

__all__ = ["PitchTarget", "build_target", "note_to_midi", "measure_pitch", "pitch_accuracy", "retune"]
