"""
model_engine.py — Inference engine for MusicGen-VN Web Studio.

Supports two checkpoint architectures, detected automatically:

- run3 layout (used by run3, run4, run5a; `checkpoints/<run>/musicgen_vn_lora_best.pt` + `.json`): rebuilt from
  the JSON config saved by the training notebook — LoRA on the configured target modules/rank (alpha = 2r),
  `F0Conditioner` (3×Conv1D+GELU+LayerNorm) as PEFT `modules_to_save`, FiLM on every decoder layer plus
  pitch tokens appended to the cross-attention memory. "No pitch target" = all-zero grid (as in training).
- run2 (legacy, `checkpoints/musicgen_vn_lora.pt`): `F0TrajectoryEncoder` + LoRA r=16 on q/k/v, FiLM only.

The architecture code MUST stay in sync with the notebooks, otherwise the checkpoint weights won't map 1:1
(loading fails loudly on unexpected or missing keys).
"""
from __future__ import annotations

import json
import os
import threading
import time
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Callable, Dict, List, Optional, Sequence, Tuple, Union

import numpy as np

REPO_ROOT = Path(__file__).resolve().parents[2]
CHECKPOINT_DIR = Path(os.environ.get("MUSICGEN_VN_CKPT_DIR", REPO_ROOT / "checkpoints"))
MODEL_ID = os.environ.get("MUSICGEN_VN_BASE_MODEL", "facebook/musicgen-small")
FRAME_RATE = 50          # EnCodec 32 kHz -> 50 frames / second


def resolve_checkpoint() -> Path:
    """MUSICGEN_VN_CKPT (file) > checkpoints/run5a/… > run4 > run3 > checkpoints/musicgen_vn_lora.pt (run2)."""
    if os.environ.get("MUSICGEN_VN_CKPT"):
        return Path(os.environ["MUSICGEN_VN_CKPT"])
    for run in ("run5a", "run4", "run3"):
        candidate = CHECKPOINT_DIR / run / "musicgen_vn_lora_best.pt"
        if candidate.exists():
            return candidate
    return CHECKPOINT_DIR / "musicgen_vn_lora.pt"


CHECKPOINT_FILE = resolve_checkpoint()

# Instrument names exactly as used in run3 captions (src/preprocess/instruments.py caption_names[0]).
INSTRUMENT_NAMES: Dict[str, str] = {
    "dan_bau": "the Vietnamese dan bau, a traditional single-string zither (monochord)",
    "dan_tranh": "the Vietnamese dan tranh, a traditional zither with many strings",
    "sao_truc": "the Vietnamese sao truc, a traditional bamboo flute",
}
# Fixed run1/run2 training captions.
INSTRUMENT_CAPTIONS: Dict[str, str] = {k: f"A recording of {v}." for k, v in INSTRUMENT_NAMES.items()}

F0Spec = Union[None, float, Sequence[float]]

RUN2_DEFAULTS = {"arch": "run2", "run": "run2", "LORA_R": 16, "LORA_ALPHA": 32, "LORA_TARGETS": ["q_proj", "v_proj", "k_proj"],
                 "F0_EPS": 0.05, "F0_CHANNELS": 64}


def default_caption(instrument: str, arch: str) -> str:
    """Prompt in the style the checkpoint was trained on."""
    if arch == "run3":
        return f"A solo recording of {INSTRUMENT_NAMES[instrument]}."
    return INSTRUMENT_CAPTIONS[instrument]


def load_arch_config(ckpt: Path) -> Dict[str, Any]:
    meta = ckpt.with_suffix(".json")
    if meta.exists():
        data = json.loads(meta.read_text(encoding="utf-8"))
        cfg = data.get("config", {})
        # run3, run4, run5a dùng cùng kiến trúc F0Conditioner; chỉ khác dữ liệu, tăng cường, số epoch.
        if data.get("run") in ("run3", "run4", "run5a") or "lora_target_modules" in data:
            rank = int(cfg["LORA_R"])
            return {"arch": "run3", "run": data.get("run", "run3"), "LORA_R": rank,
                    "LORA_ALPHA": int(data.get("lora_alpha", 2 * rank)),
                    "LORA_TARGETS": data["lora_target_modules"],
                    "F0_FILM": bool(cfg.get("F0_FILM", True)), "F0_CROSS_ATTN": bool(cfg.get("F0_CROSS_ATTN", False)),
                    "F0_EPS": float(cfg["F0_EPS"]), "F0_CHANNELS": int(cfg["F0_CHANNELS"]),
                    "F0_TOKEN_STRIDE": int(cfg.get("F0_TOKEN_STRIDE", 4)), "F0_LOOKAHEAD": int(cfg.get("F0_LOOKAHEAD", 0)),
                    "F0_SPLINE_MAX_GAP": int(cfg.get("F0_SPLINE_MAX_GAP", 0)),
                    "TEMPERATURE": cfg.get("TEMPERATURE"), "TOP_P": cfg.get("TOP_P"),
                    "GUIDANCE_SCALE": cfg.get("GUIDANCE_SCALE"),
                    "DATASET_REVISION": cfg.get("HF_DATASET_REVISION")}
    return dict(RUN2_DEFAULTS)


# ---------------------------------------------------------------------------
# Architectures (copied from the notebooks)
# ---------------------------------------------------------------------------

def _run2_encoder_cls():
    import torch
    import torch.nn as nn

    class F0TrajectoryEncoder(nn.Module):
        """run2: (B,T,2) = [log1p(f0) if voiced else 0, voiced] -> FiLM (scale, shift)."""

        def __init__(self, hidden_size: int, channels: int, eps: float):
            super().__init__()
            self.eps = eps
            self.net = nn.Sequential(
                nn.Conv1d(2, channels, kernel_size=5, padding=2), nn.GELU(),
                nn.Conv1d(channels, channels, kernel_size=5, padding=2), nn.GELU(),
            )
            self.to_scale = nn.Conv1d(channels, hidden_size, kernel_size=1)
            self.to_shift = nn.Conv1d(channels, hidden_size, kernel_size=1)

        def forward(self, f0_grid):
            x = self.net(f0_grid.transpose(1, 2))
            scale = 1.0 + torch.tanh(self.to_scale(x)) * self.eps
            shift = self.to_shift(x) * self.eps
            return (scale.transpose(1, 2), shift.transpose(1, 2)), None

    return F0TrajectoryEncoder


def _run3_conditioner_cls():
    import torch
    import torch.nn as nn

    class ChannelLayerNorm(nn.Module):
        def __init__(self, channels):
            super().__init__()
            self.norm = nn.LayerNorm(channels)

        def forward(self, x):
            return self.norm(x.transpose(1, 2)).transpose(1, 2)

    class F0Conditioner(nn.Module):
        """run3: 3×(Conv1D k=5 + GELU + LayerNorm) -> FiLM (B,T,H) and pitch tokens (B,T/stride,H)."""

        def __init__(self, hidden, channels, eps, film=True, cross=False, stride=4, n_frames=200):
            super().__init__()
            self.eps, self.film, self.cross = eps, film, cross
            layers, c_in = [], 2
            for _ in range(3):
                layers += [nn.Conv1d(c_in, channels, 5, padding=2), nn.GELU(), ChannelLayerNorm(channels)]
                c_in = channels
            self.net = nn.Sequential(*layers)
            if film:
                self.to_scale = nn.Conv1d(channels, hidden, 1)
                self.to_shift = nn.Conv1d(channels, hidden, 1)
            if cross:
                self.pool = nn.Conv1d(channels, channels, stride, stride=stride)
                self.to_tokens = nn.Linear(channels, hidden)
                self.pos = nn.Parameter(torch.zeros(n_frames // stride, hidden))

        def forward(self, grid, lookahead=0):
            x = self.net(grid.transpose(1, 2))
            film = tokens = None
            if self.film:
                xf = x
                if lookahead:
                    xf = torch.cat([x[:, :, lookahead:], x[:, :, -1:].expand(-1, -1, lookahead)], dim=2)
                scale = 1.0 + torch.tanh(self.to_scale(xf)) * self.eps
                shift = self.to_shift(xf) * self.eps
                film = (scale.transpose(1, 2), shift.transpose(1, 2))
            if self.cross:
                t = self.to_tokens(self.pool(x).transpose(1, 2))
                n = min(t.shape[1], self.pos.shape[0])
                tokens = t[:, :n] + self.pos[:n].unsqueeze(0)
            return film, tokens

    return F0Conditioner


def _set_f0(model, film, tokens) -> None:
    model._f0_film, model._f0_tokens, model._f0_pos = film, tokens, 0


def _clear_f0(model) -> None:
    model._f0_film = model._f0_tokens = model._f0_slice = None
    model._f0_pos = 0


def _register_f0_hooks(model, cross: bool) -> None:
    import torch

    if getattr(model, "_f0_hooks", False):
        return
    base = model.decoder.get_base_model() if hasattr(model.decoder, "get_base_model") else model.decoder
    decoder, layers = base.model.decoder, base.model.decoder.layers

    def slice_pre(module, args, kwargs):
        film = getattr(model, "_f0_film", None)
        if film is None:
            model._f0_slice = None
            return
        hs = kwargs.get("hidden_states", args[0] if args else None)
        scale, shift = film
        ratio = hs.shape[0] // scale.shape[0]           # CFG doubles the batch
        if ratio > 1:
            scale, shift = scale.repeat(ratio, 1, 1), shift.repeat(ratio, 1, 1)
        idx = torch.clamp(torch.arange(model._f0_pos, model._f0_pos + hs.shape[1], device=scale.device),
                          max=scale.shape[1] - 1)
        model._f0_slice = (scale[:, idx], shift[:, idx])
        model._f0_pos += hs.shape[1]

    def film_hook(module, args, kwargs, output):
        sl = getattr(model, "_f0_slice", None)
        is_tuple = isinstance(output, tuple)
        hidden = output[0] if is_tuple else output
        if sl is None or hidden.shape[:2] != sl[0].shape[:2]:
            return output
        hidden = sl[0].to(hidden.dtype) * hidden + sl[1].to(hidden.dtype)
        return (hidden,) + tuple(output[1:]) if is_tuple else hidden

    def cross_pre(module, args, kwargs):
        tokens = getattr(model, "_f0_tokens", None)
        enc = kwargs.get("encoder_hidden_states")
        if tokens is None or enc is None:
            return None
        ratio = enc.shape[0] // tokens.shape[0]
        tok = tokens.repeat(ratio, 1, 1) if ratio > 1 else tokens
        mask = kwargs.get("encoder_attention_mask")
        if mask is None:
            mask = torch.ones(enc.shape[:2], dtype=torch.long, device=enc.device)
        kwargs["encoder_hidden_states"] = torch.cat([enc, tok.to(enc.dtype)], dim=1)
        kwargs["encoder_attention_mask"] = torch.cat(
            [mask, torch.ones(tok.shape[:2], dtype=mask.dtype, device=mask.device)], dim=1)
        return args, kwargs

    layers[0].register_forward_pre_hook(slice_pre, with_kwargs=True)
    for layer in layers:
        layer.register_forward_hook(film_hook, with_kwargs=True)
    if cross:
        decoder.register_forward_pre_hook(cross_pre, with_kwargs=True)
    model._f0_hooks = True


def _step_counter(on_step: Callable[[int, int], None], total: int):
    """A no-op logits processor that reports progress: generate() calls it once per decoder step
    (verified on transformers 5.19 with CFG and batch > 1)."""
    from transformers import LogitsProcessor, LogitsProcessorList

    class StepCounter(LogitsProcessor):
        def __init__(self):
            self.step = 0

        def __call__(self, input_ids, scores):
            self.step += 1
            on_step(self.step, total)
            return scores

    return LogitsProcessorList([StepCounter()])


def run2_grid(f0_hz: np.ndarray) -> np.ndarray:
    voiced = (f0_hz > 0).astype(np.float32)
    log_f0 = np.where(voiced > 0, np.log1p(np.maximum(f0_hz, 0)), 0.0).astype(np.float32)
    return np.stack([log_f0, voiced], axis=-1)


def run3_grid(f0_hz: np.ndarray, max_gap: int) -> np.ndarray:
    """Semitone grid [(midi-60)/12 if voiced, voiced]; short unvoiced gaps (≤ max_gap frames) filled by cubic spline."""
    c = np.asarray(f0_hz, dtype=np.float64)
    voiced = c > 0
    midi = np.zeros(len(c))
    midi[voiced] = 69 + 12 * np.log2(c[voiced] / 440.0)
    idx = np.flatnonzero(voiced)
    if max_gap and len(idx) >= 4:
        from scipy.interpolate import CubicSpline
        spline = CubicSpline(idx, midi[idx])
        for g in np.flatnonzero(np.diff(idx) > 1):
            a, b = idx[g], idx[g + 1]
            if b - a - 1 <= max_gap:
                fill = np.arange(a + 1, b)
                midi[fill] = spline(fill)
                voiced[fill] = True
    return np.stack([np.where(voiced, (midi - 60.0) / 12.0, 0.0), voiced.astype(np.float64)], axis=-1).astype(np.float32)


# ---------------------------------------------------------------------------
# Engine
# ---------------------------------------------------------------------------

@dataclass
class EngineStatus:
    state: str = "idle"              # idle | loading | ready | error
    message: str = "Chưa nạp mô hình"
    device: Optional[str] = None
    dtype: Optional[str] = None
    load_seconds: Optional[float] = None
    has_f0_encoder: bool = False
    lora_tensors: int = 0
    trainable_params: int = 0
    checkpoint: str = str(CHECKPOINT_FILE)
    checkpoint_mb: Optional[float] = None
    arch: Dict[str, Any] = field(default_factory=dict)


class MusicGenVNEngine:
    def __init__(self) -> None:
        self.model = None
        self.processor = None
        self.device = None
        self.dtype = None
        self.sampling_rate = 32_000
        self.arch = load_arch_config(CHECKPOINT_FILE)
        self.status = EngineStatus(arch=self.arch)
        if CHECKPOINT_FILE.exists():
            self.status.checkpoint_mb = round(CHECKPOINT_FILE.stat().st_size / 1024 ** 2, 2)
        self._load_lock = threading.Lock()
        self._gen_lock = threading.Lock()

    def default_caption(self, instrument: str) -> str:
        return default_caption(instrument, self.arch["arch"])

    # ---------------- loading ----------------
    def _pick_device(self):
        import torch

        mps_ok = getattr(torch.backends, "mps", None) is not None and torch.backends.mps.is_available()
        forced = os.environ.get("MUSICGEN_VN_DEVICE", "").strip().lower()
        if forced in ("cpu", "cuda", "mps"):
            if (forced == "cuda" and not torch.cuda.is_available()) or (forced == "mps" and not mps_ok):
                forced = "cpu"
            dev = torch.device(forced)
        elif torch.cuda.is_available():
            free_b, _ = torch.cuda.mem_get_info(0)
            # musicgen-small in fp16 needs ~1.2 GB peak; below ~1.3 GB free use CPU.
            dev = torch.device("cuda") if free_b / 1024 ** 3 >= 1.3 else torch.device("cpu")
        elif mps_ok:
            # Apple Silicon (đo trên M2 Pro): ~5 s cho 4 s âm thanh, 4 bản một lượt ~8 s; CPU ~22 s cho 1 bản.
            dev = torch.device("mps")
        else:
            dev = torch.device("cpu")
        # fp16 chỉ trên CUDA; MPS giữ fp32 (fp16 nhanh hơn ~20% nhưng chưa kiểm chất lượng).
        dtype = torch.float16 if dev.type == "cuda" else torch.float32
        return dev, dtype

    def load(self) -> EngineStatus:
        with self._load_lock:
            if self.status.state == "ready":
                return self.status
            self.status.state, self.status.message = "loading", "Đang nạp facebook/musicgen-small…"
            t0 = time.perf_counter()
            try:
                self._load_impl()
            except Exception as exc:  # noqa: BLE001 — surface any failure to the UI
                self.model = None
                self.status.state = "error"
                self.status.message = f"{type(exc).__name__}: {exc}"
                return self.status
            self.status.load_seconds = round(time.perf_counter() - t0, 1)
            self.status.state = "ready"
            self.status.message = "Mô hình sẵn sàng"
            return self.status

    def _load_impl(self) -> None:
        import torch
        from peft import LoraConfig, get_peft_model
        from transformers import AutoProcessor, MusicgenForConditionalGeneration

        if not CHECKPOINT_FILE.exists():
            raise FileNotFoundError(f"Không tìm thấy checkpoint: {CHECKPOINT_FILE}")
        a = self.arch
        device, dtype = self._pick_device()
        processor = AutoProcessor.from_pretrained(MODEL_ID)
        model = MusicgenForConditionalGeneration.from_pretrained(MODEL_ID, torch_dtype=torch.float32)
        if model.config.decoder.decoder_start_token_id is None:
            model.config.decoder.decoder_start_token_id = model.config.decoder.bos_token_id
        for p in model.parameters():
            p.requires_grad = False

        self.status.message = f"Đang gắn LoRA ({a['arch']}) và nạp checkpoint…"
        state = torch.load(CHECKPOINT_FILE, map_location="cpu", weights_only=True)
        hidden = model.config.decoder.hidden_size
        if a["arch"] == "run3":
            attr = "f0_conditioner"
            model.decoder.f0_conditioner = _run3_conditioner_cls()(
                hidden, a["F0_CHANNELS"], a["F0_EPS"], film=a["F0_FILM"], cross=a["F0_CROSS_ATTN"],
                stride=a["F0_TOKEN_STRIDE"])
        else:
            attr = "f0_encoder"
            if any("f0_encoder" in k for k in state):
                model.decoder.f0_encoder = _run2_encoder_cls()(hidden, a["F0_CHANNELS"], a["F0_EPS"])
        has_f0 = any(attr in k for k in state)
        cfg = LoraConfig(r=a["LORA_R"], lora_alpha=a["LORA_ALPHA"], target_modules=a["LORA_TARGETS"],
                         lora_dropout=0.05, bias="none", modules_to_save=[attr] if has_f0 else None)
        model.decoder = get_peft_model(model.decoder, cfg)

        res = model.decoder.load_state_dict(state, strict=False)
        if res.unexpected_keys:
            raise RuntimeError(f"Checkpoint có key lạ (kiến trúc lệch notebook): {res.unexpected_keys[:3]}")
        expected = {k for k in model.decoder.state_dict() if "lora_" in k or attr in k}
        missing = sorted(expected - set(state))
        if missing:
            raise RuntimeError(f"Checkpoint thiếu {len(missing)} tensor LoRA/F0, ví dụ {missing[:2]}")

        if has_f0:
            _register_f0_hooks(model, cross=a["arch"] == "run3" and a.get("F0_CROSS_ATTN", False))
        _clear_f0(model)
        model.to(device=device, dtype=dtype)
        model.eval()

        self.model, self.processor, self._f0_attr = model, processor, attr
        self.device, self.dtype = device, dtype
        self.sampling_rate = int(model.config.audio_encoder.sampling_rate)
        self.status.device = str(device) + (f" ({torch.cuda.get_device_name(0)})" if device.type == "cuda"
                                            else " (Apple GPU)" if device.type == "mps" else "")
        self.status.dtype = str(dtype).replace("torch.", "")
        self.status.has_f0_encoder = has_f0
        self.status.lora_tensors = sum(1 for k in state if "lora_" in k)
        self.status.trainable_params = int(sum(v.numel() for k, v in state.items()
                                               if "lora_" in k or "modules_to_save" in k))

    def ensure_loaded(self) -> None:
        if self.status.state != "ready":
            self.load()
        if self.status.state != "ready":
            raise RuntimeError(self.status.message)

    # ---------------- inference ----------------
    def _contour(self, target_f0: F0Spec, frames: int) -> np.ndarray:
        if target_f0 is None:
            return np.zeros(frames, dtype=np.float32)
        if np.isscalar(target_f0):
            return np.full(frames, float(target_f0), dtype=np.float32)
        src = np.asarray(target_f0, dtype=np.float32)
        return np.interp(np.linspace(0, 1, frames), np.linspace(0, 1, len(src)), src).astype(np.float32)

    def _conditioning(self, target_f0: F0Spec, frames: int):
        import torch

        a = self.arch
        contour = self._contour(target_f0, frames)
        grid = run3_grid(contour, a["F0_SPLINE_MAX_GAP"]) if a["arch"] == "run3" else run2_grid(contour)
        grid_t = torch.tensor(grid, dtype=self.dtype, device=self.device).unsqueeze(0)
        module = getattr(self.model.decoder, self._f0_attr)
        if a["arch"] == "run3":
            return module(grid_t, lookahead=a["F0_LOOKAHEAD"])
        return module(grid_t)

    def generate_batch(
        self,
        prompt: str,
        n: int = 1,
        *,
        use_lora: bool = True,
        duration: float = 4.0,
        guidance_scale: float = 3.5,
        temperature: float = 1.0,
        top_p: Optional[float] = None,
        top_k: Optional[int] = 250,
        seed: int = 0,
        target_f0: F0Spec = None,
        on_step: Optional[Callable[[int, int], None]] = None,
    ) -> Tuple[List[np.ndarray], int, float]:
        """n samples of one prompt in one batch. Return ([audio float32 mono] * n, sample_rate, elapsed_seconds).

        Sample i depends on the whole batch (one seed per call), so (seed, n, i) reproduces a clip, not (seed, i).
        on_step(step, total) is called after every decoder step (one step = one frame of all 4 codebooks,
        shifted by the delay pattern), so total = frames + 3.
        """
        import torch

        self.ensure_loaded()
        model, processor = self.model, self.processor
        n = max(1, int(n))
        frames = int(round(duration * FRAME_RATE))
        max_tokens = frames + model.config.decoder.num_codebooks - 1   # + (K-1) delay steps

        with self._gen_lock:
            t0 = time.perf_counter()
            _clear_f0(model)
            try:
                # run3 layout was trained with "no target" = zero grid, so it always gets conditioning;
                # run2 only when a target is given (it never saw a zero grid). The hooks repeat the (1, T, H)
                # conditioning over the batch (and over CFG's doubled batch).
                if use_lora and self.status.has_f0_encoder and (self.arch["arch"] == "run3" or target_f0 is not None):
                    with torch.no_grad():
                        film, tokens = self._conditioning(target_f0, frames)
                    _set_f0(model, film, tokens)
                inputs = processor(text=[prompt] * n, padding=True, return_tensors="pt").to(self.device)
                torch.manual_seed(int(seed))
                if self.device.type == "cuda":
                    torch.cuda.manual_seed_all(int(seed))
                gen_kwargs = dict(max_new_tokens=max_tokens, do_sample=True, guidance_scale=guidance_scale,
                                  temperature=temperature)
                if top_p is not None:
                    gen_kwargs["top_p"] = top_p
                if top_k is not None:
                    gen_kwargs["top_k"] = top_k
                if on_step is not None:
                    gen_kwargs["logits_processor"] = _step_counter(on_step, max_tokens)
                with torch.no_grad():
                    if use_lora:
                        audio_values = model.generate(**inputs, **gen_kwargs)
                    else:
                        with model.decoder.disable_adapter():
                            audio_values = model.generate(**inputs, **gen_kwargs)
            finally:
                _clear_f0(model)
            elapsed = time.perf_counter() - t0

        target = int(round(duration * self.sampling_rate))
        clips = []
        for audio in audio_values[:, 0].detach().float().cpu().numpy():
            audio = audio[:target] if len(audio) >= target else np.pad(audio, (0, target - len(audio)))
            clips.append(audio.astype(np.float32))
        return clips, self.sampling_rate, elapsed

    def generate(self, prompt: str, **kwargs) -> Tuple[np.ndarray, int, float]:
        """One sample. Return (audio float32 mono, sample_rate, elapsed_seconds)."""
        clips, sr, elapsed = self.generate_batch(prompt, 1, **kwargs)
        return clips[0], sr, elapsed


ENGINE = MusicGenVNEngine()


def warmup_async() -> None:
    """Start loading the model in a background thread (server start-up)."""
    threading.Thread(target=ENGINE.load, name="musicgen-vn-load", daemon=True).start()
