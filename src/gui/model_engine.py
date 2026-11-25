"""
model_engine.py — Real inference engine for MusicGen-VN Web Studio.

Loads `facebook/musicgen-small`, rebuilds the exact decoder layout used in
`notebooks/run2_lora_f0_film.ipynb` (F0TrajectoryEncoder as PEFT `modules_to_save`
+ LoRA r=16/alpha=32 on q/k/v), loads `checkpoints/musicgen_vn_lora.pt`, and
re-registers the FiLM forward hooks so F0(t) conditioning works at inference.

The architecture code below MUST stay in sync with the notebook (Phần 5c), otherwise
the checkpoint's f0_encoder weights won't map 1:1.
"""
from __future__ import annotations

import os
import threading
import time
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Dict, List, Optional, Sequence, Tuple, Union

import numpy as np

REPO_ROOT = Path(__file__).resolve().parents[2]
CHECKPOINT_DIR = Path(os.environ.get("MUSICGEN_VN_CKPT_DIR", REPO_ROOT / "checkpoints"))
CHECKPOINT_FILE = CHECKPOINT_DIR / "musicgen_vn_lora.pt"
MODEL_ID = os.environ.get("MUSICGEN_VN_BASE_MODEL", "facebook/musicgen-small")

FRAME_RATE = 50          # EnCodec 32 kHz -> 50 frames / second
F0_EPS = 0.05            # same as notebook
LORA_R, LORA_ALPHA = 16, 32
LORA_TARGETS = ["q_proj", "v_proj", "k_proj"]

# Fixed training captions (notebook PROMPT_MODE="instrument"). Prompts at inference should
# stay close to these: T5 is English-only and mangles Vietnamese diacritics.
INSTRUMENT_CAPTIONS: Dict[str, str] = {
    "dan_bau": "A recording of the Vietnamese dan bau, a traditional single-string zither (monochord).",
    "dan_tranh": "A recording of the Vietnamese dan tranh, a traditional zither with many strings.",
    "sao_truc": "A recording of the Vietnamese sao truc, a traditional bamboo flute.",
}

F0Spec = Union[None, float, Sequence[float]]


# ---------------------------------------------------------------------------
# Architecture (copied from notebook run2_lora_f0_film, Phần 5c)
# ---------------------------------------------------------------------------

def _build_f0_encoder_cls():
    import torch
    import torch.nn as nn

    class F0TrajectoryEncoder(nn.Module):
        """(B, T, 2) = [log1p(f0) if voiced else 0, voiced] -> FiLM (scale, shift) each (B, T, hidden)."""

        def __init__(self, hidden_size: int, channels: int = 64):
            super().__init__()
            self.net = nn.Sequential(
                nn.Conv1d(2, channels, kernel_size=5, padding=2), nn.GELU(),
                nn.Conv1d(channels, channels, kernel_size=5, padding=2), nn.GELU(),
            )
            self.to_scale = nn.Conv1d(channels, hidden_size, kernel_size=1)
            self.to_shift = nn.Conv1d(channels, hidden_size, kernel_size=1)

        def forward(self, f0_grid: "torch.Tensor"):
            x = self.net(f0_grid.transpose(1, 2))
            scale = 1.0 + torch.tanh(self.to_scale(x)) * F0_EPS
            shift = self.to_shift(x) * F0_EPS
            return scale.transpose(1, 2), shift.transpose(1, 2)

    return F0TrajectoryEncoder


def _set_f0_film(model, scale, shift) -> None:
    model._f0_film_cache = (scale, shift)
    model._f0_pos = 0


def _clear_f0_film(model) -> None:
    model._f0_film_cache = None
    model._f0_pos = 0
    model._f0_slice = None


def _register_f0_film_hooks(model) -> None:
    import torch

    if getattr(model, "_f0_hooks_registered", False):
        return
    base_decoder = model.decoder.get_base_model() if hasattr(model.decoder, "get_base_model") else model.decoder
    layers = base_decoder.model.decoder.layers

    def _slice_pre_hook(module, args, kwargs):
        cache = getattr(model, "_f0_film_cache", None)
        if cache is None:
            model._f0_slice = None
            return
        hidden_states = kwargs.get("hidden_states", args[0] if args else None)
        seq_len = hidden_states.shape[1]
        scale, shift = cache
        batch_ratio = hidden_states.shape[0] // scale.shape[0]   # CFG doubles the batch
        if batch_ratio > 1:
            scale, shift = scale.repeat(batch_ratio, 1, 1), shift.repeat(batch_ratio, 1, 1)
        pos, total = model._f0_pos, scale.shape[1]
        idx = torch.clamp(torch.arange(pos, pos + seq_len, device=scale.device), max=total - 1)
        model._f0_slice = (scale[:, idx, :], shift[:, idx, :])
        model._f0_pos += seq_len

    def _film_hook(module, args, kwargs, output):
        sl = getattr(model, "_f0_slice", None)
        is_tuple = isinstance(output, tuple)
        hidden = output[0] if is_tuple else output
        if sl is None or hidden.shape[1] != sl[0].shape[1] or hidden.shape[0] != sl[0].shape[0]:
            return output
        scale, shift = sl
        hidden = scale.to(hidden.dtype) * hidden + shift.to(hidden.dtype)
        return (hidden,) + tuple(output[1:]) if is_tuple else hidden

    layers[0].register_forward_pre_hook(_slice_pre_hook, with_kwargs=True)
    for layer in layers:
        layer.register_forward_hook(_film_hook, with_kwargs=True)
    model._f0_hooks_registered = True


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
    extra: Dict[str, Any] = field(default_factory=dict)


class MusicGenVNEngine:
    def __init__(self) -> None:
        self.model = None
        self.processor = None
        self.device = None
        self.dtype = None
        self.sampling_rate = 32_000
        self.status = EngineStatus()
        if CHECKPOINT_FILE.exists():
            self.status.checkpoint_mb = round(CHECKPOINT_FILE.stat().st_size / 1024 ** 2, 2)
        self._load_lock = threading.Lock()
        self._gen_lock = threading.Lock()

    # ---------------- loading ----------------
    def _pick_device(self):
        import torch

        forced = os.environ.get("MUSICGEN_VN_DEVICE", "").strip().lower()
        if forced in ("cpu", "cuda"):
            if forced == "cuda" and not torch.cuda.is_available():
                forced = "cpu"
            dev = torch.device(forced)
        elif torch.cuda.is_available():
            free_b, _ = torch.cuda.mem_get_info(0)
            # musicgen-small in fp16 needs ~1.3 GB + activations; below ~1.3 GB free use CPU.
            dev = torch.device("cuda") if free_b / 1024 ** 3 >= 1.3 else torch.device("cpu")
        else:
            dev = torch.device("cpu")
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

        device, dtype = self._pick_device()
        processor = AutoProcessor.from_pretrained(MODEL_ID)
        model = MusicgenForConditionalGeneration.from_pretrained(MODEL_ID, torch_dtype=torch.float32)
        if model.config.decoder.decoder_start_token_id is None:
            model.config.decoder.decoder_start_token_id = model.config.decoder.bos_token_id
        for p in model.parameters():
            p.requires_grad = False

        self.status.message = "Đang gắn LoRA + F0 encoder và nạp checkpoint…"
        state = torch.load(CHECKPOINT_FILE, map_location="cpu", weights_only=True)
        has_f0 = any("f0_encoder" in k for k in state)

        modules_to_save = None
        if has_f0:
            F0Enc = _build_f0_encoder_cls()
            model.decoder.f0_encoder = F0Enc(hidden_size=model.config.decoder.hidden_size)
            modules_to_save = ["f0_encoder"]
        cfg = LoraConfig(r=LORA_R, lora_alpha=LORA_ALPHA, target_modules=LORA_TARGETS,
                         lora_dropout=0.05, bias="none", modules_to_save=modules_to_save)
        model.decoder = get_peft_model(model.decoder, cfg)

        res = model.decoder.load_state_dict(state, strict=False)
        if res.unexpected_keys:
            raise RuntimeError(f"Checkpoint có key lạ (kiến trúc lệch notebook): {res.unexpected_keys[:3]}")
        expected = {k for k in model.decoder.state_dict() if "lora_" in k or "f0_encoder" in k}
        missing = sorted(expected - set(state))
        if missing:
            raise RuntimeError(f"Checkpoint thiếu {len(missing)} tensor LoRA/F0, ví dụ {missing[:2]}")

        if has_f0:
            _register_f0_film_hooks(model)
        _clear_f0_film(model)

        model.to(device=device, dtype=dtype)
        model.eval()

        self.model, self.processor = model, processor
        self.device, self.dtype = device, dtype
        self.sampling_rate = int(model.config.audio_encoder.sampling_rate)
        self.status.device = str(device) + (f" ({torch.cuda.get_device_name(0)})" if device.type == "cuda" else "")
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
    def _f0_grid(self, target_f0: F0Spec, frames: int):
        import torch

        if np.isscalar(target_f0):
            f0_arr = np.full(frames, float(target_f0), dtype=np.float32)
        else:
            src = np.asarray(target_f0, dtype=np.float32)
            f0_arr = np.interp(np.linspace(0, 1, frames), np.linspace(0, 1, len(src)), src).astype(np.float32)
        voiced = (f0_arr > 0).astype(np.float32)
        log_f0 = np.where(voiced > 0, np.log1p(np.maximum(f0_arr, 0)), 0.0).astype(np.float32)
        grid = np.stack([log_f0, voiced], axis=-1)
        return torch.tensor(grid, dtype=self.dtype, device=self.device).unsqueeze(0)

    def generate(
        self,
        prompt: str,
        *,
        use_lora: bool = True,
        duration: float = 4.0,
        guidance_scale: float = 3.5,
        temperature: float = 0.85,
        top_p: float = 0.92,
        seed: int = 0,
        target_f0: F0Spec = None,
    ) -> Tuple[np.ndarray, int, float]:
        """Return (audio float32 mono, sample_rate, elapsed_seconds). Mirrors notebook generate_musicgen_vn()."""
        import torch

        self.ensure_loaded()
        model, processor = self.model, self.processor
        frames = int(round(duration * FRAME_RATE))
        max_tokens = frames + model.config.decoder.num_codebooks - 1   # + (K-1) delay steps

        with self._gen_lock:
            t0 = time.perf_counter()
            _clear_f0_film(model)
            try:
                if use_lora and target_f0 is not None and self.status.has_f0_encoder:
                    with torch.no_grad():
                        scale, shift = model.decoder.f0_encoder(self._f0_grid(target_f0, frames))
                    _set_f0_film(model, scale, shift)
                inputs = processor(text=[prompt], padding=True, return_tensors="pt").to(self.device)
                torch.manual_seed(int(seed))
                if self.device.type == "cuda":
                    torch.cuda.manual_seed_all(int(seed))
                gen_kwargs = dict(max_new_tokens=max_tokens, do_sample=True, guidance_scale=guidance_scale,
                                  temperature=temperature, top_p=top_p)
                with torch.no_grad():
                    if use_lora:
                        audio_values = model.generate(**inputs, **gen_kwargs)
                    else:
                        with model.decoder.disable_adapter():
                            audio_values = model.generate(**inputs, **gen_kwargs)
            finally:
                _clear_f0_film(model)
            elapsed = time.perf_counter() - t0

        audio = audio_values[0, 0].detach().float().cpu().numpy()
        target = int(round(duration * self.sampling_rate))
        audio = audio[:target] if len(audio) >= target else np.pad(audio, (0, target - len(audio)))
        return audio.astype(np.float32), self.sampling_rate, elapsed


ENGINE = MusicGenVNEngine()


def warmup_async() -> None:
    """Start loading the model in a background thread (server start-up)."""
    threading.Thread(target=ENGINE.load, name="musicgen-vn-load", daemon=True).start()
