"""Chọn clip thật làm mẫu so sánh cho Studio, từ một bản export AudioFolder (mặc định tập test).

Lọc clip rõ tiếng nhạc cụ: đo được cao độ, đủ khung có cao độ, không quá nhỏ, không bị tiếng ù tần số thấp
chiếm năng lượng; ưu tiên mỗi nguồn (người chơi) một clip. Ghi WAV + refs.json vào outputs/studio_refs/.

    .venv/Scripts/python src/gui/make_reference_clips.py --export data/exports/<bản export>
"""
from __future__ import annotations

import argparse
import json
import shutil
from pathlib import Path

import numpy as np
import soundfile as sf

REPO_ROOT = Path(__file__).resolve().parents[2]
OUT_DIR = REPO_ROOT / "outputs" / "studio_refs"
INSTRUMENTS = ("dan_bau", "dan_tranh", "sao_truc")


def low_freq_ratio(y: np.ndarray, sr: int, cutoff: float = 120.0) -> float:
    """Tỉ lệ năng lượng dưới `cutoff` Hz (tiếng ù, gió, rung micro)."""
    spec = np.abs(np.fft.rfft(y * np.hanning(len(y)))) ** 2
    freqs = np.fft.rfftfreq(len(y), 1 / sr)
    total = spec.sum()
    return float(spec[freqs < cutoff].sum() / total) if total > 0 else 1.0


def candidates(split_dir: Path, instrument: str):
    rows = [json.loads(line) for line in (split_dir / "metadata.jsonl").read_text(encoding="utf-8").splitlines() if line.strip()]
    for r in rows:
        if r["instrument"] != instrument or r.get("pitch_status") not in (None, "ok", "estimated"):
            continue
        if (r.get("contour_voiced_ratio") or 0) < 0.7 or r.get("melodic_class") not in ("few_notes", "melodic"):
            continue
        if (r.get("rms_db") if r.get("rms_db") is not None else -99) < -35:
            continue
        path = split_dir / r["file_name"]
        y, sr = sf.read(path, dtype="float32", always_2d=True)
        y = y.mean(axis=1)
        lf = low_freq_ratio(y, sr)
        if lf > 0.2:
            continue
        yield r, path, lf


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--export", required=True, type=Path, help="thư mục export có train/validation/test")
    ap.add_argument("--split", default="test", choices=("train", "validation", "test"))
    ap.add_argument("--per-instrument", type=int, default=5)
    args = ap.parse_args()

    split_dir = args.export / args.split
    if OUT_DIR.exists():
        shutil.rmtree(OUT_DIR)
    OUT_DIR.mkdir(parents=True)
    manifest = {"export": args.export.name, "split": args.split, "clips": {}}
    for inst in INSTRUMENTS:
        pool = sorted(candidates(split_dir, inst), key=lambda c: (-(c[0].get("contour_voiced_ratio") or 0), c[2]))
        chosen, seen = [], set()
        for c in pool:                       # lượt 1: mỗi nguồn một clip; lượt 2: bù cho đủ
            if c[0]["source_id"] not in seen:
                chosen.append(c); seen.add(c[0]["source_id"])
        chosen += [c for c in pool if c not in chosen]
        chosen = chosen[: args.per_instrument]
        manifest["clips"][inst] = []
        for k, (r, path, lf) in enumerate(chosen):
            name = f"{inst}_real_{k}.wav"
            shutil.copyfile(path, OUT_DIR / name)
            manifest["clips"][inst].append({
                "file": name, "id": r["id"], "source_id": r["source_id"], "start_time_s": r.get("start_time_s"),
                "caption": r["captions_en"][1] if r.get("captions_en") else r.get("text"),
                "voiced_ratio": r.get("contour_voiced_ratio"), "median_hz": r.get("contour_median_hz"),
                "low_freq_ratio": round(lf, 3),
            })
        print(f"{inst}: {len(chosen)} clip (từ {len(pool)} clip đạt lọc)")
        for c in manifest["clips"][inst]:
            print(f"   {c['file']}  nguồn {c['source_id']}  t={c['start_time_s']}s  có cao độ {c['voiced_ratio']:.2f}  ù {c['low_freq_ratio']}")
    (OUT_DIR / "refs.json").write_text(json.dumps(manifest, indent=1, ensure_ascii=False), encoding="utf-8")


if __name__ == "__main__":
    main()
