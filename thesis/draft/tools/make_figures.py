"""Figures for the thesis draft, drawn only from measured numbers (PROPOSAL_VS_IMPLEMENTATION.md, run1 notebook output)
and from audio actually generated with the run4 checkpoint. Usage: python make_figures.py <mels.npz> <out_dir>   (needs matplotlib, numpy)
<mels.npz>: librosa mel spectrograms (power_to_db, n_fft 2048, hop 320, 128 mels, fmax 8 kHz) of
outputs/compare_run2_run4/{inst}_seed1_base.wav, {inst}_seed1_run4.wav, {inst}_real1.wav, keyed "<inst>_<base|lora|real>"."""
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import FancyBboxPatch
import numpy as np

mels_path, out = Path(sys.argv[1]), Path(sys.argv[2])
out.mkdir(parents=True, exist_ok=True)

plt.rcParams.update({
    "font.family": "Arial", "font.size": 10, "axes.edgecolor": "#999999", "axes.linewidth": 0.8,
    "axes.labelcolor": "#191919", "xtick.color": "#666666", "ytick.color": "#666666", "text.color": "#191919",
    "axes.spines.top": False, "axes.spines.right": False, "savefig.dpi": 200, "savefig.bbox": "tight",
})
BLUE, ORANGE, AQUA, INK, MUTED, GRID = "#257de0", "#f47230", "#00b894", "#191919", "#666666", "#e6e6e6"


# ---- run1: train / val loss over 20 epochs (notebook output, cell 26) ----
train = [3.6621, 3.6090, 3.5563, 3.5126, 3.4737, 3.4392, 3.4052, 3.3754, 3.3435, 3.3190,
         3.2907, 3.2714, 3.2533, 3.2365, 3.2236, 3.2117, 3.2070, 3.2025, 3.1995, 3.1948]
val = [2.8930, 2.8911, 2.9048, 2.9068, 2.9215, 2.9388, 2.9559, 2.9675, 2.9842, 3.0111,
       3.0175, 3.0256, 3.0404, 3.0557, 3.0623, 3.0687, 3.0756, 3.0800, 3.0802, 3.0812]
base_val = 2.9008
ep = np.arange(1, 21)
fig, ax = plt.subplots(figsize=(7.2, 3.4))
ax.grid(axis="y", color=GRID, linewidth=0.8); ax.set_axisbelow(True)
ax.plot(ep, train, color=BLUE, lw=2, marker="o", ms=4, label="Train loss")
ax.plot(ep, val, color=ORANGE, lw=2, marker="o", ms=4, label="Val loss")
ax.axhline(base_val, color=MUTED, lw=1.2, ls="--", label="Val loss mô hình gốc (2,901)")
ax.annotate("Val tốt nhất: epoch 2\n(2,891 < 2,901)", xy=(2, 2.8911), xytext=(11.5, 2.925),
            fontsize=9, color=INK, arrowprops=dict(arrowstyle="-", color=MUTED, lw=0.8))
ax.text(20.3, train[-1], "train", color=INK, fontsize=9, va="center")
ax.text(20.3, val[-1], "val", color=INK, fontsize=9, va="center")
ax.set_xlabel("Epoch"); ax.set_ylabel("Cross-entropy (nat)")
ax.set_xticks([1, 5, 10, 15, 20]); ax.set_xlim(0.5, 21.5)
ax.legend(frameon=False, loc="upper right", fontsize=9)
fig.savefig(out / "run1_loss.png"); plt.close(fig)


# ---- run4 eval: Top-1 instrument accuracy (CLAP + logistic regression) ----
insts = ["Đàn bầu", "Đàn tranh", "Sáo trúc", "Trung bình\ncân bằng"]
series = [("Mô hình gốc", [0.042, 0.510, 0.979, 0.510], BLUE),
          ("LoRA", [0.188, 0.885, 0.979, 0.684], ORANGE),
          ("LoRA + F0", [0.250, 0.906, 0.948, 0.701], AQUA)]
ceiling = [0.557, 0.982, 0.960, 0.833]
x = np.arange(len(insts)); w = 0.25
fig, ax = plt.subplots(figsize=(7.2, 3.6))
ax.grid(axis="y", color=GRID, linewidth=0.8); ax.set_axisbelow(True)
for i, (name, vals, color) in enumerate(series):
    xs = x + (i - 1) * w
    ax.bar(xs, vals, width=w - 0.03, color=color, label=name, edgecolor="white", linewidth=1)
    for xv, v in zip(xs, vals):
        ax.text(xv, v + 0.015, f"{v:.2f}".replace(".", ","), ha="center", va="bottom", fontsize=8, color=INK)
for xi, c in zip(x, ceiling):
    ax.plot([xi - 1.5 * w, xi + 1.5 * w], [c, c], color=INK, lw=1.4, ls=(0, (4, 2)))
ax.plot([], [], color=INK, lw=1.4, ls=(0, (4, 2)), label="Clip thật của tập test (trần bộ phân loại)")
h, l = ax.get_legend_handles_labels(); order = [1, 2, 3, 0]
ax.set_xticks(x, insts); ax.set_ylim(0, 1.12); ax.set_ylabel("Top-1 (tỉ lệ đúng)")
ax.legend([h[i] for i in order], [l[i] for i in order], frameon=False, ncol=2, fontsize=8.5, loc="upper left", bbox_to_anchor=(0, 1.16))
fig.savefig(out / "run4_top1.png"); plt.close(fig)


# ---- mel spectrograms: base vs LoRA run4 vs real clip (seed 1, no pitch target) ----
mels = np.load(mels_path)
rows = [("dan_bau", "Đàn bầu"), ("dan_tranh", "Đàn tranh"), ("sao_truc", "Sáo trúc")]
cols = [("base", "Mô hình gốc"), ("lora", "LoRA (run4)"), ("real", "Clip thật")]
fig, axes = plt.subplots(3, 3, figsize=(7.4, 5.6), sharex=True, sharey=True)
for r, (ik, iname) in enumerate(rows):
    for c, (mk, mname) in enumerate(cols):
        ax = axes[r, c]
        S = mels[f"{ik}_{mk}"]
        ax.imshow(S, origin="lower", aspect="auto", cmap="magma", vmin=-80, vmax=0,
                  extent=[0, S.shape[1] * 320 / 32000, 0, S.shape[0]])
        for s in ax.spines.values():
            s.set_visible(False)
        if r == 0:
            ax.set_title(mname, fontsize=10)
        if c == 0:
            ax.set_ylabel(iname, fontsize=10)
        ax.set_yticks([])
        if r == 2:
            ax.set_xlabel("Thời gian (s)", fontsize=9)
fig.text(0.005, 0.5, "Dải Mel 0–8 kHz (128 dải, thấp → cao)", rotation=90, va="center", fontsize=8.5, color=MUTED)
fig.tight_layout(rect=(0.02, 0, 1, 1))
fig.savefig(out / "mel_compare.png"); plt.close(fig)


# ---- run4: val loss vs base per instrument, and the F0 / Hz ablation (notebook run4_lora_f0_pitchshift, cells 15 + 19) ----
base4 = {"dan_bau": 3.7867, "dan_tranh": 4.1652, "sao_truc": 2.522}
val4 = {"dan_bau": [3.924, 3.814, 3.794, 3.778, 3.773, 3.769, 3.763],      # index 0 = right after attaching LoRA + F0
        "dan_tranh": [4.2767, 4.203, 4.174, 4.154, 4.147, 4.143, 4.138],
        "sao_truc": [2.708, 2.572, 2.526, 2.513, 2.516, 2.502, 2.500]}
full4 = [3.5300, 3.4978, 3.4815, 3.4784, 3.4715, 3.4669]
nof0 = [3.5314, 3.4983, 3.4817, 3.4790, 3.4723, 3.4679]
nohz = [3.5298, 3.4973, 3.4812, 3.4779, 3.4710, 3.4665]
fig, (a1, a2) = plt.subplots(1, 2, figsize=(7.6, 3.3), gridspec_kw={"width_ratios": [1, 1]})
for a in (a1, a2):
    a.grid(axis="y", color=GRID, linewidth=0.8); a.set_axisbelow(True)
ep0 = np.arange(0, 7)
a1.axhline(0, color=MUTED, lw=1.2, ls="--")
a1.text(6.15, 0.004, "mô hình gốc", color=MUTED, fontsize=8, ha="right", va="bottom")
for (k, name), color in zip([("dan_bau", "Đàn bầu"), ("dan_tranh", "Đàn tranh"), ("sao_truc", "Sáo trúc")], (BLUE, ORANGE, AQUA)):
    d = np.array(val4[k]) - base4[k]
    a1.plot(ep0, d, color=color, lw=2, marker="o", ms=4, label=name)
a1.set_xticks(ep0, ["khởi\ntạo"] + [str(i) for i in range(1, 7)])
a1.set_xlabel("Epoch"); a1.set_ylabel("Val loss − val loss mô hình gốc (nat)")
a1.set_title("Từng nhạc cụ so với mô hình gốc", fontsize=10)
a1.legend(frameon=False, fontsize=8.5, loc="upper right")
ep = np.arange(1, 7)
a2.plot(ep, full4, color=INK, lw=2, marker="o", ms=4, label="Đủ điều kiện (Hz + F0)")
a2.plot(ep, nof0, color=ORANGE, lw=1.6, ls="--", marker="s", ms=3.5, label="Thay F0 bằng lưới 0")
a2.plot(ep, nohz, color=BLUE, lw=1.6, ls=":", marker="^", ms=3.5, label="Bỏ Hz khỏi câu mô tả")
a2.axhline(3.4913, color=MUTED, lw=1.2, ls="--")
a2.text(6.2, 3.4918, "mô hình gốc (3,491)", color=MUTED, fontsize=8, ha="right", va="bottom")
a2.set_xticks(ep); a2.set_xlabel("Epoch"); a2.set_ylabel("Val loss trung bình 3 nhạc cụ (nat)")
a2.set_title("Bỏ F0 hoặc Hz: chênh ≤ 0,0014 nat", fontsize=10)
a2.legend(frameon=False, fontsize=8.5, loc="upper right")
fig.tight_layout(w_pad=2.5)
fig.savefig(out / "run4_curves.png"); plt.close(fig)


# ---- block diagrams ----
def box(ax, x, y, w, h, text, fc="#f3f6fb", ec="#8aa4c8", bold=False, fs=9):
    ax.add_patch(FancyBboxPatch((x, y), w, h, boxstyle="round,pad=0.02,rounding_size=0.08", fc=fc, ec=ec, lw=1.1))
    ax.text(x + w / 2, y + h / 2, text, ha="center", va="center", fontsize=fs, color=INK,
            fontweight="bold" if bold else "normal", linespacing=1.35)

def arrow(ax, x0, y0, x1, y1, text=None):
    ax.annotate("", xy=(x1, y1), xytext=(x0, y0), arrowprops=dict(arrowstyle="-|>", color="#555555", lw=1.1))
    if text:
        ax.text((x0 + x1) / 2, (y0 + y1) / 2 + 0.12, text, ha="center", va="bottom", fontsize=7.5, color=MUTED)

# System overview: two rows, data flows left -> right on top, then right -> left below
fig, ax = plt.subplots(figsize=(7.6, 3.1)); ax.set_xlim(0, 15.2); ax.set_ylim(0, 6.0); ax.axis("off")
box(ax, 0.1, 3.7, 4.4, 1.8, "YouTube\n28 video độc tấu · 9 kênh", fs=8.5)
box(ax, 5.3, 3.7, 4.4, 1.8, "Pipeline dữ liệu (src/)\ncắt 4 s · −16 LUFS · pYIN\nđường F0 · caption · nghe duyệt", fs=8.5)
box(ax, 10.5, 3.7, 4.6, 1.8, "Hugging Face Dataset\n1.808 clip · 32 kHz mono\nchia train/val/test theo kênh", fs=8.5)
box(ax, 10.5, 0.4, 4.6, 1.8, "Huấn luyện trên Kaggle (T4)\nMusicGen-small + LoRA\n+ bộ điều kiện F0", fs=8.5)
box(ax, 5.3, 0.4, 4.4, 1.8, "Checkpoint .pt + .json\nLoRA + F0Conditioner", fc="#fff6ef", ec="#e0a27c", fs=8.5)
box(ax, 0.1, 0.4, 4.4, 1.8, "Web Studio (FastAPI + JS)\nsinh · nghe · so sánh A/B\nphổ Mel + đường F0", fc="#eefaf6", ec="#7cc5ae", fs=8.5)
arrow(ax, 4.5, 4.6, 5.3, 4.6)
arrow(ax, 9.7, 4.6, 10.5, 4.6)
arrow(ax, 12.8, 3.7, 12.8, 2.2)
arrow(ax, 10.5, 1.3, 9.7, 1.3)
arrow(ax, 5.3, 1.3, 4.5, 1.3)
fig.savefig(out / "system_overview.png"); plt.close(fig)

# Model architecture
fig, ax = plt.subplots(figsize=(8.0, 4.4)); ax.set_xlim(0, 16); ax.set_ylim(0, 8.8); ax.axis("off")
box(ax, 0.1, 7.0, 4.3, 1.4, "Câu mô tả tiếng Anh\n\"A solo recording of the\nVietnamese dan bau, ...\"", fc="#ffffff", ec="#bbbbbb", fs=8)
box(ax, 0.1, 4.7, 4.3, 1.4, "T5-base (đóng băng)\n768 chiều → chiếu 1024", fs=8)
box(ax, 0.1, 2.3, 4.3, 1.5, "Đường F0 mục tiêu: 200 khung\nmỗi khung [bán cung, cờ có cao độ]\n(lưới 0 = không đặt cao độ)", fc="#ffffff", ec="#bbbbbb", fs=8)
box(ax, 0.1, 0.4, 4.3, 1.3, "F0Conditioner (học)\n3 × (Conv1D k=5, GELU, LN)", fc="#fff6ef", ec="#e0a27c", fs=8)
box(ax, 4.9, 0.4, 6.2, 8.0, "", fc="#f7f9fc", ec="#8aa4c8")
ax.text(8.0, 7.95, "Decoder MusicGen-small (đóng băng)", ha="center", fontsize=8.5, fontweight="bold")
ax.text(8.0, 7.5, "24 khối · 16 đầu · 1024 chiều", ha="center", fontsize=8, color=MUTED)
box(ax, 5.2, 5.9, 5.6, 1.2, "Self-attention\nLoRA r = 4 trên q_proj, v_proj", fc="#ffffff", fs=8)
box(ax, 5.2, 4.3, 5.6, 1.2, "Cross-attention: text + 25 token cao độ\nLoRA r = 4 trên k_proj, v_proj", fc="#ffffff", fs=8)
box(ax, 5.2, 2.7, 5.6, 1.2, "FFN", fc="#ffffff", fs=8)
box(ax, 5.2, 0.8, 5.6, 1.4, "FiLM sau mỗi khối\nh ← γ(F0) · h + β(F0)", fc="#fff6ef", ec="#e0a27c", fs=8)
box(ax, 11.6, 4.7, 4.3, 1.4, "4 codebook RVQ × 200 bước\ndelay pattern, CFG γ = 3,5", fs=8)
box(ax, 11.6, 2.3, 4.3, 1.4, "EnCodec decoder\n→ sóng âm 32 kHz, 4 s", fs=8)
arrow(ax, 2.25, 7.0, 2.25, 6.1)
arrow(ax, 4.4, 5.4, 5.2, 4.95)
arrow(ax, 2.25, 2.3, 2.25, 1.7)
arrow(ax, 4.4, 1.0, 5.2, 1.4)
arrow(ax, 4.4, 1.5, 5.2, 4.55)
arrow(ax, 11.1, 5.4, 11.6, 5.4)
arrow(ax, 13.75, 4.7, 13.75, 3.7)
fig.savefig(out / "model_architecture.png"); plt.close(fig)
print("ok", sorted(p.name for p in out.iterdir()))
