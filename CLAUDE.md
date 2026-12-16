# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## Project

MusicGen-VN: a graduation thesis (PTIT) project to fine-tune `facebook/musicgen-small` with LoRA to
generate short audio clips of Vietnamese traditional instruments (đàn bầu, đàn tranh, sáo trúc) from
text descriptions. Two people split the work roughly as "Bạn A" = model/training, "Bạn B" = data/signal
processing & UI.

Code layout:
- `src/` — the dataset pipeline (downloading YouTube audio, segmenting, pitch/caption features, review via a
  Streamlit app, splitting, exporting/uploading a Hugging Face AudioFolder dataset), plus the Web Studio (`src/gui/`).
  No training code lives in `src/` (`chore: remove train_lora, inference_lora, and test_lora_training`).
- `notebooks/` — everything model-related, one notebook per Kaggle run (no `.py` equivalent). Files are named by what they
  do (`train_*`, `eval_*`), not by run number; the thesis and `checkpoints/runN/` still say run1…run7. `notebooks/` keeps
  what the report uses: **run7 (current model) = `train_lora_timbre_eq_brightness`**, run6 (the EQ control) =
  `train_lora_timbre_dataset_v5`, `eval_attribute_control` (run7 attributes) and `eval_compare_open_models` (run7 vs
  MusicGen small/medium/large, Stable Audio Open 1.0 and ACE-Step 1.5 on Colab L4). Everything else is in
  `notebooks/archive/`, left as it ran: run1 = `train_lora_qkv_f0film`, run2 = `train_lora_qkv_f0film_earlystop`, run3 =
  `train_lora_f0film_pitchtokens_hzcaption`, run4 = `train_lora_f0_pitchshift_aug`, run5a = `train_lora_f0_dataset_v5`,
  run5 = `train_lora_timbre_select_top1_fad`, the evals `eval_top1_fad_f0_model` (run4), `eval_top1_fad_any_checkpoint`,
  `eval_pitch_metric_sampling_sweep` (run4), and `train_lora_f0film_draft` (the run1-era draft; stale).
- `archive/` — code no longer used, kept as it was (same layout as the repo): `src/pitch_retune/` + `src/retune_audio.py` +
  `tests/test_pitch_retune.py` (post-generation pitch step, see below), `src/baseline_zero_shot.py` + `configs/prompts.json`
  (early zero-shot script, superseded by `eval_compare_open_models`), `src/gui/generate_hook.py` (unused F0-era wrapper).

`src/gui/` is the "Web Studio" (FastAPI + vanilla JS, not Gradio as the planning docs say). It runs the
**real** checkpoint. `src/gui/model_engine.py` prefers `checkpoints/run7/musicgen_vn_lora_best.pt` (timbre-only LoRA:
`USE_F0=False`, LoRA r=16 on q/v/out self-attn + k/v/out cross-attn + fc1/fc2, no pitch conditioner — the current best
model, see `notebooks/train_lora_timbre_eq_brightness.ipynb`; same architecture as run6), then run6, run4, run3. The run7 `.json`
says `"run": "run7_attr"`; the engine normalises it to `run7`. For run3/run4 it rebuilds from the sibling `.json` written by
`notebooks/archive/train_lora_f0_pitchshift_aug.ipynb` / `train_lora_f0film_pitchtokens_hzcaption.ipynb` (same architecture) (LoRA target regex + rank, `F0Conditioner` with FiLM + cross-attention pitch
tokens, semitone grid, zero grid = "no pitch target"); otherwise it falls back to the run2 layout
(`checkpoints/musicgen_vn_lora.pt`: `F0TrajectoryEncoder` + LoRA r=16 on q/k/v, FiLM only). `MUSICGEN_VN_CKPT`
overrides the file. If a notebook's architecture changes, update `model_engine.py` to match or the checkpoint
load fails loudly (strict unexpected/missing-key checks). There is no synthetic-audio fallback by design.
**Sampling matters:** use MusicGen's defaults (temperature 1.0, top-k 250, no top-p). The proposal's T=0.85 +
top-p 0.92 (also used by run2 and the first run3 runs) drives the LoRA model into silent codes: −16 dB decay
and 13% near-silent frames on the run3 checkpoint, vs +0.2 dB / 0% with the defaults. Run with `.venv/Scripts/python src/gui/run.py` (http://localhost:7860;
`MUSICGEN_VN_DEVICE=cpu|cuda` to force a device; default is CUDA fp16 when ≥1.3 GB VRAM is free). Generated
WAVs go to `outputs/studio/`; A/B mode also serves a real test-split clip (rotating by seed) from
`outputs/studio_refs/` — build it with `src/gui/make_reference_clips.py --export data/exports/<export>` (the old
`outputs/lora_inference/*_real_ref.wav` were placeholders: sine tones / duplicated files; don't use them). The UI is a
two-column page: settings panel on the left (instrument → "Mô tả" attributes → mode → sampling, with the generate
button pinned at the panel bottom), results on the right (empty state = quick starts). The UI is for end users:
keep its text short and plain — no metrics, win rates, CFG/seed jargon or method explanations on the page (the user
asked for this); `EVAL_SUMMARY` only appears inside the collapsed "Thông tin mô hình" footer. The attribute chips call
`POST /api/caption`, which builds captions in the run6/run7 training vocabulary (timbre/vibrato short form, or the
dataset attribute form from `preprocess/captions.py`). The "Mô tả" step shows only "Độ sáng"
(the one attribute run7 follows on all three instruments; user's choice); every other attribute sits under
"Thêm tùy chọn", collapsed by default. `ATTR_CONTROL` in `app.py` (copied from `eval_attribute_control`; update it if
re-measured) is still served by `/api/presets` but no longer shown or used for grouping. Mode "Ấm và sáng" is client-side: two `lora`
calls with the same seed whose captions differ only by "warm, mellow" / "bright, clear". Under the lanes, a
"Thông số đo" table (collapsed by default, open state remembered) compares the clips: centroid, median pitch, pitch
spread, onsets/s (`preprocess.pitch_features.onset_rate`, same as the dataset's pace label, so it overcounts on
sustained/breathy notes), RMS, voiced ratio, generation time — all from `analyse()`. No time estimate is shown. Studio has no pitch control at all (removed at the user's request:
the model can't control pitch and the post-generation retune sounded poor); the API's `f0` field only matters for old
run2–run4 checkpoints with an F0 conditioner.
Don't assume other files mentioned in the planning docs exist; verify first.

`archive/src/pitch_retune/` (+ CLI `archive/src/retune_audio.py`, tests `archive/tests/test_pitch_retune.py`; archived, not in the
report) is a **separate post-generation
pitch step**: the model generates without any pitch conditioning, then PSOLA (Praat via `praat-parselmouth`, default)
or WORLD (`pyworld`) imposes a note-based target (`hold:C4`, `glide:Hò4>Xê4`, `vibrato:A4`, `melody:C4/1,D4/1`;
Hò/Xự/Xang/Xê/Cống accepted). Pitch accuracy comes from signal processing, not the model — say so when reporting it.
Default `method="auto"`: đàn bầu → PSOLA (follows the target contour, keeps timbre: Top-1 1.00 at ±7 st on real
clips); đàn tranh → PSOLA too (on 64 run6 clips, CREPE-measured: 3.4 c median, Top-1 0.98, vs transpose 25 c with
31% octave errors); sáo trúc → `transpose` (phase-vocoder shift of the whole clip so its median hits the target
median; keeps melody and timbre, Top-1 0.98, but only 33% < 20 c). PSOLA on sáo trúc destroys the breath (Top-1
0.23 on generated, 0.38–0.50 on real clips, mostly classified as đàn bầu), so don't switch it without re-measuring. WORLD
loses voicing on generated audio; comparison only. It is a standalone CLI/library only; Studio no longer uses it.

### Planning docs vs. reality — read this before trusting any spec number

The full, maintained comparison (proposal by proposal, with measured numbers and where the evidence lives) is
`PROPOSAL_VS_IMPLEMENTATION.md` at the repo root — update it whenever an experiment changes a conclusion. It is
**local only** (gitignored at the user's request, like `reports/`); don't commit it. Never edit `docs/` or `thesis/`
to reconcile them; the user maintains those.

`docs/` and `GEMINI.md` (and the deleted roadmap `markdown.md`: 8 weeks, 13/10–10/12/2026) are a **template/guideline handed down
by the thesis advisor**: they define the required structure and the *target* spec for the project, not a
record of this codebase's actual behavior or measured results. Numbers like 24kHz, FAD scores, MOS, RTF,
specific LR/epoch counts etc. are planning targets, not something to cite as current fact. When writing
or updating `docs/`/`thesis/`, follow the prescribed structure/format but pull actual content from
`src/`, `notebooks/`, and real experiment output.

Known, verified divergences between the plan and the real code (check before assuming either is right):

- **Dataset source.** The plan says `NTQAI/Vietnamese-Traditional-Music`; the repo builds its own dataset from
  YouTube solo recordings + review, on HF at `vn-traditional-instruments/vietnamese-traditional-instruments`.
  Revisions: `17b716d` (07/11, run1/run2), `66201ba` (25/11, run3), `4e97fc5` (28/11, run4/run5, Kaggle Dataset v4),
  **`781a489` (29/11, v5, run6/run7: 2,255 clips, 32 sources, 9 channels; Kaggle Dataset `vn-traditional-instruments-v5`)**.
  Notebooks pin the revision; re-uploads use `--replace` because sources move between splits.
- **Sample rate: 32 kHz, not 24 kHz.** EnCodec of `musicgen-small` runs at 32 kHz / 50 fps; `export_hf_dataset.py`
  hard-rejects anything but 32000 Hz mono 128000 frames. Fix the docs, not the code.
- **LoRA placement / rank.** The proposal says q/v self-attn + k/v cross-attn, r=16. run1/run2 hit q/k/v on both;
  run3/run4 matched the proposal (r=4, chosen by val loss — every rank/LR was within 0.004). run5–run7 select by
  Top-1/FAD on generated audio instead of loss and picked a broader layout: q/v/**out** self-attn + k/v/**out**
  cross-attn + **fc1/fc2**, r=16, α=32, LR 3e-4, early-stopped at epoch 2 (it overfits fast: val loss rises from epoch 2).
- **Evaluation.** Val/test loss does not track how the audio sounds; use generated-audio metrics. Top-1 = logistic
  regression on CLAP (`laion/clap-htsat-unfused`) embeddings — train it on **train+val** real clips (train-only had a
  0.56 ceiling on unseen đàn bầu players), and check robustness with a classifier trained only on players the LoRA never
  saw. FAD with CLAP and VGGish, against real val+test clips, with a real-vs-real reference. FAD/Top-1 numbers in
  the docs (4.65, 88.4%) were never measured and are not comparable.
- **Proposal 3 (Hz in caption + CFG).** CFG γ=3.5 with condition dropout 0.1: done. Hz in captions: done in run3/run4,
  no measurable effect. T5 was **kept frozen** (the proposal says to fine-tune it) — not tested; say so when reporting.
- **Proposal 4 (F0 contour, FiLM + cross-attn pitch tokens).** Implemented in run2–run4 and refuted: F0 gain ≈ 0,
  RPA 0.03–0.05 (the decoder predicts pitch from previous audio tokens under teacher forcing). History corruption and
  pitch-shift augmentation didn't change that. Technique tokens (`[uon_can]`…) not done (no labels; T5 frozen).
  Pitch control now = the separate `pitch_retune` step (hybrid, signal processing).
- **Attribute control via captions (run7, not in the proposal).** run6 lost the base model's "bright/mellow" following
  on đàn bầu/sáo trúc (win rate 0.56/0.47; base 0.72) because brightness was tied to recordings (60/81% between-source
  variance). run7 = run6 + EQ-tilt augmentation (±3/±6 dB/oct around 1 kHz, p 0.5) with brightness labels and captions
  recomputed after EQ: 0.84/1.00/0.91 (bầu/tranh/sáo), Top-1 unchanged, FAD-CLAP mean 1.10× run6 (đàn tranh 0.29 → 0.37),
  best epoch 6. Caveats to keep when reporting: brightness is measured by the same centroid used for labels; for sáo
  trúc most of the gain comes with playing ~2 semitones higher (centroid/F0 not significant); đàn tranh lost pace
  control (0.75 → 0.59). Other attributes (register, vibrato, contour, phrase) are still not followed.
- **Sampling.** Proposal's T=0.85 + top-p 0.92 makes LoRA fade to silence; use MusicGen defaults (T=1.0, top-k 250).

## Commands

```bash
# Install deps into the project venv
.venv/bin/python -m pip install -r requirements.txt

# Run the dataset curation UI (primary way of using this repo)
.venv/bin/python -m streamlit run src/dataset_app.py

# Run all tests
.venv/bin/python -m unittest discover -s tests -v

# Run a single test file / test case
.venv/bin/python -m unittest tests.test_dataset_workflow -v
.venv/bin/python -m unittest tests.test_dataset_workflow.ClassName.test_method_name -v

# CLI: download + process one YouTube video into a 4s-segment dataset
.venv/bin/python src/build_dataset_youtube.py --url "https://youtu.be/VIDEO_ID" --instrument sao_truc

# Rebuild data/processed/<instrument>/<source>/ from an AudioFolder export (e.g. a snapshot of the HF
# dataset) when the original processed folders aren't on this machine; never overwrites existing sources
.venv/bin/python src/import_hf_export.py --export data/hf_snapshot/<export_dir>

# Auto-review pending clips by harmonic-energy ratio (only with the data owner's consent; records are
# marked review_method="auto_harmonic_filter"). Excluded sources live in data/excluded/ (moved, not deleted).
.venv/bin/python src/auto_review.py --input data/processed/<instrument>/<video_id> --min-ratio 0.72

# Add features v3 (F0 contour + melodic attributes) to already-processed sources; no re-cutting,
# captions/review decisions/splits untouched; snapshot-compare-write with backup
.venv/bin/python src/refresh_features.py --all

# Export approved+reviewed clips from one or more processed sources to an AudioFolder
# (val/test keep only non-overlapping windows unless --keep-eval-overlap)
.venv/bin/python src/export_hf_dataset.py --input data/processed/<instrument>/<video_id> --output-dir data/exports/<name>

# Upload an exported folder to the Hugging Face Hub (requires `hf auth login` first)
.venv/bin/hf auth login
.venv/bin/python src/upload_hf_dataset.py --input "<export_dir>" --repo-id vn-traditional-instruments/vietnamese-traditional-instruments

# Web Studio (http://localhost:7860), runs checkpoints/run7 by default
.venv/bin/python src/gui/run.py

# Post-generation pitch step on a WAV (archived; method auto: dan bau/dan tranh -> psola, sao truc -> transpose)
.venv/bin/python archive/src/retune_audio.py --input outputs/studio/x.wav --instrument dan_bau --target "glide:Hò4>Xê4"

# Docsify docs preview (serves docs/, auto-increments port from 3004)
python3 docs/serve.py 3004

# Regenerate the thesis .docx from the markdown source
/usr/bin/python3 thesis/create_thesis_docx.py
```

Tests use tmp dirs and fake APIs — they don't download real video or upload anything. YouTube downloads
require a JS runtime (Deno/Node/Bun) on PATH; FFmpeg comes bundled via `imageio-ffmpeg`.

## Architecture

### Three-pillar repo layout (don't mix these)

- `docs/` — Docsify technical documentation site (architecture, data pipeline, models, eval results,
  proposals). Vietnamese, with TOC cards and `:id=slug` heading anchors; Mermaid for diagrams, MathJax
  for formulas.
- `thesis/` — the actual graduation thesis manuscript (`khung-do-an.md`, `thesis-outline.md`,
  `roadmap.md`), compiled independently to `Khung_do_an.docx` via `thesis/create_thesis_docx.py`. Never
  add thesis content to Docsify's `_sidebar.md`.
- `src/`, `tests/`, `notebooks/` — the actual code: dataset pipeline, Studio and pitch step (`src/`), training and
  evaluation (`notebooks/train_*.ipynb`, `eval_*.ipynb`, run on Kaggle).

### Dataset pipeline (the real code path)

`build_dataset_youtube.py` downloads one YouTube video's audio (`yt-dlp`) then shells out to
`preprocess_proposal_1.py`, which runs 4 stages against that audio:

1. **`preprocess/audio_io.py`** — extract/load audio, loudness-normalize.
2. **`preprocess/segmenter.py`** — slide a 4.0s window with a 2.0s hop (50% overlap) over the audio,
   dropping windows below an RMS energy threshold (`segment_and_filter`).
3. **`preprocess/feature_extractor.py`** — pYIN pitch (F0) estimation, spectral centroid, performance
   technique features per segment.
4. **`preprocess/prompt_builder.py`** + **`preprocess/dataset_writer.py`** — build bilingual (EN/VI)
   hierarchical captions per clip and write `metadata.json`/`metadata.csv`/`review.csv` for the source.

Each processed source directory (`data/processed/<instrument>/<video_id>/`) is self-contained: WAV clips,
`metadata.json` (source of truth), `metadata.csv`, `review.csv` (human-editable decisions), and
`review_backups/` (timestamped snapshots written before every mutating write — `atomic_write` +
backup-then-write-then-rollback-on-failure is the pattern used throughout `preprocess/review.py`,
`dataset_splits.py`, and `dataset_workflow.py`).

`src/dataset_app.py` (Streamlit) and its logic module `src/dataset_workflow.py` tie this together:
process a video → review clips (`preprocess/review.py:apply_review`, decisions are `pending`/`keep`/
`reject`) → propose+confirm train/val/test splits (`dataset_splits.py`) → export selected sources
(`export_hf_dataset.py:export_audiofolder`). `src/upload_hf_dataset.py` is a separate, explicit step that
pushes an export folder to the Hub — nothing in the pipeline uploads automatically.

### Features v3: per-frame F0 contour, melodic attributes, training captions

A 4 s clip usually holds many notes, so the single median `f0_hz` doesn't describe it. Since features v3:
- `preprocess/instruments.py` is the single source of truth for instrument names, per-instrument pYIN
  search ranges and the legacy fixed captions; don't redefine ranges elsewhere (the notebook should read
  the exported contour instead of re-running pYIN with its own range).
- `preprocess/pitch_features.py` stores `f0_contour_hz` (200 values = 4 s × 50 fps, the EnCodec token
  grid; 0 = unvoiced; cleaned of blips/isolated octave errors) plus heuristic attributes
  (`n_notes_est`, `contour_class`, `melodic_class`, `has_vibrato`, `onset_rate_hz`, ...). All are
  estimates (`features_status = "estimated"`). Legacy fields (`f0_hz`, `note_en`) are left untouched by
  `refresh_features.py` because reviewed captions may quote them.
- `preprocess/captions.py` builds `captions_en` at export: English only, no Hz numbers, always names the
  instrument, first entry is the legacy caption; register/pace/brightness/dynamics are tertiles *within
  each instrument*, cut points taken from the train split.
- `dataset_splits.propose()` balances 80/10/10 **per instrument**, groups sources by YouTube **channel** when an
  instrument has enough channels (val/test = unseen players; sáo trúc has one channel, so it falls back to sources and
  `channel_warnings()` says so), and balances on **exported** clip counts (`eval_clips` = non-overlapping windows,
  since val/test drop overlapping windows at export); ≤ 12 units are solved exhaustively.
- `upload_hf_dataset.py` requires all legacy fields and accepts only fields in
  `export_hf_dataset.OPTIONAL_EXPORT_FIELDS` beyond them; add new export fields there.
- `metadata.csv` skips list-valued fields; the contour lives only in `metadata.json` / `metadata.jsonl`.

Run tests with `PYTHONUTF8=1` on Windows (several tests read files without an explicit encoding).

### Key invariants enforced in code (not just documented)

- **Split is per source recording, never per clip.** A `source_id` (source filename stem) must map to
  exactly one split everywhere; overlapping 4s windows from the same recording must never be spread
  across train/val/test (`dataset_splits.py`, checked again defensively in `export_audiofolder`). This is
  the anti-leakage invariant — don't bypass it when touching splitting/export code.
- **Audio format for export: WAV, mono, 32000 Hz, exactly 128000 frames (4.0s)** — `export_hf_dataset.py`
  hard-checks `sf.info(audio)` against this tuple and rejects anything else.
- **Only `review_status == "approved"` and `caption_status == "reviewed"` clips are exportable.** Decision
  values in `review.csv` are `pending`/`keep`/`reject`, mapped to `approved`/`rejected` on `apply_review`.
- **Metadata mutations always go through snapshot-compare-write.** Code that edits `metadata.json` first
  reads a version marker (hash/mtime+size via `dataset_splits.snapshot` or `dataset_workflow.review_revision`),
  rejects the write if the on-disk data changed since that snapshot, backs up the originals under
  `review_backups/<timestamp>/`, writes atomically, and rolls back on partial failure. Follow this pattern
  for any new mutating operation on these directories rather than writing files directly.
- **IDs and paths are validated against path traversal / injection** before use (`clip_id` must match
  `[A-Za-z0-9_-]+`, `relative_path` must resolve inside its source directory). Preserve these checks when
  modifying the review/export code paths.

### Training notebooks (`notebooks/train_*.ipynb`, Kaggle)

Run on Kaggle T4 with Internet on; data comes from an attached private Kaggle Dataset (HF fallback pinned to a
revision; HF rate-limits Kaggle's shared IP). They are pushed with the Kaggle CLI (`kernel-metadata.json` in a scratch
folder: `dataset_sources`, `enable_gpu`, `machine_shape: NvidiaTeslaT4`) and outputs fetched with
`kaggle kernels output … --file-pattern`. Outputs land in `outputs/kaggle_runN/` and `checkpoints/runN/` locally (not
committed). Shared design since run3: EnCodec codes cached once (~1 min/epoch), labels built with MusicGen's
`build_delay_pattern_mask` (`make_delayed_labels` — raw undelayed codes train the wrong task), decoder dropout off,
condition dropout 0.1, per-instrument balanced sampling, captions from `hier_caption()`/`captions_en` (English;
run5+ without Hz). Each checkpoint `.pt` (LoRA [+ F0] tensors only) has a sibling `.json` with the full config that
the Studio engine rebuilds from. Commit a notebook only once its Kaggle run has completed.

### Tests

Each `tests/test_*.py` corresponds to one `src/*.py` module/workflow (e.g. `test_dataset_splits.py` ↔
`dataset_splits.py`, `test_hf_export.py` ↔ `export_hf_dataset.py`) and builds its own temp directory tree
of fake `metadata.json`/`review.csv` fixtures rather than touching `data/`. Two errors are environmental on this Windows machine (no `streamlit` in the venv; symlink privilege) — not
regressions. There are no automated tests for the notebooks; they are checked by their own metrics on Kaggle.
