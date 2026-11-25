#!/usr/bin/env python3
"""Thêm đường F0(t) và thuộc tính giai điệu (features v3) vào các nguồn đã xử lý.

Không cắt lại audio; không đổi caption, quyết định nghe duyệt hay split.

Ví dụ:
    .venv/bin/python src/refresh_features.py --input data/processed/dan_bau/9-4a6IHcTv0
    .venv/bin/python src/refresh_features.py --all            # mọi nguồn trong data/processed
"""

from __future__ import annotations

import argparse
import json
from pathlib import Path
import sys

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")

SRC = Path(__file__).resolve().parent
sys.path.insert(0, str(SRC))

from dataset_workflow import discover_datasets  # noqa: E402
from preprocess.features_refresh import refresh_features  # noqa: E402


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    target = parser.add_mutually_exclusive_group(required=True)
    target.add_argument("--input", type=Path, nargs="+", help="Các thư mục chứa metadata.json.")
    target.add_argument("--all", action="store_true", help="Mọi nguồn trong <data-dir>/processed.")
    parser.add_argument("--data-dir", type=Path, default=SRC.parent / "data")
    parser.add_argument("--force", action="store_true", help="Tính lại cả clip đã có features v3.")
    args = parser.parse_args()
    directories = discover_datasets(args.data_dir) if args.all else args.input
    results, failed = [], 0
    for directory in directories:
        print(f"[*] {directory}", flush=True)
        def progress(done, total):
            if done == total or done % 50 == 0:
                print(f"    {done}/{total} clip", flush=True)
        try:
            results.append(refresh_features(Path(directory), force=args.force, on_progress=progress))
        except (OSError, ValueError, KeyError) as exc:
            failed += 1
            print(f"[Lỗi] {directory}: {exc}", file=sys.stderr)
    print(json.dumps(results, ensure_ascii=False, indent=2))
    return 1 if failed else 0


if __name__ == "__main__":
    raise SystemExit(main())
