"""Chia toàn bộ bản thu; đề xuất chỉ đọc, xác nhận mới cập nhật metadata."""
from collections import Counter
from datetime import datetime, timezone
import hashlib
import json
import math
from pathlib import Path
from uuid import uuid4

from preprocess.dataset_writer import atomic_write, render_metadata_files

SPLITS = ("train", "val", "test")
OPTIONS = ("unassigned", *SPLITS)


def snapshot(directories):
    documents, versions, groups = {}, {}, {}
    for directory in sorted(set(Path(p).resolve() for p in directories)):
        raw = (directory / "metadata.json").read_bytes()
        versions[str(directory)] = hashlib.sha256(raw).hexdigest()
        metadata = json.loads(raw)
        documents[directory] = metadata
        for record in metadata["records"]:
            source = Path(record["source_file"]).stem
            if not source:
                raise ValueError("Thiếu mã nguồn bản thu.")
            group = groups.setdefault(source, {"source": source, "clips": 0, "total": 0,
                                               "splits": set(), "instruments": set(), "windows": []})
            split = record.get("split", "train")
            group["splits"].add("val" if split == "validation" else split)
            group["instruments"].add(record.get("instrument_id", "unknown"))
            group["total"] += 1
            approved = record.get("review_status") == "approved" and record.get("caption_status") == "reviewed"
            group["clips"] += int(approved)
            if approved and "start_time_s" in record and "end_time_s" in record:
                group["windows"].append((float(record["start_time_s"]), float(record["end_time_s"])))
    rows = []
    for source, group in sorted(groups.items()):
        group["eval_clips"] = _non_overlapping(group.pop("windows")) if group["clips"] else 0
        splits = group.pop("splits")
        group["split"] = next(iter(splits)) if len(splits) == 1 else "conflict"
        group["instruments"] = ", ".join(sorted(group["instruments"]))
        rows.append(group)
    return rows, versions, documents


def _non_overlapping(windows):
    """Số cửa sổ còn lại khi chỉ giữ các cửa sổ không chồng nhau (đúng như export làm với val/test)."""
    kept, last_end = 0, float("-inf")
    for start, end in sorted(windows):
        if start >= last_end - 1e-6:
            kept, last_end = kept + 1, end
    return kept


def _size(group, split):
    """Số clip một nguồn đóng góp cho tập khi export: train giữ mọi cửa sổ, val/test chỉ cửa sổ không chồng nhau."""
    return group.get("eval_clips", group["clips"]) if split in ("val", "test") else group["clips"]


def load_source_channels(data_dir):
    """{video_id: tên kênh} từ data/raw/source_channels.json và data/raw/<nhạc cụ>/<video>/source.json.

    Cùng kênh thường là cùng người chơi / phòng thu / nhạc cụ: để val/test độc lập thật sự, các video
    cùng kênh nên nằm cùng một tập (giống quy tắc 'một bản thu chỉ ở một tập')."""
    raw = Path(data_dir) / "raw"
    channels = {}
    cache = raw / "source_channels.json"
    if cache.is_file():
        for vid, info in json.loads(cache.read_text(encoding="utf-8")).items():
            if info.get("channel"):
                channels[vid] = info["channel"]
    for path in raw.glob("*/*/source.json"):
        info = json.loads(path.read_text(encoding="utf-8"))
        if info.get("video_id") and info.get("channel"):
            channels.setdefault(info["video_id"], info["channel"])
    return channels


def _units(groups, channels, n_splits):
    """Gom nguồn theo kênh nếu nhạc cụ có đủ kênh (có clip) cho mọi tập cần chia; không thì từng nguồn một."""
    label = {g["source"]: (channels or {}).get(g["source"], g["source"]) for g in groups}
    if len({label[g["source"]] for g in groups if g["clips"]}) < n_splits:
        label = {g["source"]: g["source"] for g in groups}
    units = {}
    for g in groups:
        u = units.setdefault(label[g["source"]], {"source": label[g["source"]], "clips": 0, "eval_clips": 0,
                                                  "splits": set(), "members": []})
        u["clips"] += g["clips"]
        u["eval_clips"] += g.get("eval_clips", g["clips"])
        u["splits"].add(g["split"])
        u["members"].append(g["source"])
    for u in units.values():
        splits = u.pop("splits")
        u["split"] = next(iter(splits)) if len(splits) == 1 else "unassigned"
    return list(units.values())


def propose(groups, ratios=(80, 10, 10), preserve=False, channels=None):
    """Đề xuất tập cho từng nguồn, cân tỷ lệ RIÊNG trong từng nhạc cụ.

    Nếu cân trên toàn bộ dataset, các nguồn lớn (vd. đàn tranh) dồn hết vào train và các nguồn
    nhỏ của một nhạc cụ khác lấp đầy val/test, khiến có nhạc cụ không có dữ liệu đánh giá
    (run2: val/test chỉ có sáo trúc). Mỗi nhạc cụ được chia độc lập; mỗi nguồn vẫn nằm trọn một tập.
    channels ({source: kênh}): nếu nhạc cụ có ≥ số tập cần chia kênh khác nhau, các nguồn cùng kênh
    được gom và luôn nằm cùng một tập; nếu không đủ kênh thì chia theo từng nguồn (xem channel_warnings).
    """
    if len(ratios) != 3 or any(not math.isfinite(v) or v < 0 for v in ratios) or sum(ratios) <= 0:
        raise ValueError("Tỷ lệ cần không âm và có tổng lớn hơn 0.")
    if not sum(g["clips"] for g in groups):
        raise ValueError("Hãy lưu kết quả nghe duyệt trước khi đề xuất chia tập.")
    n_splits = sum(1 for r in ratios if r)
    strata = {}
    for group in groups:
        strata.setdefault(group.get("instruments", ""), []).append(group)
    result = {}
    for key in sorted(strata):
        units = _units(strata[key], channels, n_splits)
        unit_plan = _propose_stratum(units, ratios, preserve)
        for u in units:
            for source in u["members"]:
                result[source] = unit_plan[u["source"]]
    return result


def channel_warnings(groups, assignments=None, channels=None, ratios=(80, 10, 10)):
    """Cảnh báo khi val/test không độc lập về kênh với train (cùng người chơi / phòng thu)."""
    warnings = []
    channels = channels or {}
    n_splits = sum(1 for r in ratios if r)
    for instrument in sorted({g.get("instruments", "") for g in groups if g["clips"]}):
        mine = [g for g in groups if g.get("instruments", "") == instrument and g["clips"]]
        by_channel = {}
        for g in mine:
            split = (assignments or {}).get(g["source"], g["split"])
            by_channel.setdefault(channels.get(g["source"], g["source"]), set()).add(split)
        known = {c for g in mine for c in [channels.get(g["source"])] if c}
        if len(by_channel) < n_splits:
            warnings.append(f"{instrument}: chỉ có {len(by_channel)} kênh ({', '.join(sorted(known)) or 'chưa rõ'}): "
                            "val/test cùng người chơi với train, kết quả đánh giá sẽ lạc quan hơn thực tế.")
            continue
        for channel, splits in sorted(by_channel.items()):
            if len(splits - {"unassigned"}) > 1:
                warnings.append(f"{instrument}: kênh '{channel}' nằm ở nhiều tập ({', '.join(sorted(splits))}).")
    return warnings


EXHAUSTIVE_MAX_UNITS = 12      # 3^12 ≈ 531 nghìn cách chia: vẫn nhanh; nhiều hơn thì gán tham lam


def _propose_stratum(groups, ratios, preserve):
    """Chia các đơn vị (nguồn hoặc kênh) của một nhạc cụ sao cho tỉ lệ SỐ CLIP KHI EXPORT gần ratios nhất.

    Val/test chỉ giữ cửa sổ không chồng nhau (≈ một nửa số clip), nên cân trên số clip đã duyệt sẽ làm val/test
    nhỏ hơn tỉ lệ yêu cầu khoảng 2 lần (bản 28/11: sáo trúc 348/15/25). Dùng _size() cho từng tập."""
    shares = {s: r / sum(ratios) for s, r in zip(SPLITS, ratios)}
    active = [s for s in SPLITS if shares[s] > 0]
    result, fixed, remaining = {}, [], []
    for group in groups:
        if preserve and group["split"] in SPLITS:
            result[group["source"]] = group["split"]
            fixed.append((group, group["split"]))
        elif group["clips"]:
            remaining.append(group)
        else:
            result[group["source"]] = "unassigned"
    remaining.sort(key=lambda g: (-g["clips"], g["source"]))
    if remaining and len(remaining) <= EXHAUSTIVE_MAX_UNITS:
        result.update(_exhaustive(remaining, fixed, shares, active))
        return result
    targets = {s: sum(g["clips"] for g in groups) * shares[s] for s in SPLITS}
    counts, sources = Counter(), Counter()
    for group, split in fixed:
        counts[split] += _size(group, split)
        sources[split] += int(group["clips"] > 0)
    for index, group in enumerate(remaining):
        empty = [s for s in active if not sources[s]]
        # Khi đủ nguồn, dành ít nhất một bản thu đã duyệt cho mỗi tập yêu cầu.
        choices = empty if len(remaining) - index == len(empty) else active
        def error(split):
            return sum((counts[s] + (_size(group, s) if s == split else 0) - targets[s]) ** 2 for s in SPLITS)
        split = min(choices, key=error)
        result[group["source"]] = split
        counts[split] += _size(group, split)
        sources[split] += 1
    return result


def _exhaustive(remaining, fixed, shares, active):
    """Thử mọi cách gán remaining vào các tập active; chọn cách có tỉ lệ export gần shares nhất.

    Nếu đủ đơn vị, mọi tập active phải có ít nhất một đơn vị. Hòa thì lấy cách gặp trước theo thứ tự
    (đơn vị lớn trước, tập theo thứ tự train/val/test) -> kết quả xác định, không phụ thuộc thứ tự đầu vào."""
    from itertools import product
    base = Counter()
    for group, split in fixed:
        base[split] += _size(group, split)
    fixed_splits = {split for group, split in fixed if group["clips"]}
    need_all = len(remaining) + len(fixed_splits) >= len(active)
    sizes = [{s: _size(g, s) for s in active} for g in remaining]
    best, best_err = None, float("inf")
    for combo in product(range(len(active)), repeat=len(remaining)):
        if need_all and len(set(combo) | {active.index(s) for s in fixed_splits}) < len(active):
            continue
        counts = Counter(base)
        for k, idx in enumerate(combo):
            counts[active[idx]] += sizes[k][active[idx]]
        total = sum(counts.values())
        err = sum((counts[s] / total - shares[s]) ** 2 for s in SPLITS) if total else 0.0
        if err < best_err - 1e-12:
            best, best_err = combo, err
    return {g["source"]: active[idx] for g, idx in zip(remaining, best)}


def statistics_by_instrument(groups, assignments=None):
    """Số nguồn / clip đã duyệt theo (nhạc cụ, tập)."""
    rows = {}
    for group in groups:
        split = (assignments or {}).get(group["source"], group["split"])
        key = (group.get("instruments", ""), split)
        row = rows.setdefault(key, {"Nhạc cụ": key[0], "Tập": split, "Số nguồn": 0, "Clip đã duyệt": 0, "Clip khi export": 0})
        row["Số nguồn"] += int(group["clips"] > 0)
        row["Clip đã duyệt"] += group["clips"]
        row["Clip khi export"] += _size(group, split)
    order = {s: i for i, s in enumerate((*SPLITS, "unassigned", "conflict"))}
    return sorted(rows.values(), key=lambda r: (r["Nhạc cụ"], order.get(r["Tập"], 9)))


def coverage_warnings(groups, assignments=None, ratios=(80, 10, 10)):
    """Cảnh báo khi một nhạc cụ không có nguồn nào (có clip đã duyệt) trong một tập được yêu cầu."""
    warnings = []
    instruments = sorted({g.get("instruments", "") for g in groups if g["clips"]})
    for instrument in instruments:
        mine = [g for g in groups if g.get("instruments", "") == instrument and g["clips"]]
        for split, ratio in zip(SPLITS, ratios):
            if ratio and not any((assignments or {}).get(g["source"], g["split"]) == split for g in mine):
                warnings.append(f"{instrument or 'không rõ'}: chưa có nguồn nào ở tập {split} "
                                f"({len(mine)} nguồn đã duyệt; cần ít nhất {sum(1 for r in ratios if r)} nguồn độc lập).")
    return warnings


def statistics(groups, assignments=None):
    total = sum(g["clips"] for g in groups)
    split_of = {g["source"]: (assignments or {}).get(g["source"], g["split"]) for g in groups}
    exported = sum(_size(g, split_of[g["source"]]) for g in groups if split_of[g["source"]] in SPLITS)
    result = []
    for split in (*OPTIONS, "conflict"):
        selected = [g for g in groups if split_of[g["source"]] == split]
        clips = sum(g["clips"] for g in selected)
        export = sum(_size(g, split) for g in selected) if split in SPLITS else 0
        if selected or split in SPLITS:
            result.append({"Tập": split, "Số nguồn": len(selected), "Clip đã duyệt": clips,
                           "Tỷ lệ (%)": round(100 * clips / total, 2) if total else 0,
                           "Clip khi export": export,
                           "Tỷ lệ export (%)": round(100 * export / exported, 2) if exported else 0})
    return result


def apply_assignments(directories, assignments, expected_versions):
    groups, versions, documents = snapshot(directories)
    if versions != expected_versions:
        raise ValueError("Dữ liệu đã thay đổi. Hãy tạo lại bản xem trước.")
    if set(assignments) != {g["source"] for g in groups} or any(s not in OPTIONS for s in assignments.values()):
        raise ValueError("Mỗi nguồn phải có đúng một tập hợp lệ.")
    changes = {}
    for directory, metadata in documents.items():
        changed = False
        for record in metadata["records"]:
            split = assignments[Path(record["source_file"]).stem]
            changed |= record.get("split") != split
            record["split"] = split
        if changed:
            metadata["split_counts"] = dict(Counter(r["split"] for r in metadata["records"]))
            metadata["split_updated_at"] = datetime.now(timezone.utc).isoformat()
            # Không ghi review.csv: giữ cả chỉnh sửa CSV chưa áp dụng của người dùng.
            texts = render_metadata_files(metadata)
            for name in ("metadata.json", "metadata.csv"):
                changes[directory / name] = texts[name]
    originals = {p: p.read_bytes() if p.exists() else None for p in changes}
    backup_id = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%S") + "_split_" + uuid4().hex[:8]
    for path, original in originals.items():
        if original is not None:
            backup = path.parent / "review_backups" / backup_id / path.name
            backup.parent.mkdir(parents=True, exist_ok=True)
            backup.write_bytes(original)
    written = []
    try:
        for path, text in changes.items():
            atomic_write(path, text)
            written.append(path)
    except OSError:
        for path in reversed(written):
            if originals[path] is None:
                path.unlink(missing_ok=True)
            else:
                atomic_write(path, originals[path].decode("utf-8"))
        raise
    return len({p.parent for p in changes})
