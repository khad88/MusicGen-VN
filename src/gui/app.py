"""
app.py — FastAPI backend for MusicGen-VN Web Studio.

All generated audio comes from the real model (`model_engine.py`: facebook/musicgen-small + LoRA + F0 conditioner
checkpoint, run5a by default). There is no synthetic fallback: if the model can't load, the API reports the error.

Reference clips are real recordings from the **test split** of the dataset snapshot the checkpoint was trained on
(`data/hf_snapshot/<revision>/test`, or MUSICGEN_VN_REF_DIR): held-out players the model never saw.

Endpoints
  GET  /                      Studio UI
  GET  /api/status            model/engine status (polled by the UI while loading) + measured results of the run
  POST /api/load              (re)trigger model loading
  GET  /api/catalogue         instruments, caption vocabulary
  POST /api/generate          n LoRA variants (+ n base variants, + n real test clips), with analysis
  GET  /api/progress/{job}    decoder step / analysis progress of a running /api/generate (job = client id)
  GET  /api/audio/{name}      a generated WAV from outputs/studio/
  GET  /api/real/{clip_id}    a real test clip
"""
from __future__ import annotations

import base64
import json
import os
import random
import re
import threading
import time
import uuid
from contextlib import asynccontextmanager
from pathlib import Path
from typing import Any, Dict, List, Literal, Optional

import numpy as np
import soundfile as sf
from fastapi import FastAPI, HTTPException, Request
from fastapi.responses import FileResponse, HTMLResponse, JSONResponse
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates
from pydantic import BaseModel, Field

import model_engine
from model_engine import ENGINE

BASE_DIR = Path(__file__).resolve().parent
TEMPLATES_DIR = BASE_DIR / "templates"
STATIC_DIR = BASE_DIR / "static"
REPO_ROOT = BASE_DIR.parents[1]
STUDIO_OUT_DIR = REPO_ROOT / "outputs" / "studio"
STUDIO_OUT_DIR.mkdir(parents=True, exist_ok=True)

AUDIO_NAME_RE = re.compile(r"^[A-Za-z0-9_-]+\.wav$")
CLIP_ID_RE = re.compile(r"^[A-Za-z0-9_-]+$")
JOB_ID_RE = r"^[A-Za-z0-9_-]{1,40}$"

# Progress of the generation in flight (generation is serialised by the engine lock, so one slot is enough).
_PROGRESS: Dict[str, Any] = {}
_PROGRESS_LOCK = threading.Lock()


def _progress(**kw) -> None:
    with _PROGRESS_LOCK:
        _PROGRESS.update(kw)

# pYIN search ranges must match src/preprocess/instruments.py (đàn bầu A2–C6, đàn tranh G2–C7, sáo trúc G3–C7).
INSTRUMENTS: List[Dict[str, Any]] = [
    {"id": "dan_bau", "name": "Đàn bầu", "latin": "dan bau",
     "about": "Đàn một dây. Người chơi uốn cần đàn để luyến và rung, nên cao độ trượt liên tục giữa các nốt.",
     "pyin_hz": [110.0, 1046.5], "range_hz": [130.0, 1050.0], "default_hz": 262.0},
    {"id": "dan_tranh", "name": "Đàn tranh", "latin": "dan tranh",
     "about": "Đàn nhiều dây lên theo ngũ cung. Tiếng gảy rõ nét, tay trái nhấn dây để luyến láy.",
     "pyin_hz": [98.0, 2093.0], "range_hz": [98.0, 1320.0], "default_hz": 392.0},
    {"id": "sao_truc", "name": "Sáo trúc", "latin": "sao truc",
     "about": "Sáo ngang bằng tre. Tiếng hơi trong, nhiều luyến hơi và rung hơi ở cuối nốt.",
     "pyin_hz": [196.0, 2093.0], "range_hz": [262.0, 2100.0], "default_hz": 523.0},
]
for _inst in INSTRUMENTS:
    _inst["caption_name"] = model_engine.INSTRUMENT_NAMES[_inst["id"]]
    _inst["caption"] = ENGINE.default_caption(_inst["id"])
INSTRUMENT_BY_ID = {i["id"]: i for i in INSTRUMENTS}

# Caption vocabulary = the phrases of `captions_en` (src/preprocess/captions.py) the run3-layout models were trained
# on, in the same order. Each group is one choice; "phrase" goes verbatim into "A recording of <name>: <phrases>."
# Training never paired a pace with a single sustained note.
CAPTION_GROUPS: List[Dict[str, Any]] = [
    {"id": "shape", "label": "Giai điệu", "options": [
        {"id": "single", "label": "Một nốt ngân dài", "phrase": "a single sustained note"},
        {"id": "few", "label": "Vài nốt", "phrase": "a phrase of a few notes"},
        {"id": "melodic", "label": "Câu nhạc", "phrase": "a melodic phrase"}]},
    {"id": "register", "label": "Âm vực", "options": [
        {"id": "low", "label": "Trầm", "phrase": "in the low register"},
        {"id": "middle", "label": "Trung", "phrase": "in the middle register"},
        {"id": "high", "label": "Cao", "phrase": "in the high register"}]},
    {"id": "pace", "label": "Tốc độ", "options": [
        {"id": "slow", "label": "Chậm", "phrase": "at a slow pace"},
        {"id": "moderate", "label": "Vừa", "phrase": "at a moderate pace"},
        {"id": "fast", "label": "Nhanh", "phrase": "at a fast pace"}]},
    {"id": "vibrato", "label": "Kỹ thuật", "options": [
        {"id": "vibrato", "label": "Rung", "phrase": "with vibrato"}]},
    {"id": "tone", "label": "Âm sắc", "options": [
        {"id": "mellow", "label": "Ấm", "phrase": "with a mellow tone"},
        {"id": "bright", "label": "Sáng", "phrase": "with a bright tone"}]},
    {"id": "dynamics", "label": "Cường độ", "options": [
        {"id": "soft", "label": "Nhẹ", "phrase": "played softly"},
        {"id": "strong", "label": "Mạnh", "phrase": "played strongly"}]},
]

# Measured results per run, copied from PROPOSAL_VS_IMPLEMENTATION.md ("run5a", "Đánh giá run5a", "Trần cao độ").
RUN_FACTS: Dict[str, Dict[str, Any]] = {
    "run5a": {
        "trained": "1.873 clip train (32 nguồn), 12 epoch trên Kaggle T4, 21 phút",
        "facts": [
            {"label": "Nhận đúng nhạc cụ",
             "value": "83% với LoRA, 50% với mô hình gốc",
             "note": "Bộ phân loại trên embedding CLAP, 96 clip mỗi nhạc cụ. Clip thật của tập test được nhận đúng 77%."},
            {"label": "Độ giống clip thật (FAD-CLAP, thấp hơn là tốt hơn)",
             "value": "Đàn bầu 0,46 so với 0,71; đàn tranh 0,42 so với 0,69; sáo trúc 0,30 so với 0,41",
             "note": "LoRA so với mô hình gốc, tham chiếu là clip thật của val và test."},
            {"label": "Bám cao độ đặt trước",
             "value": "Chưa bám",
             "note": "Đúng nốt 2–7% thời gian, ngang mô hình gốc; trần đo được 95%. Nhánh cao độ vẫn để ở chế độ thử nghiệm."},
            {"label": "Bám âm vực và tốc độ trong câu mô tả",
             "value": "Chỉ rõ với tốc độ của đàn tranh",
             "note": "16 mẫu mỗi câu. Mô hình gốc bám âm vực và tốc độ của đàn bầu, bản LoRA thì không."},
        ],
        "caption_note": "Đo với 16 mẫu mỗi câu: bản LoRA chỉ bám rõ tốc độ của đàn tranh. Âm sắc và cách chơi thì "
                        "bám tốt hơn vì xuất hiện trong phần lớn câu lúc huấn luyện.",
        "pitch_note": "Mô hình chưa bám theo cao độ đặt trước: đo trên tập test, nốt sinh ra đúng 2–7% thời gian, "
                      "ngang mô hình gốc. Phần này để thử nghiệm.",
    },
}


# ---------------------------------------------------------------------------
# Real reference clips (test split of the checkpoint's dataset snapshot)
# ---------------------------------------------------------------------------

def _find_reference_split() -> Optional[Path]:
    if os.environ.get("MUSICGEN_VN_REF_DIR"):
        root = Path(os.environ["MUSICGEN_VN_REF_DIR"])
        return root / "test" if (root / "test" / "metadata.jsonl").exists() else None
    snapshots = REPO_ROOT / "data" / "hf_snapshot"
    rev = (ENGINE.arch.get("DATASET_REVISION") or "")[:7]
    if rev and (snapshots / rev / "test" / "metadata.jsonl").exists():
        return snapshots / rev / "test"
    return None   # another revision's test split may overlap this run's train split: don't guess


def _load_reference_index(split_dir: Optional[Path]) -> Dict[str, Dict[str, Any]]:
    index: Dict[str, Dict[str, Any]] = {}
    if split_dir is None:
        return index
    for line in (split_dir / "metadata.jsonl").read_text(encoding="utf-8").splitlines():
        row = json.loads(line)
        path = (split_dir / row["file_name"]).resolve()
        if not CLIP_ID_RE.match(str(row.get("id", ""))) or split_dir.resolve() not in path.parents or not path.is_file():
            continue
        index[row["id"]] = {"id": row["id"], "instrument": row["instrument"], "source_id": row.get("source_id"),
                            "start": row.get("start_time_s"), "path": path}
    return index


REFERENCE_SPLIT = _find_reference_split()
REFERENCE = _load_reference_index(REFERENCE_SPLIT)


# ---------------------------------------------------------------------------
# Request schema
# ---------------------------------------------------------------------------

class F0Request(BaseModel):
    type: Literal["none", "note", "glide", "vibrato"] = "none"
    hz: float = Field(262.0, ge=50.0, le=2500.0)
    hz_end: Optional[float] = Field(None, ge=50.0, le=2500.0)


class GenerateRequest(BaseModel):
    instrument: str = "dan_bau"
    prompt: Optional[str] = Field(None, max_length=400)
    variants: int = Field(2, ge=1, le=4)
    with_base: bool = False
    with_real: bool = True
    duration: float = Field(4.0, ge=1.0, le=8.0)
    cfg_scale: float = Field(3.5, ge=1.0, le=8.0)
    temperature: float = Field(1.0, ge=0.5, le=1.5)
    seed: int = Field(-1, ge=-1, le=2**31 - 1)
    f0: F0Request = Field(default_factory=F0Request)
    job_id: Optional[str] = Field(None, pattern=JOB_ID_RE)


def build_f0_curve(f0: F0Request, duration: float) -> Optional[np.ndarray]:
    """Target F0(t) sampled at 50 fps (EnCodec frame rate), or None for unconditioned."""
    if f0.type == "none":
        return None
    n = int(round(duration * model_engine.FRAME_RATE))
    t = np.linspace(0.0, duration, n, dtype=np.float32)
    if f0.type == "note":
        return np.full(n, f0.hz, dtype=np.float32)
    if f0.type == "glide":
        end = f0.hz_end or f0.hz * 1.5
        # hold ~15%, glide in log-frequency, hold the rest: how đàn bầu bends a note
        x = np.clip((t / duration - 0.15) / 0.55, 0.0, 1.0)
        x = 0.5 - 0.5 * np.cos(np.pi * x)
        return np.exp(np.log(f0.hz) + (np.log(end) - np.log(f0.hz)) * x).astype(np.float32)
    # vibrato: ±35 cents at 5.5 Hz, fading in after 0.4 s
    depth = np.clip((t - 0.4) / 0.6, 0.0, 1.0) * 35.0
    return (f0.hz * 2 ** (depth * np.sin(2 * np.pi * 5.5 * t) / 1200.0)).astype(np.float32)


# ---------------------------------------------------------------------------
# Analysis (real mel-spectrogram + measured F0) for the UI canvases
# ---------------------------------------------------------------------------
N_MELS, MEL_FMAX, MAX_COLS = 80, 8000.0, 240


def analyse(audio: np.ndarray, sr: int, pyin_hz) -> Dict[str, Any]:
    import librosa

    audio = np.asarray(audio, dtype=np.float32)
    mel = librosa.feature.melspectrogram(y=audio, sr=sr, n_fft=2048, hop_length=512, n_mels=N_MELS, fmax=MEL_FMAX)
    db = librosa.power_to_db(mel, ref=np.max, top_db=80.0)          # [-80, 0]
    if db.shape[1] > MAX_COLS:
        idx = np.linspace(0, db.shape[1] - 1, MAX_COLS).astype(int)
        db = db[:, idx]
    q = np.clip((db + 80.0) / 80.0 * 255.0, 0, 255).astype(np.uint8)  # rows = mel bins (low -> high)
    mel_freqs = librosa.mel_frequencies(n_mels=N_MELS, fmax=MEL_FMAX)

    hop = sr // 50
    f0, voiced, _ = librosa.pyin(audio, fmin=pyin_hz[0], fmax=pyin_hz[1], sr=sr, frame_length=2048, hop_length=hop)
    f0_track = [round(float(f), 1) if (v and np.isfinite(f)) else None for f, v in zip(f0, voiced)]
    voiced_vals = np.array([f for f in f0_track if f is not None], dtype=np.float32)
    median_f0 = float(np.median(voiced_vals)) if voiced_vals.size else None

    chunks = np.array_split(audio, 600)
    peaks = [round(float(np.abs(c).max()) if c.size else 0.0, 4) for c in chunks]
    rms = float(np.sqrt(np.mean(audio ** 2) + 1e-12))
    return {
        "mel": {"data": base64.b64encode(q.tobytes()).decode("ascii"), "rows": int(q.shape[0]),
                "cols": int(q.shape[1]), "freqs": [round(float(f), 1) for f in mel_freqs]},
        "f0_track": f0_track,
        "f0_fps": 50,
        "median_f0": round(median_f0, 1) if median_f0 else None,
        "voiced_ratio": round(float(voiced_vals.size / max(1, len(f0_track))), 3),
        "peaks": peaks,
        "peak": round(float(np.abs(audio).max()), 3),
        "rms_db": round(20 * np.log10(rms), 1),
        "duration": round(len(audio) / sr, 2),
    }


def _analyse_counted(audio: np.ndarray, sr: int, pyin_hz) -> Dict[str, Any]:
    out = analyse(audio, sr, pyin_hz)
    with _PROGRESS_LOCK:
        _PROGRESS["analysed"] = _PROGRESS.get("analysed", 0) + 1
    return out


def _save_wav(audio: np.ndarray, sr: int, stem: str) -> str:
    name = f"{stem}.wav"
    sf.write(STUDIO_OUT_DIR / name, audio, sr, subtype="PCM_16")
    return f"/api/audio/{name}"


def _real_clips(inst_id: str, n: int, seed: int, duration: float) -> List[Dict[str, Any]]:
    pool = sorted((r for r in REFERENCE.values() if r["instrument"] == inst_id), key=lambda r: r["id"])
    rng = random.Random(f"{seed}-{inst_id}")
    by_source: Dict[str, List[Dict[str, Any]]] = {}
    for r in pool:
        by_source.setdefault(r["source_id"], []).append(r)
    picks: List[Dict[str, Any]] = []
    sources = list(by_source)
    rng.shuffle(sources)
    while len(picks) < min(n, len(pool)):       # round-robin over recordings so n clips aren't all one player
        for s in sources:
            left = [r for r in by_source[s] if r not in picks]
            if left and len(picks) < n:
                picks.append(rng.choice(left))
    out = []
    for r in picks:
        y, sr = sf.read(r["path"], dtype="float32", always_2d=True)
        y = y.mean(axis=1)[: int(duration * sr)]
        out.append({"clip": r, "audio": y, "sr": sr})
    return out


def run_generation(req: GenerateRequest) -> Dict[str, Any]:
    inst = INSTRUMENT_BY_ID.get(req.instrument)
    if inst is None:
        raise HTTPException(422, f"Nhạc cụ không hợp lệ: {req.instrument}")
    prompt = (req.prompt or "").strip() or inst["caption"]
    seed = req.seed if req.seed >= 0 else random.randint(0, 2**31 - 1)
    curve = build_f0_curve(req.f0, req.duration)
    take_id = time.strftime("%Y%m%d-%H%M%S") + "-" + uuid.uuid4().hex[:6]

    plan = [("lora", True)] + ([("base", False)] if req.with_base else [])
    n_real = min(req.variants, sum(1 for r in REFERENCE.values() if r["instrument"] == inst["id"])) if req.with_real else 0
    frames = int(round(req.duration * model_engine.FRAME_RATE))
    with _PROGRESS_LOCK:
        _PROGRESS.clear()
        _PROGRESS.update(job=req.job_id, phase="queued", passes=[k for k, _ in plan], pass_index=0, step=0,
                         total=frames + 3, frames=frames, analysed=0, to_analyse=req.variants * len(plan) + n_real)
    groups = []
    for p_i, (key, use_lora) in enumerate(plan):
        _progress(phase=key, pass_index=p_i, step=0)
        clips, sr, elapsed = ENGINE.generate_batch(
            prompt, req.variants, use_lora=use_lora, duration=req.duration, guidance_scale=req.cfg_scale,
            # Mặc định của MusicGen: top-k 250, không top-p. T=0.85 + top-p 0.92 làm LoRA tắt dần −16 dB.
            temperature=req.temperature, top_p=None, top_k=250, seed=seed,
            target_f0=curve if use_lora else None,
            on_step=lambda step, total: _progress(step=step, total=total),
        )
        _progress(phase="analyse")
        groups.append({
            "key": key, "elapsed": round(elapsed, 2), "rtf": round(elapsed / (req.duration * len(clips)), 2),
            "clips": [{"index": i + 1, "audio_url": _save_wav(y, sr, f"{take_id}_{inst['id']}_{key}{i + 1}"),
                       "analysis": _analyse_counted(y, sr, inst["pyin_hz"])} for i, y in enumerate(clips)],
        })

    if n_real:
        _progress(phase="analyse")
        reals = _real_clips(inst["id"], req.variants, seed, req.duration)
        groups.append({
            "key": "real", "elapsed": None, "rtf": None,
            "clips": [{"index": i + 1, "audio_url": f"/api/real/{r['clip']['id']}",
                       "source": f"Video {r['clip']['source_id']}, giây {r['clip']['start']:g}",
                       "analysis": _analyse_counted(r["audio"], r["sr"], inst["pyin_hz"])} for i, r in enumerate(reals)],
        })

    _progress(phase="done")
    note = None
    if curve is not None and not ENGINE.status.has_f0_encoder:
        note = "Checkpoint không có nhánh cao độ, nên cao độ đặt trước bị bỏ qua."
    return {
        "id": take_id, "instrument": inst["id"], "instrument_name": inst["name"],
        "prompt": prompt, "seed": seed, "variants": req.variants, "duration": req.duration,
        "params": {"cfg_scale": req.cfg_scale, "temperature": req.temperature, "f0": req.f0.model_dump()},
        "f0_target": None if curve is None else [round(float(x), 1) for x in curve],
        "note": note, "device": ENGINE.status.device, "groups": groups,
    }


# ---------------------------------------------------------------------------
# FastAPI app
# ---------------------------------------------------------------------------

@asynccontextmanager
async def lifespan(_: FastAPI):
    model_engine.warmup_async()   # load in background so the UI is reachable immediately
    yield


app = FastAPI(title="MusicGen-VN Studio", version="3.0.0", lifespan=lifespan)
app.mount("/static", StaticFiles(directory=str(STATIC_DIR)), name="static")
templates = Jinja2Templates(directory=str(TEMPLATES_DIR))


@app.get("/", response_class=HTMLResponse)
async def index(request: Request):
    return templates.TemplateResponse(request, "index.html", {})


def _readable_targets(targets) -> List[str]:
    if isinstance(targets, (list, tuple)):
        return list(targets)
    names = []
    for block, label in (("self_attn", "self-attention"), ("encoder_attn", "cross-attention")):
        m = re.search(rf"{block}\\\.\(([^)]*)\)", targets)
        if m:
            names.append(f"{'/'.join(p.replace('_proj', '') for p in m.group(1).split('|'))} {label}")
    return names or [targets]


@app.get("/api/status")
async def status():
    s, a = ENGINE.status, ENGINE.arch
    if a["arch"] == "run3":
        f0_mode = "FiLM và token cao độ trong cross-attention" if a.get("F0_CROSS_ATTN") else "FiLM"
    else:
        f0_mode = "FiLM"
    run = a.get("run", a["arch"])
    return {
        "state": s.state, "message": s.message, "device": s.device, "dtype": s.dtype,
        "load_seconds": s.load_seconds, "has_f0_encoder": s.has_f0_encoder,
        "lora_tensors": s.lora_tensors, "trainable_params": s.trainable_params,
        "run": run, "checkpoint": f"{run}/{Path(s.checkpoint).name}", "checkpoint_mb": s.checkpoint_mb,
        "dataset_revision": (a.get("DATASET_REVISION") or "")[:7] or None,
        "base_model": model_engine.MODEL_ID,
        "lora": {"r": a["LORA_R"], "alpha": a["LORA_ALPHA"], "targets": _readable_targets(a["LORA_TARGETS"])},
        "f0_mode": f0_mode, "arch": a["arch"],
        "sample_rate": ENGINE.sampling_rate,
        "real_clips": {i["id"]: sum(1 for r in REFERENCE.values() if r["instrument"] == i["id"]) for i in INSTRUMENTS},
        "real_dir": str(REFERENCE_SPLIT.relative_to(REPO_ROOT)) if REFERENCE_SPLIT and REFERENCE_SPLIT.is_relative_to(REPO_ROOT)
        else (str(REFERENCE_SPLIT) if REFERENCE_SPLIT else None),
        "facts": RUN_FACTS.get(run),
    }


@app.post("/api/load")
async def load():
    if ENGINE.status.state in ("idle", "error"):
        ENGINE.status.state = "idle"
        model_engine.warmup_async()
    return await status()


@app.get("/api/catalogue")
async def catalogue():
    return {"instruments": INSTRUMENTS, "caption_groups": CAPTION_GROUPS}


@app.post("/api/generate")
def generate(req: GenerateRequest):   # sync def -> runs in threadpool, doesn't block the event loop
    if ENGINE.status.state == "loading":
        raise HTTPException(503, "Mô hình đang được nạp, vui lòng đợi.")
    try:
        return JSONResponse(run_generation(req))
    except HTTPException:
        raise
    except Exception as exc:  # noqa: BLE001
        raise HTTPException(500, f"{type(exc).__name__}: {exc}") from exc


@app.get("/api/progress/{job}")
async def progress(job: str):
    with _PROGRESS_LOCK:
        snap = dict(_PROGRESS)
    if not snap or snap.get("job") != job:
        return {"job": job, "phase": "queued"}   # not started yet (another generation may hold the engine)
    return snap


@app.get("/api/real/{clip_id}")
async def real_audio(clip_id: str):
    if not CLIP_ID_RE.match(clip_id) or clip_id not in REFERENCE:
        raise HTTPException(404, "Không tìm thấy")
    return FileResponse(REFERENCE[clip_id]["path"], media_type="audio/wav")


@app.get("/api/audio/{name}")
async def audio(name: str):
    if not AUDIO_NAME_RE.match(name):
        raise HTTPException(400, "Tên file không hợp lệ")
    path = STUDIO_OUT_DIR / name
    if not path.is_file():
        raise HTTPException(404, "Không tìm thấy")
    return FileResponse(path, media_type="audio/wav", filename=name)
