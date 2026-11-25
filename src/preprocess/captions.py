"""Caption huấn luyện tiếng Anh sinh từ thuộc tính đo được của từng clip.

Vì sao: run1/run2 chỉ học 3 câu cố định (mỗi nhạc cụ một câu), nên lúc sinh mọi câu mô tả khác
đều nằm ngoài phân bố và gần như không có tác dụng. Ở đây mỗi clip có vài câu khác nhau, mô tả
những gì ĐO ĐƯỢC trong audio (âm vực, hướng giai điệu, mật độ nốt, rung, độ sáng, cường độ).

Nguyên tắc:
- Chỉ tiếng Anh (T5 của MusicGen không đọc được dấu tiếng Việt), không ghi số Hz.
- Thuộc tính tương đối (âm vực, tốc độ, độ sáng, cường độ) tính theo phân vị TRONG từng nhạc cụ.
- Câu nào cũng có tên nhạc cụ; luôn có câu cố định cũ (LEGACY_CAPTIONS) để tương thích run1/run2.
- Kỹ thuật diễn tấu chỉ xuất hiện khi người nghe đã duyệt (technique_status == "reviewed").
- Kết quả cố định theo id clip (tái lập được).
"""

from __future__ import annotations

import hashlib
import random
from typing import Any, Dict, Iterable, List, Optional, Tuple

import numpy as np

from .instruments import INSTRUMENTS, LEGACY_CAPTIONS

# (trường số đo, tên thuộc tính, nhãn cho tam phân vị thấp / giữa / cao; None = không nói gì)
RELATIVE_ATTRIBUTES: Tuple[Tuple[str, str, Tuple[Optional[str], Optional[str], Optional[str]]], ...] = (
    ("contour_median_hz", "register", ("low", "middle", "high")),
    ("onset_rate_hz", "pace", ("slow", "moderate", "fast")),
    ("spectral_centroid_hz", "brightness", ("mellow", None, "bright")),
    ("rms_db", "dynamics", ("soft", None, "strong")),
)


def relative_cutpoints(rows: Iterable[Dict[str, Any]]) -> Dict[str, Dict[str, Tuple[float, float]]]:
    """Ngưỡng tam phân vị (p33, p67) của từng số đo, tính riêng cho mỗi nhạc cụ."""
    values: Dict[Tuple[str, str], List[float]] = {}
    for row in rows:
        for field, _, _ in RELATIVE_ATTRIBUTES:
            value = row.get(field)
            if isinstance(value, (int, float)) and np.isfinite(value):
                values.setdefault((row["instrument"], field), []).append(float(value))
    cuts: Dict[str, Dict[str, Tuple[float, float]]] = {}
    for (instrument, field), vals in values.items():
        if len(vals) >= 3:
            lo, hi = np.percentile(vals, [100 / 3, 200 / 3])
            cuts.setdefault(instrument, {})[field] = (round(float(lo), 3), round(float(hi), 3))
    return cuts


def relative_attributes(row: Dict[str, Any], cuts: Dict[str, Dict[str, Tuple[float, float]]]) -> Dict[str, Optional[str]]:
    out: Dict[str, Optional[str]] = {}
    mine = cuts.get(row["instrument"], {})
    for field, name, labels in RELATIVE_ATTRIBUTES:
        value = row.get(field)
        if field not in mine or not isinstance(value, (int, float)):
            out[name] = None
            continue
        lo, hi = mine[field]
        out[name] = labels[0] if value < lo else labels[2] if value > hi else labels[1]
    return out


def _core_phrase(row: Dict[str, Any]) -> Optional[str]:
    melodic, contour = row.get("melodic_class"), row.get("contour_class")
    if melodic == "single_note":
        return "a single sustained note"
    if melodic not in ("few_notes", "melodic"):
        return None
    shape = contour if contour in ("rising", "falling", "winding", "steady") else None
    body = "phrase of a few notes" if melodic == "few_notes" else "melodic phrase"
    return f"a {shape} {body}" if shape else f"a {body}"


def _modifiers(row: Dict[str, Any], attrs: Dict[str, Optional[str]]) -> List[str]:
    mods = []
    if attrs.get("register"):
        mods.append(f"in the {attrs['register']} register")
    if attrs.get("pace") and row.get("melodic_class") != "single_note":
        mods.append(f"at a {attrs['pace']} pace")
    if row.get("has_vibrato"):
        mods.append("with vibrato")
    if attrs.get("brightness"):
        mods.append(f"with a {attrs['brightness']} tone")
    if attrs.get("dynamics"):
        mods.append({"soft": "played softly", "strong": "played strongly"}[attrs["dynamics"]])
    if row.get("technique_status") == "reviewed" and row.get("technique_en"):
        mods.append(f"using {row['technique_en']}")
    return mods


def _sentence(frame: int, name: str, core: Optional[str], mods: List[str]) -> str:
    detail = ", ".join(([core] if core else []) + mods)
    if not detail:
        return f"A solo recording of {name}."
    if frame == 0:
        return f"A recording of {name}: {detail}."
    if frame == 1:
        # tên có cụm đồng vị ("dan tranh, a Vietnamese plucked zither") cần dấu phẩy đóng trước "playing"
        return f"{name[0].upper() + name[1:]}{',' if ',' in name else ''} playing {detail}."
    if not core:   # chỉ còn bổ ngữ ("with vibrato"): nối vào câu, không tách thành câu cụt
        return f"Solo performance on {name}, {detail}."
    return f"Solo performance on {name}. {detail[0].upper() + detail[1:]}."


def training_captions(row: Dict[str, Any], cuts: Dict[str, Dict[str, Tuple[float, float]]],
                      n_variants: int = 5, keep_prob: float = 0.6) -> List[str]:
    """Các câu mô tả cho một clip: [câu cố định cũ, câu đủ thuộc tính, các câu bỏ bớt thuộc tính ngẫu nhiên]."""
    instrument = row["instrument"]
    names = INSTRUMENTS[instrument]["caption_names"]
    attrs = relative_attributes(row, cuts)
    core, mods = _core_phrase(row), _modifiers(row, attrs)
    rng = random.Random(int(hashlib.sha256(str(row["id"]).encode()).hexdigest()[:12], 16))
    captions = [LEGACY_CAPTIONS[instrument], _sentence(0, names[0], core, mods)]
    for _ in range(64):
        if len(captions) >= n_variants:
            break
        kept_core = core if rng.random() < 0.8 else None
        kept = [m for m in mods if rng.random() < keep_prob]
        caption = _sentence(rng.randrange(3), rng.choice(names), kept_core, kept)
        if caption not in captions:
            captions.append(caption)
    return captions
