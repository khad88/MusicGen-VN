#!/usr/bin/env python3
"""Duyệt tự động clip pending theo tỉ lệ năng lượng hài âm (preprocess/auto_review.py).

Ví dụ:
    .venv/bin/python src/auto_review.py --input data/processed/dan_bau/<video_id> --min-ratio 0.72
"""

from __future__ import annotations

import argparse
import json
from pathlib import Path
import sys

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
sys.path.insert(0, str(Path(__file__).resolve().parent))

from preprocess.auto_review import DEFAULT_MIN_HARMONIC_RATIO, auto_review  # noqa: E402


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--input", type=Path, nargs="+", required=True)
    parser.add_argument("--min-ratio", type=float, default=DEFAULT_MIN_HARMONIC_RATIO)
    args = parser.parse_args()
    results, failed = [], 0
    for directory in args.input:
        try:
            results.append(auto_review(directory, args.min_ratio))
        except (OSError, ValueError, KeyError) as exc:
            failed += 1
            print(f"[Lỗi] {directory}: {exc}", file=sys.stderr)
    print(json.dumps(results, ensure_ascii=False, indent=2))
    return 1 if failed else 0


if __name__ == "__main__":
    raise SystemExit(main())
