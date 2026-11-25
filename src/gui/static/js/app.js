/* MusicGen·VN — Xưởng Âm (vanilla JS, no external libraries) */
(() => {
  "use strict";

  const $ = (s, el = document) => el.querySelector(s);
  const $$ = (s, el = document) => [...el.querySelectorAll(s)];
  const store = {
    get(k, d) { try { const v = localStorage.getItem("mgvn:" + k); return v === null ? d : JSON.parse(v); } catch { return d; } },
    set(k, v) { try { localStorage.setItem("mgvn:" + k, JSON.stringify(v)); } catch { /* ignore */ } },
  };

  // ---------------------------------------------------------------- music helpers
  const NOTE_NAMES = ["C", "C♯", "D", "D♯", "E", "F", "F♯", "G", "G♯", "A", "A♯", "B"];
  const SOLFEGE = ["Đô", "Đô♯", "Rê", "Rê♯", "Mi", "Fa", "Fa♯", "Sol", "Sol♯", "La", "La♯", "Si"];
  const midiToHz = (m) => 440 * Math.pow(2, (m - 69) / 12);
  const hzToMidi = (hz) => 69 + 12 * Math.log2(hz / 440);
  const noteName = (m) => NOTE_NAMES[((m % 12) + 12) % 12] + (Math.floor(m / 12) - 1);
  const solfege = (m) => SOLFEGE[((m % 12) + 12) % 12];
  const hzLabel = (hz) => { const m = Math.round(hzToMidi(hz)); return `${noteName(m)}`; };
  const fmtTime = (s) => { s = Math.max(0, s || 0); return `${Math.floor(s / 60)}:${String(Math.floor(s % 60)).padStart(2, "0")}`; };

  // ---------------------------------------------------------------- state
  const state = {
    instruments: [], byId: {}, presets: [],
    instrument: store.get("instrument", "dan_bau"),
    mode: "lora",
    f0type: "none",
    startMidi: 60, endMidi: 67,
    status: null,
    history: [], current: null,
    promptDirty: false,
    activeTrack: null,
  };

  // ---------------------------------------------------------------- theme
  const root = document.documentElement;
  const savedTheme = store.get("theme", null);
  if (savedTheme) root.dataset.theme = savedTheme;
  const isDark = () => root.dataset.theme ? root.dataset.theme === "dark" : matchMedia("(prefers-color-scheme: dark)").matches;
  $("#themeBtn").addEventListener("click", () => {
    root.dataset.theme = isDark() ? "light" : "dark";
    store.set("theme", root.dataset.theme);
    redrawAll();
  });
  matchMedia("(prefers-color-scheme: dark)").addEventListener?.("change", redrawAll);
  const cssVar = (n) => getComputedStyle(root).getPropertyValue(n).trim();

  // ---------------------------------------------------------------- masthead strings (16 dây đàn tranh)
  (() => { const s = $("#strings"); for (let i = 0; i < 16; i++) { const el = document.createElement("i"); el.style.animationDelay = `${(i * 0.07).toFixed(2)}s`; s.appendChild(el); } })();

  // ---------------------------------------------------------------- toast
  let toastTimer;
  function toast(msg, kind = "") {
    const t = $("#toast"); t.textContent = msg; t.className = "toast " + kind; t.hidden = false;
    clearTimeout(toastTimer); toastTimer = setTimeout(() => (t.hidden = true), kind === "error" ? 7000 : 3200);
  }

  // ---------------------------------------------------------------- engine status
  let pollTimer = null;
  async function pollStatus() {
    try {
      const r = await fetch("/api/status"); const s = await r.json();
      state.status = s; renderStatus();
      clearTimeout(pollTimer);
      if (s.state === "idle" || s.state === "loading") pollTimer = setTimeout(pollStatus, 1500);
    } catch {
      $("#engineText").textContent = "Mất kết nối server";
      $("#enginePill").dataset.state = "error";
      pollTimer = setTimeout(pollStatus, 3000);
    }
  }
  function renderStatus() {
    const s = state.status; if (!s) return;
    const pill = $("#enginePill"); pill.dataset.state = s.state;
    const label = { idle: "Chờ nạp mô hình…", loading: s.message, ready: `Sẵn sàng · ${shortDevice(s.device)}`, error: "Lỗi nạp mô hình" }[s.state];
    $("#engineText").textContent = label;
    pill.title = s.message || "";
    $("#ecBase").textContent = s.base_model || "—";
    $("#ecCkpt").textContent = s.checkpoint ? `${s.checkpoint}${s.checkpoint_mb ? ` · ${s.checkpoint_mb} MB` : ""}` : "—";
    $("#ecLora").textContent = s.lora ? `r=${s.lora.r} · α=${s.lora.alpha} · ${s.lora.targets.join("/")}` : "—";
    $("#ecF0").textContent = s.state === "ready" ? (s.has_f0_encoder ? "FiLM · có" : "không có") : "—";
    $("#ecDevice").textContent = s.state === "ready" ? `${s.device} · ${s.dtype}` : (s.state === "error" ? s.message : "—");
    $("#ecDevice").title = s.message || "";
    $("#retryBtn").hidden = s.state !== "error";
    updateEta();
  }
  const shortDevice = (d) => (d || "").replace(/^cuda \((.*)\)$/, "GPU $1").replace(/^cpu$/, "CPU");
  $("#retryBtn").addEventListener("click", async () => { await fetch("/api/load", { method: "POST" }); pollStatus(); });

  // ---------------------------------------------------------------- catalogue
  async function loadCatalogue() {
    const r = await fetch("/api/presets"); const d = await r.json();
    state.instruments = d.instruments; state.presets = d.presets;
    state.byId = Object.fromEntries(d.instruments.map((i) => [i.id, i]));
    if (!state.byId[state.instrument]) state.instrument = d.instruments[0].id;

    const grid = $("#instGrid");
    grid.innerHTML = "";
    for (const inst of d.instruments) {
      const b = document.createElement("button");
      b.type = "button"; b.className = "inst"; b.dataset.id = inst.id; b.setAttribute("role", "radio");
      b.innerHTML = `<svg aria-hidden="true"><use href="#g-${inst.id}"/></svg><b>${inst.name}</b><span>${inst.family}</span>`;
      b.addEventListener("click", () => selectInstrument(inst.id, true));
      grid.appendChild(b);
    }
    const row = $("#presetRow"); row.innerHTML = "";
    for (const p of d.presets) {
      const b = document.createElement("button"); b.type = "button"; b.className = "preset"; b.textContent = p.label;
      b.addEventListener("click", () => applyPreset(p)); row.appendChild(b);
    }
    selectInstrument(state.instrument, true);
  }

  function selectInstrument(id, resetNotes) {
    const prevCaption = state.byId[state.instrument]?.caption;
    state.instrument = id; store.set("instrument", id);
    $$(".inst").forEach((b) => b.setAttribute("aria-checked", String(b.dataset.id === id)));
    const inst = state.byId[id];
    const p = $("#promptInput");
    if (!state.promptDirty || p.value.trim() === "" || p.value === prevCaption) { p.value = inst.caption; state.promptDirty = false; }
    if (resetNotes) { state.startMidi = Math.round(hzToMidi(inst.default_hz)); state.endMidi = state.startMidi + 7; clampNotes(); }
    renderF0();
  }

  function applyPreset(p) {
    state.promptDirty = false;
    selectInstrument(p.instrument, true);
    setMode(p.mode);
    setF0Type(p.f0.type);
    if (p.f0.hz) state.startMidi = Math.round(hzToMidi(p.f0.hz));
    if (p.f0.hz_end) state.endMidi = Math.round(hzToMidi(p.f0.hz_end));
    clampNotes();
    setSlider("#cfgIn", p.cfg_scale); setSlider("#tempIn", p.temperature);
    $("#seedIn").value = p.seed ?? "";
    renderF0(); updateAdvSummary();
    toast(`Đã áp dụng mẫu “${p.label}”`);
  }

  // ---------------------------------------------------------------- mode + F0 controls
  function setMode(mode) {
    state.mode = mode;
    $$("#modeSeg button").forEach((b) => { const on = b.dataset.mode === mode; b.classList.toggle("on", on); b.setAttribute("aria-checked", String(on)); });
    const off = mode === "base";
    $("#f0Block").classList.toggle("disabled", off);
    $("#f0Hint").textContent = off ? "mô hình gốc không có nhánh F0" : (mode === "compare" ? "chỉ áp cho LoRA" : "FiLM trên 24 lớp decoder");
    updateEta();
  }
  $$("#modeSeg button").forEach((b) => b.addEventListener("click", () => setMode(b.dataset.mode)));

  function setF0Type(t) {
    state.f0type = t;
    $$("#f0Chips button").forEach((b) => b.classList.toggle("on", b.dataset.f0 === t));
    $("#f0Detail").hidden = t === "none";
    $("#endStepper").hidden = t !== "glide";
    $("#startLabel").textContent = t === "glide" ? "Từ" : "Nốt";
    renderF0();
  }
  $$("#f0Chips button").forEach((b) => b.addEventListener("click", () => setF0Type(b.dataset.f0)));

  function clampNotes() {
    const inst = state.byId[state.instrument]; if (!inst) return;
    const lo = Math.ceil(hzToMidi(inst.range_hz[0])), hi = Math.floor(hzToMidi(inst.range_hz[1]));
    state.startMidi = Math.min(hi, Math.max(lo, state.startMidi));
    state.endMidi = Math.min(hi, Math.max(lo, state.endMidi));
  }
  $$(".stepper").forEach((st) => {
    st.addEventListener("click", (e) => {
      const btn = e.target.closest(".step"); if (!btn) return;
      const key = st.dataset.target === "end" ? "endMidi" : "startMidi";
      state[key] += Number(btn.dataset.dir) * (e.shiftKey ? 12 : 1);
      clampNotes(); renderF0();
    });
  });

  function targetCurve(type, startHz, endHz, dur, n = 200) {
    const out = new Float32Array(n);
    for (let i = 0; i < n; i++) {
      const t = (i / (n - 1)) * dur;
      if (type === "note") out[i] = startHz;
      else if (type === "glide") {
        let x = Math.min(1, Math.max(0, (t / dur - 0.15) / 0.55)); x = 0.5 - 0.5 * Math.cos(Math.PI * x);
        out[i] = Math.exp(Math.log(startHz) + (Math.log(endHz) - Math.log(startHz)) * x);
      } else {
        const depth = Math.min(1, Math.max(0, (t - 0.4) / 0.6)) * 35;
        out[i] = startHz * Math.pow(2, (depth * Math.sin(2 * Math.PI * 5.5 * t)) / 1200);
      }
    }
    return out;
  }

  function renderF0() {
    const [sEl, eEl] = [$('.stepper[data-target="start"]'), $('.stepper[data-target="end"]')];
    for (const [el, m] of [[sEl, state.startMidi], [eEl, state.endMidi]]) {
      $(".note-name", el).textContent = `${noteName(m)}`;
      $(".note-hz", el).textContent = `${solfege(m)} · ${midiToHz(m).toFixed(1)} Hz`;
    }
    drawF0Preview();
  }

  function drawF0Preview() {
    const cv = $("#f0Preview"); if ($("#f0Detail").hidden) return;
    const { ctx, w, h } = fitCanvas(cv);
    ctx.clearRect(0, 0, w, h);
    const dur = Number($("#durIn").value);
    const curve = targetCurve(state.f0type, midiToHz(state.startMidi), midiToHz(state.endMidi), dur);
    const ms = [...curve].map(hzToMidi);
    let lo = Math.min(...ms) - 2, hi = Math.max(...ms) + 2;
    // semitone grid
    ctx.strokeStyle = cssVar("--line"); ctx.lineWidth = 1; ctx.font = `10px ${cssVar("--font-mono")}`; ctx.fillStyle = cssVar("--muted");
    for (let m = Math.ceil(lo); m <= hi; m++) {
      const y = h - ((m - lo) / (hi - lo)) * h;
      ctx.globalAlpha = m % 12 === 0 ? 1 : 0.45;
      ctx.beginPath(); ctx.moveTo(0, y); ctx.lineTo(w, y); ctx.stroke();
      if (m % 12 === 0 || hi - lo < 9) { ctx.globalAlpha = 0.9; ctx.fillText(noteName(m), 6, y - 3); }
    }
    ctx.globalAlpha = 1;
    ctx.strokeStyle = cssVar("--f0-target"); ctx.lineWidth = 2; ctx.setLineDash([6, 4]);
    ctx.beginPath();
    ms.forEach((m, i) => { const x = (i / (ms.length - 1)) * w, y = h - ((m - lo) / (hi - lo)) * h; i ? ctx.lineTo(x, y) : ctx.moveTo(x, y); });
    ctx.stroke(); ctx.setLineDash([]);
    ctx.fillStyle = cssVar("--muted"); ctx.textAlign = "right"; ctx.fillText(`${dur.toFixed(1)} s`, w - 6, h - 6); ctx.textAlign = "left";
  }

  // ---------------------------------------------------------------- sliders
  function paintSlider(el) { const p = ((el.value - el.min) / (el.max - el.min)) * 100; el.style.setProperty("--p", p + "%"); }
  function setSlider(sel, v) { const el = $(sel); el.value = v; el.dispatchEvent(new Event("input")); }
  const sliderFmt = { durIn: (v) => `${Number(v).toFixed(1)} s`, cfgIn: (v) => Number(v).toFixed(1), tempIn: (v) => Number(v).toFixed(2), topPIn: (v) => Number(v).toFixed(2) };
  for (const id of Object.keys(sliderFmt)) {
    const el = $("#" + id), out = $("#" + id.replace("In", "Out"));
    el.addEventListener("input", () => { out.textContent = sliderFmt[id](el.value); paintSlider(el); updateAdvSummary(); if (id === "durIn") { drawF0Preview(); updateEta(); } });
    paintSlider(el);
  }
  function updateAdvSummary() {
    $("#advSummary").textContent = `${Number($("#durIn").value).toFixed(1)}s · cfg ${$("#cfgIn").value} · T ${$("#tempIn").value} · seed ${$("#seedIn").value || "∗"}`;
  }
  $("#seedIn").addEventListener("input", updateAdvSummary);
  $("#diceBtn").addEventListener("click", () => { $("#seedIn").value = Math.floor(Math.random() * 1e6); updateAdvSummary(); });
  $("#promptInput").addEventListener("input", () => (state.promptDirty = true));
  $("#resetPromptBtn").addEventListener("click", () => { $("#promptInput").value = state.byId[state.instrument].caption; state.promptDirty = false; });
  updateAdvSummary();

  // ---------------------------------------------------------------- ETA
  function rtfEstimate() {
    const learned = store.get("rtf", null);
    if (learned) return learned;
    return (state.status?.device || "").startsWith("cuda") ? 3.0 : 7.5;
  }
  function estimateSeconds() {
    const n = state.mode === "compare" ? 2 : 1;
    return n * (Number($("#durIn").value) * rtfEstimate() + 1.5) + (state.mode === "compare" ? 1.5 : 0);
  }
  function updateEta() { $("#generateEta").textContent = `≈ ${Math.round(estimateSeconds())} s`; }

  // ---------------------------------------------------------------- generate
  let busy = false;
  async function generate() {
    if (busy) return;
    const st = state.status?.state;
    if (st === "error") { toast("Mô hình chưa nạp được — bấm “Nạp lại” ở thẻ trạng thái.", "error"); return; }
    if (st === "loading" || st === "idle") { toast("Mô hình đang được nạp, vui lòng đợi vài giây…"); return; }

    const dur = Number($("#durIn").value);
    const f0 = state.f0type === "none" ? { type: "none" } : {
      type: state.f0type, hz: +midiToHz(state.startMidi).toFixed(2),
      ...(state.f0type === "glide" ? { hz_end: +midiToHz(state.endMidi).toFixed(2) } : {}),
    };
    const seedRaw = $("#seedIn").value.trim();
    const body = {
      instrument: state.instrument, prompt: $("#promptInput").value.trim() || null, mode: state.mode,
      duration: dur, cfg_scale: +$("#cfgIn").value, temperature: +$("#tempIn").value, top_p: +$("#topPIn").value,
      seed: seedRaw === "" ? -1 : Math.max(0, parseInt(seedRaw, 10) || 0), f0,
    };

    busy = true; setLoading(true);
    try {
      const r = await fetch("/api/generate", { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify(body) });
      const d = await r.json().catch(() => ({}));
      if (!r.ok) throw new Error(errText(d) || `HTTP ${r.status}`);
      const gens = d.variants.filter((v) => v.rtf);
      if (gens.length) { const avg = gens.reduce((a, v) => a + v.rtf, 0) / gens.length; store.set("rtf", +(0.5 * avg + 0.5 * rtfEstimate()).toFixed(2)); }
      d._time = new Date();
      state.history.unshift(d); state.history = state.history.slice(0, 12);
      showResult(d);
    } catch (e) {
      toast("Không sinh được âm thanh: " + e.message, "error");
      setLoading(false, true);
    } finally {
      busy = false; updateEta();
    }
  }
  const errText = (d) => typeof d.detail === "string" ? d.detail : Array.isArray(d.detail) ? d.detail.map((x) => `${x.loc?.slice(-1)[0]}: ${x.msg}`).join("; ") : "";
  $("#generateBtn").addEventListener("click", generate);

  let loadTimer = null;
  function setLoading(on, restorePrev = false) {
    document.body.classList.toggle("casting", on);
    $("#generateBtn").disabled = on;
    $("#generateLabel").textContent = on ? "Đang sinh…" : "Sinh âm thanh";
    clearInterval(loadTimer);
    if (on) {
      pauseAll();
      $("#viewEmpty").hidden = true; $("#viewResult").hidden = true; $("#viewLoading").hidden = false;
      const inst = state.byId[state.instrument];
      $("#loadingTitle").textContent = `Đang sinh ${inst.name}${state.mode === "compare" ? " · LoRA và Gốc" : state.mode === "base" ? " · mô hình gốc" : ""}`;
      $("#loadingHint").textContent = `Sinh tự hồi quy ${Math.round(Number($("#durIn").value) * 50)} khung EnCodec × 4 codebook, CFG nhân đôi batch · ${shortDevice(state.status?.device)}`;
      const est = estimateSeconds(), t0 = performance.now();
      loadTimer = setInterval(() => {
        const el = (performance.now() - t0) / 1000;
        $("#loadingTimer").textContent = `${el.toFixed(1)} s / ≈ ${Math.round(est)} s`;
        $("#loadingBar").style.width = `${Math.min(96, 100 * (1 - Math.exp(-el / (est * 0.7))))}%`;
      }, 100);
    } else {
      $("#viewLoading").hidden = true;
      if (restorePrev) { if (state.current) $("#viewResult").hidden = false; else $("#viewEmpty").hidden = false; }
    }
  }

  // ---------------------------------------------------------------- result rendering
  const F0_LABEL = { none: "tự do", note: "giữ nốt", glide: "luyến", vibrato: "rung" };
  function showResult(d) {
    setLoading(false);
    pauseAll();
    state.current = d;
    $("#viewEmpty").hidden = true; $("#viewResult").hidden = false;

    const f0 = d.params.f0;
    $("#takeEyebrow").textContent = `Bản ${d.id} · ${d.mode === "compare" ? "so sánh A/B" : d.mode === "base" ? "mô hình gốc" : "LoRA"}`;
    $("#takeTitle").textContent = d.instrument_name;
    $("#takePrompt").textContent = `“${d.prompt}”`;
    const f0Txt = f0.type === "none" ? "tự do" : f0.type === "glide" ? `${hzLabel(f0.hz)}→${hzLabel(f0.hz_end)}` : `${F0_LABEL[f0.type]} ${hzLabel(f0.hz)}`;
    $("#takeTags").innerHTML = [
      ["seed", d.seed], ["cfg", d.params.cfg_scale], ["T", d.params.temperature], ["top-p", d.params.top_p],
      ["F0", f0Txt], ["dài", `${d.duration}s`],
    ].map(([k, v]) => `<span class="tag">${k} <b>${v}</b></span>`).join("");
    const note = $("#takeNote"); note.hidden = !d.note; note.textContent = d.note || "";

    const wrap = $("#tracks"); wrap.innerHTML = "";
    for (const v of d.variants) wrap.appendChild(buildTrack(v, d));
    renderHistory();
    requestAnimationFrame(redrawAll);
    const first = $(".track", wrap); if (first) first._audio.play().catch(() => {});
  }

  function buildTrack(v, take) {
    const el = $("#trackTpl").content.firstElementChild.cloneNode(true);
    el.dataset.key = v.key;
    $(".track-label", el).textContent = v.label;
    $(".track-label", el).innerHTML = $(".track-label", el).innerHTML.replace(/F0/g, '<span class="fig">F0</span>');
    const audio = $("audio", el); audio.src = v.audio_url;
    const dl = $(".dl", el); dl.href = v.audio_url; dl.setAttribute("download", v.audio_url.split("/").pop());
    el._v = v; el._take = take; el._audio = audio;
    el._specBase = makeSpecImage(v.analysis.mel);

    const a = v.analysis;
    const target = v.key === "lora" && take.f0_target ? median(take.f0_target) : null;
    const cents = target && a.median_f0 ? 1200 * Math.log2(a.median_f0 / target) : null;
    const cls = cents === null ? "" : Math.abs(cents) < 50 ? "good" : Math.abs(cents) < 200 ? "warn" : "bad";
    const rows = [
      ["Thời gian sinh", v.elapsed != null ? `${v.elapsed.toFixed(1)} s` : "—"],
      ["RTF", v.rtf != null ? v.rtf.toFixed(2) : "—"],
      ["F0 trung vị", a.median_f0 ? `${a.median_f0.toFixed(0)} Hz · ${hzLabel(a.median_f0)}` : "không xác định"],
      ...(target ? [["Lệch mục tiêu", cents !== null ? `${cents > 0 ? "+" : ""}${cents.toFixed(0)} cent` : "—", cls]] : []),
      ["Có cao độ", `${Math.round(a.voiced_ratio * 100)}%`],
      ["Đỉnh · RMS", `${a.peak.toFixed(2)} · ${a.rms_db.toFixed(0)} dB`],
    ];
    $(".metrics", el).innerHTML = rows.map(([k, val, c]) => `<div><dt>${k}</dt><dd class="${c || ""}">${val}</dd></div>`).join("");

    const btn = $(".play-btn", el);
    btn.addEventListener("click", () => (audio.paused ? audio.play() : audio.pause()));
    audio.addEventListener("play", () => { pauseAll(audio); el.classList.add("playing"); state.activeTrack = el; tick(); });
    audio.addEventListener("pause", () => el.classList.remove("playing"));
    audio.addEventListener("ended", () => { el.classList.remove("playing"); drawTrack(el); });
    audio.addEventListener("loadedmetadata", () => updateTime(el));
    const seek = (e) => {
      const r = e.currentTarget.getBoundingClientRect();
      if (audio.duration) { audio.currentTime = ((e.clientX - r.left) / r.width) * audio.duration; drawTrack(el); updateTime(el); }
    };
    $(".wave", el).addEventListener("click", seek); $(".spec", el).addEventListener("click", seek);
    return el;
  }

  function pauseAll(except) { $$(".track audio").forEach((a) => { if (a !== except) a.pause(); }); }
  function tick() {
    const el = state.activeTrack;
    if (!el || el._audio.paused) return;
    drawTrack(el); updateTime(el);
    requestAnimationFrame(tick);
  }
  function updateTime(el) { $(".track-time", el).textContent = `${fmtTime(el._audio.currentTime)} / ${fmtTime(el._audio.duration || el._v.analysis.duration)}`; }
  const median = (arr) => { const s = [...arr].sort((a, b) => a - b); return s[Math.floor(s.length / 2)]; };

  // ---------------------------------------------------------------- canvas drawing
  function fitCanvas(cv) {
    const dpr = Math.min(2, window.devicePixelRatio || 1);
    const w = cv.clientWidth, h = cv.clientHeight;
    if (cv.width !== Math.round(w * dpr) || cv.height !== Math.round(h * dpr)) { cv.width = Math.round(w * dpr); cv.height = Math.round(h * dpr); }
    const ctx = cv.getContext("2d"); ctx.setTransform(dpr, 0, 0, dpr, 0, 0);
    return { ctx, w, h };
  }

  // lacquer colormap: sơn đen -> đỏ son -> vàng lá -> giấy dó
  const LUT = (() => {
    const stops = [[0, [23, 14, 11]], [0.3, [62, 18, 16]], [0.55, [150, 40, 24]], [0.75, [222, 120, 40]], [0.9, [246, 196, 98]], [1, [253, 241, 214]]];
    const lut = new Uint8ClampedArray(256 * 3);
    for (let i = 0; i < 256; i++) {
      const x = i / 255; let k = 0; while (k < stops.length - 2 && x > stops[k + 1][0]) k++;
      const [x0, c0] = stops[k], [x1, c1] = stops[k + 1], t = (x - x0) / (x1 - x0);
      for (let j = 0; j < 3; j++) lut[i * 3 + j] = c0[j] + (c1[j] - c0[j]) * t;
    }
    return lut;
  })();

  function makeSpecImage(mel) {
    const bytes = Uint8Array.from(atob(mel.data), (c) => c.charCodeAt(0));
    const off = document.createElement("canvas"); off.width = mel.cols; off.height = mel.rows;
    const ctx = off.getContext("2d"); const img = ctx.createImageData(mel.cols, mel.rows);
    for (let r = 0; r < mel.rows; r++) {
      for (let c = 0; c < mel.cols; c++) {
        const v = bytes[r * mel.cols + c], p = ((mel.rows - 1 - r) * mel.cols + c) * 4;
        img.data[p] = LUT[v * 3]; img.data[p + 1] = LUT[v * 3 + 1]; img.data[p + 2] = LUT[v * 3 + 2]; img.data[p + 3] = 255;
      }
    }
    ctx.putImageData(img, 0, 0);
    return off;
  }

  function hzToY(hz, freqs, h) {
    const n = freqs.length;
    if (hz <= freqs[0]) return h;
    if (hz >= freqs[n - 1]) return 0;
    let lo = 0, hi = n - 1;
    while (hi - lo > 1) { const mid = (lo + hi) >> 1; if (freqs[mid] <= hz) lo = mid; else hi = mid; }
    const frac = lo + (hz - freqs[lo]) / (freqs[hi] - freqs[lo]);
    return h - (frac / (n - 1)) * h;
  }

  function drawTrack(el) {
    const v = el._v, a = v.analysis, audio = el._audio;
    const prog = audio.duration ? audio.currentTime / audio.duration : 0;
    const accent = getComputedStyle(el).getPropertyValue("--accent").trim();

    // waveform
    { const { ctx, w, h } = fitCanvas($(".wave", el));
      ctx.clearRect(0, 0, w, h);
      const peaks = a.peaks, n = peaks.length, maxP = Math.max(0.05, ...peaks);
      const bars = Math.max(40, Math.floor(w / 3)), bw = w / bars, mid = h / 2;
      const rest = cssVar("--line-strong");
      for (let i = 0; i < bars; i++) {
        const i0 = Math.floor((i / bars) * n), i1 = Math.max(i0 + 1, Math.floor(((i + 1) / bars) * n));
        let p = 0; for (let k = i0; k < i1; k++) p = Math.max(p, peaks[k]);
        const bh = Math.max(1.5, (p / maxP) * (h * 0.46));
        ctx.fillStyle = (i + 0.5) / bars <= prog ? accent : rest;
        ctx.fillRect(i * bw + 0.5, mid - bh, Math.max(1, bw - 1.2), bh * 2);
      }
    }

    // spectrogram + F0 overlay + playhead
    { const { ctx, w, h } = fitCanvas($(".spec", el));
      ctx.imageSmoothingEnabled = true; ctx.imageSmoothingQuality = "high";
      ctx.drawImage(el._specBase, 0, 0, w, h);
      const freqs = a.mel.freqs;
      // frequency ticks
      ctx.font = `10px ${cssVar("--font-mono")}`; ctx.textBaseline = "middle";
      for (const f of [500, 1000, 2000, 4000]) {
        const y = hzToY(f, freqs, h);
        ctx.strokeStyle = "rgba(255,240,210,.10)"; ctx.beginPath(); ctx.moveTo(34, y); ctx.lineTo(w, y); ctx.stroke();
        ctx.fillStyle = "rgba(255,240,210,.55)"; ctx.fillText(f >= 1000 ? `${f / 1000}k` : String(f), 6, y);
      }
      if ($("#overlayToggle").checked) {
        const dur = a.duration;
        const tgt = v.key === "lora" ? el._take.f0_target : null;
        if (tgt) {
          ctx.strokeStyle = cssVar("--f0-target"); ctx.lineWidth = 2; ctx.setLineDash([6, 4]); ctx.beginPath();
          tgt.forEach((hz, i) => { const x = (i / 50 / dur) * w, y = hzToY(hz, freqs, h); i ? ctx.lineTo(x, y) : ctx.moveTo(x, y); });
          ctx.stroke(); ctx.setLineDash([]);
        }
        ctx.strokeStyle = cssVar("--f0-meas"); ctx.lineWidth = 2.2; ctx.lineJoin = "round";
        ctx.shadowColor = "rgba(0,0,0,.6)"; ctx.shadowBlur = 3;
        ctx.beginPath(); let pen = false;
        a.f0_track.forEach((hz, i) => {
          if (hz == null) { pen = false; return; }
          const x = (i / a.f0_fps / dur) * w, y = hzToY(hz, freqs, h);
          pen ? ctx.lineTo(x, y) : ctx.moveTo(x, y); pen = true;
        });
        ctx.stroke(); ctx.shadowBlur = 0;
      }
      if (prog > 0) {
        ctx.strokeStyle = "rgba(255,248,230,.9)"; ctx.lineWidth = 1.5;
        ctx.beginPath(); ctx.moveTo(prog * w, 0); ctx.lineTo(prog * w, h); ctx.stroke();
      }
    }
  }

  function redrawAll() { $$(".track").forEach(drawTrack); drawF0Preview(); }
  $("#overlayToggle").addEventListener("change", redrawAll);
  let resizeRaf; new ResizeObserver(() => { cancelAnimationFrame(resizeRaf); resizeRaf = requestAnimationFrame(redrawAll); }).observe(document.body);

  // ---------------------------------------------------------------- history
  function renderHistory() {
    const list = $("#historyList"); list.innerHTML = "";
    $("#historyBlock").hidden = state.history.length < 2;
    state.history.forEach((d) => {
      const li = document.createElement("li"); const b = document.createElement("button"); b.type = "button";
      if (d === state.current) b.classList.add("current");
      const f0 = d.params.f0;
      b.innerHTML = `<svg aria-hidden="true"><use href="#g-${d.instrument}"/></svg>
        <span class="h-main"><b>${d.instrument_name}</b><span>${d.mode === "compare" ? "A/B" : d.mode === "base" ? "Gốc" : "LoRA"} · F0 ${f0.type === "none" ? "tự do" : F0_LABEL[f0.type] + " " + hzLabel(f0.hz)} · seed ${d.seed}</span></span>
        <span class="h-time">${d._time.toLocaleTimeString("vi-VN", { hour: "2-digit", minute: "2-digit", second: "2-digit" })}</span>`;
      b.addEventListener("click", () => showResult(d));
      li.appendChild(b); list.appendChild(li);
    });
  }

  // ---------------------------------------------------------------- keyboard
  document.addEventListener("keydown", (e) => {
    if ((e.ctrlKey || e.metaKey) && e.key === "Enter") { e.preventDefault(); generate(); return; }
    const typing = /^(INPUT|TEXTAREA|SELECT)$/.test(document.activeElement?.tagName) || document.activeElement?.isContentEditable;
    if (e.code === "Space" && !typing && !e.target.closest?.("button")) {
      const el = state.activeTrack && document.body.contains(state.activeTrack) ? state.activeTrack : $(".track");
      if (el) { e.preventDefault(); el._audio.paused ? el._audio.play() : el._audio.pause(); }
    }
  });

  // ---------------------------------------------------------------- boot
  setMode("lora"); setF0Type("none");
  loadCatalogue().catch((e) => toast("Không tải được danh mục nhạc cụ: " + e.message, "error"));
  pollStatus();
})();
