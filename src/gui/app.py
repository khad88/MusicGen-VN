"""
app.py — FastAPI backend for MusicGen-VN Web Studio.

All audio comes from the real model (`model_engine.py`: facebook/musicgen-small + the LoRA checkpoint it
resolves, run7 by default). There is no synthetic fallback: if the model can't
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
import json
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
from preprocess.captions import _sentence                        # noqa: E402  (cùng cách đặt câu với dataset)
from preprocess.instruments import INSTRUMENTS as INSTRUMENT_META  # noqa: E402
from preprocess.pitch_features import onset_rate                 # noqa: E402

BASE_DIR = Path(__file__).resolve().parent
TEMPLATES_DIR = BASE_DIR / "templates"
STATIC_DIR = BASE_DIR / "static"
REPO_ROOT = BASE_DIR.parents[1]
# Clip thật để so sánh: chọn từ tập test bằng src/gui/make_reference_clips.py (outputs/lora_inference cũ là file tạm).
REFERENCE_DIR = REPO_ROOT / "outputs" / "studio_refs"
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

# Gợi ý nhanh theo những gì phép đo cho thấy mô hình làm được: so với mô hình gốc + clip thật (âm sắc nhạc cụ),
# và độ sáng (run7 bám ở cả 3 nhạc cụ). Không có gợi ý cao độ: mô hình không điều khiển được.
PRESETS: List[Dict[str, Any]] = []
for _inst, _seed in (("dan_bau", 7), ("dan_tranh", 2), ("sao_truc", 1)):
    PRESETS += [
        {"label": "So với mô hình gốc và tiếng thật", "instrument": _inst, "mode": "compare", "attrs": {},
         "cfg_scale": 3.5, "temperature": 1.0, "seed": _seed},
        {"label": "Tiếng ấm và tiếng sáng", "instrument": _inst, "mode": "pair", "attrs": {},
         "cfg_scale": 3.5, "temperature": 1.0, "seed": _seed + 10},
    ]
PRESETS.append({"label": "Thổi nhanh", "instrument": "sao_truc", "mode": "lora", "attrs": {"pace": "fast"},
                "cfg_scale": 3.5, "temperature": 1.0, "seed": 5})

# Mức mô hình (run7) bám theo từng thuộc tính trong câu mô tả, đo trên Kaggle (notebooks/eval_attribute_control.ipynb, CFG 3.5,
# 32 cặp câu trái nghĩa cùng seed mỗi nhạc cụ, đặc trưng đo trên audio sinh ra): win rate = xác suất clip sinh với giá trị
# "cao" có số đo cao hơn clip sinh với giá trị "thấp"; 0.5 = không bám. sig = kiểm định dấu p < 0.05.
# Nguồn: outputs/kaggle_eval_attr_run7/outputs/eval_attr_run7/attr_control_run7.json. Đo lại thì cập nhật bảng này.
ATTR_CONTROL: Dict[str, Dict[str, Dict[str, Any]]] = {
    "brightness":     {"dan_bau": {"win": 0.84, "sig": True}, "dan_tranh": {"win": 1.00, "sig": True},
                       "sao_truc": {"win": 0.91, "sig": True,
                                    "note": "Với sáo trúc, clip \"sáng\" phần lớn được thổi cao hơn khoảng 2 bán cung; "
                                            "bỏ ảnh hưởng cao độ thì chênh lệch âm sắc không còn rõ."}},
    "pace":           {"dan_bau": {"win": 0.44, "sig": False}, "dan_tranh": {"win": 0.59, "sig": False},
                       "sao_truc": {"win": 0.70, "sig": True}},
    "vibrato":        {"dan_bau": {"win": 0.56, "sig": False}, "dan_tranh": {"win": 0.44, "sig": False},
                       "sao_truc": {"win": 0.55, "sig": False}},
    "pitch_register": {"dan_bau": {"win": 0.47, "sig": False}, "dan_tranh": {"win": 0.66, "sig": True},
                       "sao_truc": {"win": 0.53, "sig": False}},
    "dynamics":       {"dan_bau": {"win": 0.41, "sig": False}, "dan_tranh": {"win": 0.47, "sig": False},
                       "sao_truc": {"win": 0.56, "sig": False}},
    "contour":        {"dan_bau": {"win": 0.62, "sig": False}, "dan_tranh": {"win": 0.47, "sig": False},
                       "sao_truc": {"win": 0.59, "sig": False}},
    "phrase":         {"dan_bau": {"win": 0.31, "sig": False}, "dan_tranh": {"win": 0.45, "sig": False},
                       "sao_truc": {"win": 0.56, "sig": False}},
}

# Kết quả run7 trên tập test (người chơi chưa gặp), hiện ở màn hình đầu và phần Thông tin mô hình.
# Nguồn: outputs/kaggle_run7_attr/outputs/run7/metrics.json và attr_control_run7.json.
EVAL_SUMMARY = [
    ["Nhận đúng nhạc cụ (Top-1, CLAP)", "đàn bầu 0,99 · đàn tranh 1,00 · sáo trúc 1,00 (mô hình gốc: 0,03 · 0,61 · 0,89)"],
    ["FAD-CLAP so với clip thật (thấp = giống hơn)", "đàn bầu 0,50 · đàn tranh 0,37 · sáo trúc 0,26 (mô hình gốc: 0,71 · 0,69 · 0,41)"],
    ["Bám câu \"bright / mellow\" (win rate)", "đàn bầu 0,84 · đàn tranh 1,00 · sáo trúc 0,91 (run6: 0,56 · 0,88 · 0,47; mô hình gốc: 0,72)"],
    ["Điều khiển cao độ", "không: mô hình tự chọn cao độ (nhánh F0 ở run2–run4 bị mô hình bỏ qua)"],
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
    mode: Literal["lora", "base", "compare"] = "lora"   # "cặp sáng/ấm" = 2 lần gọi "lora" cùng seed (phía giao diện)
    duration: float = Field(4.0, ge=1.0, le=8.0)
    cfg_scale: float = Field(3.5, ge=1.0, le=8.0)
    temperature: float = Field(1.0, ge=0.3, le=1.5)
    top_p: float = Field(1.0, ge=0.5, le=1.0)
    seed: int = Field(-1, ge=-1, le=2**31 - 1)
    f0: F0Request = Field(default_factory=F0Request)


class CaptionRequest(BaseModel):
    instrument: str = "dan_bau"
    phrase: Optional[Literal["melodic", "few_notes", "single_note"]] = None
    contour: Optional[Literal["rising", "falling", "winding", "steady"]] = None
    pitch_register: Optional[Literal["low", "middle", "high"]] = None   # "register" trùng thuộc tính của BaseModel
    pace: Optional[Literal["slow", "moderate", "fast"]] = None
    vibrato: bool = False
    brightness: Optional[Literal["mellow", "bright"]] = None
    dynamics: Optional[Literal["soft", "strong"]] = None


# Câu âm sắc của run6/run7 (hier_caption trong notebook): dạng câu gặp nhiều nhất lúc train.
TIMBRE_WORDS = {"mellow": "a warm, mellow tone", "bright": "a bright, clear tone"}


def compose_caption(c: CaptionRequest) -> Dict[str, str]:
    """Ghép câu mô tả đúng từ vựng lúc huấn luyện run6/run7.

    Chỉ chọn âm sắc / rung -> dạng "A solo recording of X, a warm, mellow tone, with vibrato." (dạng gặp nhiều nhất).
    Có chọn kiểu câu nhạc / hướng / âm vực / tốc độ / độ mạnh -> dạng câu thuộc tính của dataset (preprocess/captions.py). Âm vực, tốc độ, độ sáng là tương đối trong từng nhạc cụ (tam phân vị).
    """
    if c.instrument not in INSTRUMENT_META:
        raise HTTPException(422, f"Nhạc cụ không hợp lệ: {c.instrument}")
    name = INSTRUMENT_META[c.instrument]["caption_names"][0]
    if not (c.phrase or c.contour or c.pitch_register or c.pace or c.dynamics):
        parts = [f"A solo recording of {name}"]
        if c.brightness:
            parts.append(TIMBRE_WORDS[c.brightness])
        if c.vibrato:
            parts.append("with vibrato")
        return {"caption": ", ".join(parts) + ".", "style": "timbre"}
    if c.phrase == "single_note":
        core = "a single sustained note"
    elif c.phrase or c.contour:
        body = "phrase of a few notes" if c.phrase == "few_notes" else "melodic phrase"
        core = f"a {c.contour} {body}" if c.contour else f"a {body}"
    else:
        core = None
    mods = []
    if c.pitch_register:
        mods.append(f"in the {c.pitch_register} register")
    if c.pace and c.phrase != "single_note":
        mods.append(f"at a {c.pace} pace")
    if c.vibrato:
        mods.append("with vibrato")
    if c.brightness:
        mods.append(f"with a {c.brightness} tone")
    if c.dynamics:
        mods.append({"soft": "played softly", "strong": "played strongly"}[c.dynamics])
    return {"caption": _sentence(0, name, core, mods), "style": "dataset"}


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
    # Độ sáng: spectral centroid trung bình, cùng tham số với lúc gán nhãn dataset (n_fft 2048, hop 512).
    centroid = float(np.mean(librosa.feature.spectral_centroid(y=audio, sr=sr, n_fft=2048, hop_length=512)))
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
        "centroid_hz": round(centroid, 1),
        "onset_rate": round(onset_rate(audio, sr), 2),   # cùng cách đo với nhãn tốc độ của dataset
        "duration": round(len(audio) / sr, 2),
    }


def _save_wav(audio: np.ndarray, sr: int, stem: str) -> str:
    name = f"{stem}.wav"
    sf.write(STUDIO_OUT_DIR / name, audio, sr, subtype="PCM_16")
    return f"/api/audio/{name}"


def _reference_clip(inst: Dict[str, Any], duration: float, seed: int):
    """Một clip thật của nhạc cụ (đổi theo seed), hoặc None nếu chưa chạy make_reference_clips.py."""
    manifest = REFERENCE_DIR / "refs.json"
    if not manifest.exists():
        return None
    clips = json.loads(manifest.read_text(encoding="utf-8"))["clips"].get(inst["id"]) or []
    if not clips:
        return None
    clip = clips[seed % len(clips)]
    path = REFERENCE_DIR / clip["file"]
    if not path.exists():
        return None
    y, sr = sf.read(path, dtype="float32", always_2d=True)
    y = y.mean(axis=1)
    return y[: int(duration * sr)], sr, clip


def run_generation(req: GenerateRequest) -> Dict[str, Any]:
    inst = INSTRUMENT_BY_ID.get(req.instrument)
    if inst is None:
        raise HTTPException(422, f"Nhạc cụ không hợp lệ: {req.instrument}")
    prompt = (req.prompt or "").strip() or inst["caption"]
    seed = req.seed if req.seed >= 0 else random.randint(0, 2**31 - 1)
    curve = build_f0_curve(req.f0, req.duration)
    take_id = time.strftime("%Y%m%d-%H%M%S") + "-" + uuid.uuid4().hex[:6]

    # Checkpoint mặc định (run7, như run6) không có nhánh F0: mô hình tự chọn cao độ, mục tiêu F0 (nếu có) bị bỏ qua.
    # Giao diện không còn gửi mục tiêu cao độ; trường f0 chỉ giữ cho các checkpoint cũ run2–run4 có nhánh F0.
    f0_ignored = curve is not None and not ENGINE.status.has_f0_encoder
    if f0_ignored:
        curve = None
    plan = []
    if req.mode in ("lora", "compare"):
        plan.append(("lora", "MusicGen-VN · LoRA" + (" + F0" if curve is not None else ""), True))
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

    if req.mode == "compare":
        ref = _reference_clip(inst, req.duration, seed)
        if ref is not None:
            y, sr, clip = ref
            variants.append({
                "key": "real", "label": f"Clip thật · tập test (người chơi chưa gặp khi huấn luyện, nguồn {clip['source_id']})",
                "audio_url": f"/api/audio/ref/{clip['file']}", "elapsed": None, "rtf": None,
                "analysis": analyse(y, sr),
            })

    if f0_ignored:
        note = "Mô hình này không có nhánh cao độ: mục tiêu cao độ bị bỏ qua, mô hình tự chọn cao độ."
    elif req.f0.type != "none" and req.mode == "base":
        note = "Mô hình gốc không có nhánh F0 — mục tiêu cao độ bị bỏ qua."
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
        f0_mode = f"không có ({a.get('run')} chỉ học âm sắc; mô hình tự chọn cao độ)"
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
        "run": a.get("run", a["arch"]),
        "eval": EVAL_SUMMARY if a.get("run") == "run7" else None,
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
    return {"instruments": INSTRUMENTS, "presets": PRESETS, "attr_control": ATTR_CONTROL}


@app.post("/api/caption")
async def caption(req: CaptionRequest):
    return compose_caption(req)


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
