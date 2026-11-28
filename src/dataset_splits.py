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
                                               "splits": set(), "instruments": set()})
            split = record.get("split", "train")
            group["splits"].add("val" if split == "validation" else split)
            group["instruments"].add(record.get("instrument_id", "unknown"))
            group["total"] += 1
            group["clips"] += int(record.get("review_status") == "approved" and record.get("caption_status") == "reviewed")
    rows = []
    for source, group in sorted(groups.items()):
        splits = group.pop("splits")
        group["split"] = next(iter(splits)) if len(splits) == 1 else "conflict"
        group["instruments"] = ", ".join(sorted(group["instruments"]))
        rows.append(group)
    return rows, versions, documents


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
        u = units.setdefault(label[g["source"]], {"source": label[g["source"]], "clips": 0, "splits": set(), "members": []})
        u["clips"] += g["clips"]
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


def _propose_stratum(groups, ratios, preserve):
    total = sum(g["clips"] for g in groups)
    targets = {s: total * r / sum(ratios) for s, r in zip(SPLITS, ratios)}
    active = [s for s in SPLITS if targets[s] > 0]
    result, counts, sources = {}, Counter(), Counter()
    remaining = []
    for group in groups:
        if preserve and group["split"] in SPLITS:
            result[group["source"]] = group["split"]
            counts[group["split"]] += group["clips"]
            sources[group["split"]] += int(group["clips"] > 0)
        elif group["clips"]:
            remaining.append(group)
        else:
            result[group["source"]] = "unassigned"
    remaining.sort(key=lambda g: (-g["clips"], g["source"]))
    for index, group in enumerate(remaining):
        empty = [s for s in active if not sources[s]]
        # Khi đủ nguồn, dành ít nhất một bản thu đã duyệt cho mỗi tập yêu cầu.
        choices = empty if len(remaining) - index == len(empty) else active
        def error(split):
            return sum((counts[s] + (group["clips"] if s == split else 0) - targets[s]) ** 2 for s in SPLITS)
        split = min(choices, key=error)
        result[group["source"]] = split
        counts[split] += group["clips"]
        sources[split] += 1
    return result


def statistics_by_instrument(groups, assignments=None):
    """Số nguồn / clip đã duyệt theo (nhạc cụ, tập)."""
    rows = {}
    for group in groups:
        split = (assignments or {}).get(group["source"], group["split"])
        key = (group.get("instruments", ""), split)
        row = rows.setdefault(key, {"Nhạc cụ": key[0], "Tập": split, "Số nguồn": 0, "Clip đã duyệt": 0})
        row["Số nguồn"] += int(group["clips"] > 0)
        row["Clip đã duyệt"] += group["clips"]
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
    result = []
    for split in (*OPTIONS, "conflict"):
        selected = [g for g in groups if (assignments or {}).get(g["source"], g["split"]) == split]
        clips = sum(g["clips"] for g in selected)
        if selected or split in SPLITS:
            result.append({"Tập": split, "Số nguồn": len(selected), "Clip đã duyệt": clips,
                           "Tỷ lệ (%)": round(100 * clips / total, 2) if total else 0})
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
