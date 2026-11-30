# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## Project

MusicGen-VN: a graduation thesis (PTIT) project to fine-tune `facebook/musicgen-small` with LoRA to
generate short audio clips of Vietnamese traditional instruments (đàn bầu, đàn tranh, sáo trúc) from
text descriptions. Two people split the work roughly as "Bạn A" = model/training, "Bạn B" = data/signal
processing & UI.

Code is split across two places:
- `src/` — the dataset pipeline only: downloading YouTube audio, segmenting, extracting pitch/caption
  features, human review via a Streamlit app, train/val/test splitting, exporting a Hugging Face
  AudioFolder dataset. LoRA training/inference code was removed from `src/`
  (`chore: remove train_lora, inference_lora, and test_lora_training`).
- `notebooks/LoRA_MusicGen_VN.ipynb` — everything model-related: loading the exported HF dataset,
  attaching a PEFT LoRA adapter to `facebook/musicgen-small`, the training loop, checkpointing, test-set
  evaluation, and an inference pipeline with CFG. This is the current source of truth for all
  model/training code — there is no equivalent `.py` script for it.

`src/gui/` is the "Web Studio" (FastAPI + vanilla JS, not Gradio as the planning docs say). It runs the
**real** checkpoint. `src/gui/model_engine.py` prefers `checkpoints/run6/musicgen_vn_lora_best.pt` (timbre-only LoRA:
`USE_F0=False`, LoRA r=16 on q/v/out self-attn + k/v/out cross-attn + fc1/fc2, no pitch conditioner — the current best
model, see `notebooks/run6_lora_timbre_v5.ipynb`), then run4, then run3. For run3/run4 it rebuilds from the sibling `.json` written by
`notebooks/run4_lora_f0_pitchshift.ipynb` / `run3_lora_f0_v3.ipynb` (same architecture) (LoRA target regex + rank, `F0Conditioner` with FiLM + cross-attention pitch
tokens, semitone grid, zero grid = "no pitch target"); otherwise it falls back to the run2 layout
(`checkpoints/musicgen_vn_lora.pt`: `F0TrajectoryEncoder` + LoRA r=16 on q/k/v, FiLM only). `MUSICGEN_VN_CKPT`
overrides the file. If a notebook's architecture changes, update `model_engine.py` to match or the checkpoint
load fails loudly (strict unexpected/missing-key checks). There is no synthetic-audio fallback by design.
**Sampling matters:** use MusicGen's defaults (temperature 1.0, top-k 250, no top-p). The proposal's T=0.85 +
top-p 0.92 (also used by run2 and the first run3 runs) drives the LoRA model into silent codes: −16 dB decay
and 13% near-silent frames on the run3 checkpoint, vs +0.2 dB / 0% with the defaults. Run with `.venv/Scripts/python src/gui/run.py` (http://localhost:7860;
`MUSICGEN_VN_DEVICE=cpu|cuda` to force a device; default is CUDA fp16 when ≥1.3 GB VRAM is free). Generated
WAVs go to `outputs/studio/`; A/B mode also serves the notebook's `outputs/lora_inference/*_real_ref.wav`.
Don't assume other files mentioned in the planning docs exist; verify first.

`src/pitch_retune/` (+ CLI `src/retune_audio.py`, tests `tests/test_pitch_retune.py`) is a **separate post-generation
pitch step**: the model generates without any pitch conditioning, then PSOLA (Praat via `praat-parselmouth`, default)
or WORLD (`pyworld`) imposes a note-based target (`hold:C4`, `glide:Hò4>Xê4`, `vibrato:A4`, `melody:C4/1,D4/1`;
Hò/Xự/Xang/Xê/Cống accepted). Pitch accuracy comes from signal processing, not the model — say so when reporting it.
Default `method="auto"`: đàn bầu → PSOLA (follows the target contour, keeps timbre: Top-1 1.00 at ±7 st on real
clips); đàn tranh / sáo trúc → `transpose` (phase-vocoder shift of the whole clip so its median hits the target median;
keeps melody and timbre, Top-1 0.94–1.00). PSOLA on those two destroys the pluck/breath (real sáo trúc drops to
0.38–0.50 Top-1, mostly classified as đàn bầu — even at 0 st), so don't switch them back without re-measuring. WORLD
loses voicing on generated audio; comparison only. In Studio, when the checkpoint has no pitch conditioner (run6) and
the user sets a pitch target, `app.py` returns the raw LoRA take plus a `retuned` lane with before/after accuracy and
the method used, and a note saying the pitch comes from signal processing.

### Planning docs vs. reality — read this before trusting any spec number

The full, maintained comparison (proposal by proposal, with measured numbers and where the evidence lives) is
`PROPOSAL_VS_IMPLEMENTATION.md` at the repo root — update it whenever an experiment changes a conclusion. Never
edit `docs/` or `thesis/` to reconcile them; the user maintains those.

`docs/`, `GEMINI.md`, and `markdown.md` (the roadmap, see below) are a **template/guideline handed down
by the thesis advisor**: they define the required structure and the *target* spec for the project, not a
record of this codebase's actual behavior or measured results. Numbers like 24kHz, FAD scores, MOS, RTF,
specific LR/epoch counts etc. are planning targets, not something to cite as current fact. When writing
or updating `docs/`/`thesis/`, follow the prescribed structure/format but pull actual content from
`src/`, `notebooks/`, and real experiment output.

Known, verified divergences between the plan and the real code (check before assuming either is right):

- **Dataset source.** The roadmap/`markdown.md` says to use the pre-existing `NTQAI/Vietnamese-Traditional-Music`
  HF dataset. The repo does not use it anywhere — instead it builds a dataset from scratch via YouTube
  downloads + manual review, uploaded to a separate HF dataset repo
  (`vn-traditional-instruments/vietnamese-traditional-instruments`, see `notebooks/LoRA_MusicGen_VN.ipynb` cell loading
  `HF_DATASET_ID`). This looks like a deliberate pivot, not an oversight — but thesis/docs text describing
  "the dataset" must describe this self-built one, not NTQAI.
- **HF dataset moved and was re-exported (2026-11-25).** It now lives in the org repo
  `vn-traditional-instruments/vietnamese-traditional-instruments` (the old `sangot2004/...` id redirects).
  The 2026-11-25 upload has per-instrument splits, features v3 and `captions_en`. run1/run2 were trained on
  the 2026-11-07 version — pin `revision="17b716dd8d88589ec30246e869cd00af19a2fae2"` to reproduce them.
  Notebooks `run1_*`/`run2_*` are left untouched as records of those runs.
- **Sample rate: 32kHz, not 24kHz.** The planning docs say 24kHz throughout (the preprocessing modules'
  Python defaults used to be 24000 too; they are now 32000). The CLI entry point (`build_dataset_youtube.py`)
  always invokes the pipeline with `--target-sr 32000`, `export_hf_dataset.py` hard-rejects anything that
  isn't exactly 32000 Hz / mono / 128000 frames, and the training notebook confirms `facebook/musicgen-small`'s
  EnCodec natively runs at 32kHz/50 frames-per-second — so 32kHz is the *correct* value here, and the 24kHz
  figure in the planning docs is simply wrong for this model. Fix the docs, not the code, if asked to
  reconcile this.
- **LoRA `target_modules` is broader than the written spec.** The plan specifies LoRA on `q_proj`/`v_proj`
  for self-attention and `k_proj`/`v_proj` for cross-attention only. The notebook's actual `LoraConfig`
  uses `target_modules=["q_proj", "v_proj", "k_proj"]`, which (since PEFT matches by submodule name)
  applies to q/k/v on *both* self-attention and cross-attention — i.e. self-attention also gets `k_proj`
  and cross-attention also gets `q_proj`, which the written proposal didn't call for. Needs a decision:
  tighten the config to match the proposal, or update the proposal text to match what was actually run.
- **Training hyperparameters differ from the plan, with reasoning recorded inline.** Plan says
  LR=1e-4, 30-50 epochs. Notebook actually uses `LEARNING_RATE=2e-4` (comment: LR probing showed decoder
  dropout, not LR, was the real problem) and `EPOCHS=20`. Checkpointing is actually *stricter* than
  planned: it only saves `musicgen_vn_lora.pt` when validation loss beats the **un-fine-tuned baseline**,
  not just the previous epoch. When reporting results, use these real numbers, not the plan's.
- **Week 5 proposal items (CFG vs. F0-in-T5) are at different stages.** CFG (`guidance_scale=3.5`) is
  already wired into `generate_musicgen_vn()` — effectively done ahead of schedule. Embedding F0 (Hz) into
  the T5 text encoder (Proposal 3's core idea) is explicitly **not done**: the notebook's caption mode
  (`PROMPT_MODE="instrument"`) intentionally avoids putting F0/Vietnamese text into prompts because
  musicgen's T5 tokenizer mangles Vietnamese diacritics and raw Hz numbers add noise. If this is picked
  back up, it likely needs a non-text conditioning path (e.g. FiLM/embedding) rather than literal T5 text
  injection.

### Roadmap (`markdown.md`)

`markdown.md` holds the 8-week plan (13/10–10/12/2026) this project is tracked against, split into 4
two-week "chặng" phases: Chặng 1 (data pipeline), Chặng 2 (LoRA baseline training), Chặng 3 (F0/CFG
integration + Gradio Web Studio), Chặng 4 (evaluation + thesis writeup). Treat it as the current plan of
record for "what week are we on / what's left", but cross-check any spec number in it against the
divergences listed above before relying on it.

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
- `src/`, `tests/`, `notebooks/` — the actual code: dataset pipeline (`src/`) and LoRA
  training/inference (`notebooks/LoRA_MusicGen_VN.ipynb`).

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
- `dataset_splits.propose()` balances 80/10/10 **per instrument** (run2's val/test ended up sáo-trúc-only
  because it balanced globally); `coverage_warnings()` flags instruments lacking val/test sources.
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

### LoRA training notebook (`notebooks/LoRA_MusicGen_VN.ipynb`)

Designed to run on Kaggle (reads `HF_TOKEN` from Kaggle Secrets; writes to `/kaggle/working/...`), not
locally. Flow, in order: download the exported HF dataset (`vn-traditional-instruments/vietnamese-traditional-instruments`)
→ load `train`/`validation`/`test` splits from each split's `metadata.jsonl`, checking for id leakage
across splits → load `facebook/musicgen-small`, freeze all base weights → attach `peft` `LoraConfig`
(`r=16`, `alpha=32`, `lora_dropout=0.05`) to `model.decoder` → encode each batch's audio through the
frozen EnCodec audio encoder into RVQ codes and apply MusicGen's *delay pattern* to build labels
(`make_delayed_labels` — this step is easy to get wrong: feeding raw, undelayed codes as labels trains a
different task than what `model.generate()` actually does at inference, and produces garbled audio) →
train with AdamW + cosine LR schedule, gradient accumulation, condition dropout (so CFG works correctly
at inference) → save `musicgen_vn_lora.pt` (LoRA-only state dict) whenever validation loss beats the
un-fine-tuned baseline → evaluate on the held-out test split per-instrument → run inference
(`generate_musicgen_vn`, CFG `guidance_scale=3.5`) comparing LoRA vs. base vs. a real reference clip.

Training captions are fixed, hand-written per-instrument English strings (`INSTRUMENT_CAPTIONS`), not the
per-clip bilingual captions produced by the `src/` pipeline (`prompt_en`/`prompt_vi` in `metadata.json`) —
those are deliberately not used for training, only for human review during data curation.

### Tests

Each `tests/test_*.py` corresponds to one `src/*.py` module/workflow (e.g. `test_dataset_splits.py` ↔
`dataset_splits.py`, `test_hf_export.py` ↔ `export_hf_dataset.py`) and builds its own temp directory tree
of fake `metadata.json`/`review.csv` fixtures rather than touching `data/`. There are no automated tests
for the LoRA notebook — it's validated by eyeballing loss curves/generated audio, run on Kaggle.
