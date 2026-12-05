"""Chỉnh cao độ một file audio đã sinh theo mục tiêu mô tả bằng nốt (PSOLA hoặc WORLD).

Ví dụ:
    python src/retune_audio.py --input outputs/studio/x.wav --instrument dan_bau --target "glide:Hò4>Xê4"
    python src/retune_audio.py --input a.wav --target "melody:C4/1,D4/1,F4/2" --method world --output b.wav
"""

from __future__ import annotations

import argparse
import json
from pathlib import Path

import numpy as np
import soundfile as sf

from pitch_retune import build_target, retune
from pitch_retune.retune import METHODS
from preprocess.instruments import INSTRUMENTS


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--input", required=True, type=Path)
    ap.add_argument("--target", required=True,
                    help="hold:C4 | glide:C4>G4 | vibrato:A4[:cent:Hz] | melody:C4/1,D4/1,F4/2 (nhận cả Hò/Xự/Xang/Xê/Cống)")
    ap.add_argument("--instrument", choices=sorted(INSTRUMENTS), help="dải đo cao độ theo nhạc cụ")
    ap.add_argument("--method", choices=METHODS, default="auto", help="auto: đàn bầu/đàn tranh -> psola, sáo trúc -> transpose")
    ap.add_argument("--output", type=Path, help="mặc định: <input>_retuned_<method>.wav")
    args = ap.parse_args()

    audio, sr = sf.read(args.input, dtype="float32", always_2d=True)
    audio = audio.mean(axis=1)
    target = build_target(args.target, duration=len(audio) / sr)
    y, report = retune(audio, sr, target, instrument=args.instrument, method=args.method)
    out = args.output or args.input.with_name(f"{args.input.stem}_retuned_{args.method}.wav")
    sf.write(out, y, sr)
    report = {"input": str(args.input), "output": str(out), "target": args.target, "method": args.method, **report}
    print(json.dumps(report, indent=1, ensure_ascii=False, default=lambda v: None if np.isnan(v) else v))


if __name__ == "__main__":
    main()
