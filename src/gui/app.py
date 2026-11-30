"""
app.py — FastAPI backend for MusicGen-VN Web Studio.

All audio comes from the real model (`model_engine.py`: facebook/musicgen-small + LoRA + F0-FiLM
checkpoint in `checkpoints/musicgen_vn_lora.pt`). There is no synthetic fallback: if the model can't
load, the API reports the error instead of returning fake audio.

Endpoints
  GET  /                    Studio UI
  GET  /api/status          model/engine status (polled by the UI while loading)
  POST /api/load            (re)trigger model loading
  GET  /api/presets         instrument catalogue + presets
  POST /api/generate        generate LoRA / Base / A-B comparison, with analysis
  GET  /api/audio/{name}    serve a generated WAV from outputs/studio/
"""
from __future__ import annotations

import base64
import random
import re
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

import sys
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))     # src/: dùng mô-đun chỉnh cao độ tách riêng
from pitch_retune import PitchTarget, retune                     # noqa: E402

BASE_DIR = Path(__file__).resolve().parent
TEMPLATES_DIR = BASE_DIR / "templates"
STATIC_DIR = BASE_DIR / "static"
REPO_ROOT = BASE_DIR.parents[1]
REFERENCE_DIR = REPO_ROOT / "outputs" / "lora_inference"   # real reference clips written by the notebook
STUDIO_OUT_DIR = REPO_ROOT / "outputs" / "studio"
STUDIO_OUT_DIR.mkdir(parents=True, exist_ok=True)

AUDIO_NAME_RE = re.compile(r"^[A-Za-z0-9_-]+\.wav$")

INSTRUMENTS: List[Dict[str, Any]] = [
    {
        "id": "dan_bau", "name": "Đàn Bầu", "latin": "dan bau", "tag": "dan_bau_sample",
        "family": "Đàn một dây · vĩ cần uốn cao độ",
        "range_hz": [130.0, 1050.0], "default_hz": 262.0,
        "caption": ENGINE.default_caption("dan_bau"),
    },
    {
        "id": "dan_tranh", "name": "Đàn Tranh", "latin": "dan tranh", "tag": "dan_tranh_sample",
        "family": "Đàn thập lục · gảy, vuốt, nhấn dây",
        "range_hz": [98.0, 1320.0], "default_hz": 392.0,
        "caption": ENGINE.default_caption("dan_tranh"),
    },
    {
        "id": "sao_truc", "name": "Sáo Trúc", "latin": "sao truc", "tag": "sao_truc_sample",
        "family": "Sáo ngang · luyến hơi, láy, rung hơi",
        "range_hz": [262.0, 2100.0], "default_hz": 523.0,
        "caption": ENGINE.default_caption("sao_truc"),
    },
]
INSTRUMENT_BY_ID = {i["id"]: i for i in INSTRUMENTS}

PRESETS: List[Dict[str, Any]] = [
    {"label": "Đàn bầu — Đô 4 ngân dài", "instrument": "dan_bau", "mode": "lora",
     "f0": {"type": "note", "hz": 261.63}, "cfg_scale": 3.5, "temperature": 1.0, "seed": 7},
    {"label": "Đàn bầu — luyến lên Sol", "instrument": "dan_bau", "mode": "lora",
     "f0": {"type": "glide", "hz": 261.63, "hz_end": 392.0}, "cfg_scale": 3.5, "temperature": 1.0, "seed": 11},
    {"label": "Đàn tranh — tự do", "instrument": "dan_tranh", "mode": "lora",
     "f0": {"type": "none"}, "cfg_scale": 3.5, "temperature": 1.0, "seed": 3},
    {"label": "Đàn tranh — A/B với gốc", "instrument": "dan_tranh", "mode": "compare",
     "f0": {"type": "none"}, "cfg_scale": 3.5, "temperature": 1.0, "seed": 2},
    {"label": "Sáo trúc — La 5 rung hơi", "instrument": "sao_truc", "mode": "lora",
     "f0": {"type": "vibrato", "hz": 880.0}, "cfg_scale": 3.0, "temperature": 1.0, "seed": 5},
    {"label": "Sáo trúc — A/B với gốc", "instrument": "sao_truc", "mode": "compare",
     "f0": {"type": "none"}, "cfg_scale": 3.5, "temperature": 1.0, "seed": 1},
]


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
    mode: Literal["lora", "base", "compare"] = "lora"
    duration: float = Field(4.0, ge=1.0, le=8.0)
    cfg_scale: float = Field(3.5, ge=1.0, le=8.0)
    temperature: float = Field(1.0, ge=0.3, le=1.5)
    top_p: float = Field(1.0, ge=0.5, le=1.0)
    seed: int = Field(-1, ge=-1, le=2**31 - 1)
    f0: F0Request = Field(default_factory=F0Request)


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


def analyse(audio: np.ndarray, sr: int) -> Dict[str, Any]:
    import librosa

    audio = np.asarray(audio, dtype=np.float32)
    mel = librosa.feature.melspectrogram(y=audio, sr=sr, n_fft=2048, hop_length=512,
                                         n_mels=N_MELS, fmax=MEL_FMAX)
    db = librosa.power_to_db(mel, ref=np.max, top_db=80.0)          # [-80, 0]
    if db.shape[1] > MAX_COLS:
        idx = np.linspace(0, db.shape[1] - 1, MAX_COLS).astype(int)
        db = db[:, idx]
    q = np.clip((db + 80.0) / 80.0 * 255.0, 0, 255).astype(np.uint8)  # rows = mel bins (low -> high)
    mel_freqs = librosa.mel_frequencies(n_mels=N_MELS, fmax=MEL_FMAX)

    hop = sr // 50
    f0, voiced, _ = librosa.pyin(audio, fmin=65.0, fmax=2100.0, sr=sr, frame_length=2048, hop_length=hop)
    f0_track = [round(float(f), 1) if (v and np.isfinite(f)) else None for f, v in zip(f0, voiced)]
    voiced_vals = np.array([f for f in f0_track if f is not None], dtype=np.float32)
    median_f0 = float(np.median(voiced_vals)) if voiced_vals.size else None

    # waveform envelope for the player canvas
    n_bins = 600
    chunks = np.array_split(audio, n_bins)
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


def _save_wav(audio: np.ndarray, sr: int, stem: str) -> str:
    name = f"{stem}.wav"
    sf.write(STUDIO_OUT_DIR / name, audio, sr, subtype="PCM_16")
    return f"/api/audio/{name}"


def _reference_clip(inst: Dict[str, Any], duration: float):
    path = REFERENCE_DIR / f"{inst['tag']}_real_ref.wav"
    if not path.exists():
        return None
    y, sr = sf.read(path, dtype="float32", always_2d=True)
    y = y.mean(axis=1)
    return y[: int(duration * sr)], sr, path.name


def run_generation(req: GenerateRequest) -> Dict[str, Any]:
    inst = INSTRUMENT_BY_ID.get(req.instrument)
    if inst is None:
        raise HTTPException(422, f"Nhạc cụ không hợp lệ: {req.instrument}")
    prompt = (req.prompt or "").strip() or inst["caption"]
    seed = req.seed if req.seed >= 0 else random.randint(0, 2**31 - 1)
    curve = build_f0_curve(req.f0, req.duration)
    take_id = time.strftime("%Y%m%d-%H%M%S") + "-" + uuid.uuid4().hex[:6]

    # Checkpoint không có bộ điều kiện F0 (run5/run6): mô hình chỉ lo âm sắc; nếu có mục tiêu cao độ thì thêm một bản
    # đã chỉnh cao độ sau khi sinh (PSOLA, xử lý tín hiệu — tách riêng khỏi mô hình), cạnh bản gốc của LoRA.
    retune_after = curve is not None and not ENGINE.status.has_f0_encoder
    plan = []
    if req.mode in ("lora", "compare"):
        plan.append(("lora", "MusicGen-VN · LoRA" + (" + F0" if curve is not None and not retune_after else ""), True))
    if req.mode in ("base", "compare"):
        plan.append(("base", "MusicGen gốc · zero-shot", False))

    variants = []
    for key, label, use_lora in plan:
        audio, sr, elapsed = ENGINE.generate(
            prompt, use_lora=use_lora, duration=req.duration, guidance_scale=req.cfg_scale,
            # top_p = 1.0 nghĩa là tắt nucleus sampling; luôn giữ top_k = 250 như mặc định của MusicGen.
            # (T=0.85 + top_p=0.92 làm LoRA rơi vào mã im lặng: âm thanh tắt dần −16 dB.)
            temperature=req.temperature, top_p=None if req.top_p >= 1.0 else req.top_p, top_k=250, seed=seed,
            target_f0=curve if use_lora else None,
        )
        variants.append({
            "key": key, "label": label,
            "audio_url": _save_wav(audio, sr, f"{take_id}_{inst['id']}_{key}"),
            "elapsed": round(elapsed, 2), "rtf": round(elapsed / req.duration, 2),
            "analysis": analyse(audio, sr),
        })
        if key == "lora" and retune_after:
            t0 = time.perf_counter()
            target = PitchTarget(times=np.arange(len(curve)) / model_engine.FRAME_RATE,
                                 midi=69.0 + 12.0 * np.log2(np.asarray(curve, dtype=float) / 440.0))
            tuned, report = retune(audio, sr, target, instrument=inst["id"], method="auto")
            extra = time.perf_counter() - t0
            variants.append({
                "key": "retuned", "label": f"LoRA + chỉnh cao độ sau khi sinh ({report['method']})",
                "audio_url": _save_wav(tuned, sr, f"{take_id}_{inst['id']}_retuned"),
                "elapsed": round(elapsed + extra, 2), "rtf": round((elapsed + extra) / req.duration, 2),
                "analysis": analyse(tuned, sr),
                "retune": {"method": report["method"], **{k: {m: (None if v != v else round(v, 3)) for m, v in report[k].items()}
                                                           for k in ("before", "after")}},
            })

    if req.mode == "compare":
        ref = _reference_clip(inst, req.duration)
        if ref is not None:
            y, sr, fname = ref
            variants.append({
                "key": "real", "label": "Clip thật · tập huấn luyện",
                "audio_url": f"/api/audio/ref/{fname}", "elapsed": None, "rtf": None,
                "analysis": analyse(y, sr),
            })

    if req.f0.type != "none" and req.mode == "base":
        note = "Mô hình gốc không có nhánh F0 — mục tiêu cao độ bị bỏ qua."
    elif retune_after and req.mode != "base":
        note = ("Mô hình này chỉ học âm sắc. Cao độ được chỉnh sau khi sinh bằng xử lý tín hiệu, không phải mô hình tự sinh: "
                "đàn bầu áp đúng đường cao độ (PSOLA); đàn tranh và sáo trúc chỉ dịch giọng cả clip về nốt mục tiêu "
                "(phase vocoder), vì PSOLA làm mất tiếng gảy/tiếng hơi. Nghe cả hai làn để so sánh.")
    else:
        note = None

    return {
        "id": take_id, "instrument": inst["id"], "instrument_name": inst["name"],
        "prompt": prompt, "seed": seed, "mode": req.mode, "duration": req.duration,
        "params": {"cfg_scale": req.cfg_scale, "temperature": req.temperature, "top_p": req.top_p,
                   "f0": req.f0.model_dump()},
        "f0_target": None if curve is None else [round(float(x), 1) for x in curve],
        "note": note, "device": ENGINE.status.device, "variants": variants,
    }


# ---------------------------------------------------------------------------
# FastAPI app
# ---------------------------------------------------------------------------

@asynccontextmanager
async def lifespan(_: FastAPI):
    model_engine.warmup_async()   # load in background so the UI is reachable immediately
    yield


app = FastAPI(title="MusicGen-VN Studio", version="2.0.0", lifespan=lifespan)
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
    if "fc1|fc2" in targets:
        names.append("FFN (fc1/fc2)")
    return names or [targets]


@app.get("/api/status")
async def status():
    s, a = ENGINE.status, ENGINE.arch
    if a["arch"] == "run3" and not a.get("USE_F0", True):
        f0_mode = "không (chỉ âm sắc); cao độ chỉnh sau khi sinh bằng PSOLA"
    elif a["arch"] == "run3":
        f0_mode = "FiLM + token cao độ trong cross-attention" if a.get("F0_CROSS_ATTN") else "FiLM"
    else:
        f0_mode = "FiLM"
    return {
        "state": s.state, "message": s.message, "device": s.device, "dtype": s.dtype,
        "load_seconds": s.load_seconds, "has_f0_encoder": s.has_f0_encoder,
        "lora_tensors": s.lora_tensors, "trainable_params": s.trainable_params,
        "checkpoint": f"{a.get('run', a['arch'])}/{Path(s.checkpoint).name}", "checkpoint_mb": s.checkpoint_mb,
        "base_model": model_engine.MODEL_ID,
        "lora": {"r": a["LORA_R"], "alpha": a["LORA_ALPHA"], "targets": _readable_targets(a["LORA_TARGETS"])},
        "f0_mode": f0_mode, "arch": a["arch"],
        "sample_rate": ENGINE.sampling_rate,
    }


@app.post("/api/load")
async def load():
    if ENGINE.status.state in ("idle", "error"):
        ENGINE.status.state = "idle"
        model_engine.warmup_async()
    return await status()


@app.get("/api/presets")
async def presets():
    return {"instruments": INSTRUMENTS, "presets": PRESETS}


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


@app.get("/api/audio/ref/{name}")
async def reference_audio(name: str):
    if not AUDIO_NAME_RE.match(name):
        raise HTTPException(400, "Tên file không hợp lệ")
    path = REFERENCE_DIR / name
    if not path.is_file():
        raise HTTPException(404, "Không tìm thấy")
    return FileResponse(path, media_type="audio/wav")


@app.get("/api/audio/{name}")
async def audio(name: str):
    if not AUDIO_NAME_RE.match(name):
        raise HTTPException(400, "Tên file không hợp lệ")
    path = STUDIO_OUT_DIR / name
    if not path.is_file():
        raise HTTPException(404, "Không tìm thấy")
    return FileResponse(path, media_type="audio/wav", filename=name)
