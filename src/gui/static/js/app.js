/* MusicGen-VN Studio — frontend (vanilla JS, no external libraries). API: see src/gui/app.py */
(() => {
  "use strict";

  const $ = (s, el = document) => el.querySelector(s);
  const $$ = (s, el = document) => [...el.querySelectorAll(s)];
  const SVG_NS = "http://www.w3.org/2000/svg";
  const store = {
    get(k, d) { try { const v = localStorage.getItem("mgvn:" + k); return v === null ? d : JSON.parse(v); } catch { return d; } },
    set(k, v) { try { localStorage.setItem("mgvn:" + k, JSON.stringify(v)); } catch { /* storage unavailable */ } },
  };
  // No thousands grouping: in vi-VN "1.016 Hz" would read as a decimal.
  const num = (x, d = 1) => Number(x).toLocaleString("vi-VN", { minimumFractionDigits: d, maximumFractionDigits: d, useGrouping: false });
  const sentenceCase = (s) => s.replace(/(?<=\s)\S/g, (c) => c.toLowerCase());

  // ------------------------------------------------------------------ pitch helpers
  // Vietnamese traditional solfège for the pentatonic notes the đàn tranh is tuned to.
  const PENTA = { 0: "Hò", 2: "Xự", 5: "Xang", 7: "Xê", 9: "Cống" };
  const WESTERN = ["C", "C♯", "D", "D♯", "E", "F", "F♯", "G", "G♯", "A", "A♯", "B"];
  const midiToHz = (m) => 440 * Math.pow(2, (m - 69) / 12);
  const hzToMidi = (hz) => 69 + 12 * Math.log2(hz / 440);
  const pc = (m) => ((m % 12) + 12) % 12;
  const octave = (m) => Math.floor(m / 12) - 1;
  const western = (m) => WESTERN[pc(m)] + octave(m);
  const viName = (m) => (PENTA[pc(m)] || western(m)) + octave(m);
  const nearestWestern = (hz) => western(Math.round(hzToMidi(hz)));

  // ------------------------------------------------------------------ state
  const state = {
    instruments: [], byId: {}, presets: [],
    inst: store.get("instrument", "dan_bau"),
    mode: "lora", f0: "none",
    notes: [], start: 60, end: 67, nextGlideEnd: true,
    status: null, history: [], current: null, active: null, promptEdited: false, busy: false,
  };

  // ------------------------------------------------------------------ theme
  const root = document.documentElement;
  const savedTheme = store.get("theme", null);
  if (savedTheme) root.dataset.theme = savedTheme;
  const darkNow = () => (root.dataset.theme ? root.dataset.theme === "dark" : matchMedia("(prefers-color-scheme: dark)").matches);
  const css = (n) => getComputedStyle(root).getPropertyValue(n).trim();
  $("#themeBtn").addEventListener("click", () => {
    root.dataset.theme = darkNow() ? "light" : "dark";
    store.set("theme", root.dataset.theme);
    rethemeLanes();
  });
  matchMedia("(prefers-color-scheme: dark)").addEventListener?.("change", rethemeLanes);

  // ------------------------------------------------------------------ engine status
  let pollTimer;
  async function poll() {
    clearTimeout(pollTimer);
    try {
      const s = await (await fetch("/api/status")).json();
      state.status = s; renderStatus();
      if (s.state === "idle" || s.state === "loading") pollTimer = setTimeout(poll, 1500);
    } catch {
      setStatus("error", "Không kết nối được server. Kiểm tra cửa sổ chạy run.py.");
      pollTimer = setTimeout(poll, 3000);
    }
  }
  const deviceName = (d) => (d || "").startsWith("cuda") ? "GPU " + (d.match(/\((.*)\)/)?.[1] || "CUDA") : "CPU";
  function setStatus(st, text) { $("#status").dataset.state = st; $("#statusText").textContent = text; }
  function renderStatus() {
    const s = state.status;
    const text = {
      idle: "Đang chuẩn bị nạp mô hình…",
      loading: s.message,
      ready: `Mô hình sẵn sàng trên ${deviceName(s.device)}`,
      error: "Không nạp được mô hình. Xem chi tiết ở phần Thông tin mô hình.",
    }[s.state];
    setStatus(s.state, text);
    const rows = [
      ["Mô hình nền", s.base_model],
      ["Checkpoint", s.checkpoint + (s.checkpoint_mb ? `, ${num(s.checkpoint_mb, 1)} MB` : "")],
      ["LoRA", s.lora ? `hạng ${s.lora.r}, alpha ${s.lora.alpha}, gắn vào ${s.lora.targets.join(", ")}` : "—"],
      ["Nhánh cao độ", s.state === "ready" ? (s.has_f0_encoder ? `Có, ${s.f0_mode || "FiLM"}` : "Không có trong checkpoint") : "—"],
      ["Tham số đã huấn luyện", s.trainable_params ? s.trainable_params.toLocaleString("vi-VN") : "—"],
      ["Thiết bị", s.state === "ready" ? `${deviceName(s.device)}, ${s.dtype}` : "—"],
      ["Thời gian nạp", s.load_seconds ? `${num(s.load_seconds, 1)} s` : "—"],
      ...(s.state === "error" ? [["Lỗi", s.message]] : []),
    ];
    $("#modelInfo").innerHTML = rows.map(([k, v]) => `<dt>${k}</dt><dd>${escapeHtml(String(v ?? "—"))}</dd>`).join("");
    $("#reloadBtn").hidden = s.state !== "error";
    updateGoNote();
  }
  $("#reloadBtn").addEventListener("click", async () => { await fetch("/api/load", { method: "POST" }); poll(); });
  const escapeHtml = (s) => s.replace(/[&<>"]/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;" }[c]));

  // ------------------------------------------------------------------ instruments + suggestions
  async function loadCatalogue() {
    const d = await (await fetch("/api/presets")).json();
    state.instruments = d.instruments; state.presets = d.presets;
    state.byId = Object.fromEntries(d.instruments.map((i) => [i.id, i]));
    if (!state.byId[state.inst]) state.inst = d.instruments[0].id;
    const tabs = $("#instTabs");
    tabs.innerHTML = "";
    d.instruments.forEach((inst) => {
      const b = document.createElement("button");
      b.type = "button"; b.className = "inst-tab"; b.setAttribute("role", "tab"); b.dataset.id = inst.id; b.textContent = sentenceCase(inst.name);
      b.addEventListener("click", () => selectInstrument(inst.id));
      tabs.appendChild(b);
    });
    tabs.addEventListener("keydown", (e) => {
      if (e.key !== "ArrowRight" && e.key !== "ArrowLeft") return;
      const ids = state.instruments.map((i) => i.id);
      const next = ids[(ids.indexOf(state.inst) + (e.key === "ArrowRight" ? 1 : ids.length - 1)) % ids.length];
      selectInstrument(next); $(`.inst-tab[data-id="${next}"]`).focus();
    });
    selectInstrument(state.inst);
  }

  const DESCRIPTIONS = {
    dan_bau: "Đàn một dây. Người chơi uốn cần đàn để luyến và rung, nên cao độ trượt liên tục giữa các nốt.",
    dan_tranh: "Đàn tranh nhiều dây, lên dây theo ngũ cung. Tiếng gảy rõ nét, tay trái nhấn dây để luyến láy.",
    sao_truc: "Sáo ngang bằng tre. Tiếng hơi trong, nhiều luyến hơi và rung hơi ở cuối nốt.",
  };

  function selectInstrument(id) {
    const prevCaption = state.byId[state.inst]?.caption;
    state.inst = id; store.set("instrument", id);
    const inst = state.byId[id];
    $$(".inst-tab").forEach((b) => { const on = b.dataset.id === id; b.setAttribute("aria-selected", String(on)); b.tabIndex = on ? 0 : -1; });
    $("#instDesc").textContent = DESCRIPTIONS[id] || inst.family;
    const p = $("#prompt");
    if (!state.promptEdited || !p.value.trim() || p.value === prevCaption) { p.value = inst.caption; state.promptEdited = false; }

    const lo = Math.ceil(hzToMidi(inst.range_hz[0])), hi = Math.floor(hzToMidi(inst.range_hz[1]));
    state.notes = [];
    for (let m = lo; m <= hi; m++) if (PENTA[pc(m)] !== undefined) state.notes.push(m);
    const target = hzToMidi(inst.default_hz);
    const si = state.notes.reduce((best, m, i) => (Math.abs(m - target) < Math.abs(state.notes[best] - target) ? i : best), 0);
    state.start = state.notes[si];
    state.end = state.notes[Math.min(state.notes.length - 1, si + 3)];
    state.nextGlideEnd = true;
    renderSuggestions(); drawStrings(); renderReadout(); updateTweakSummary();
  }

  function snapToNote(hz) {
    const m = hzToMidi(hz);
    return state.notes.reduce((a, b) => (Math.abs(b - m) < Math.abs(a - m) ? b : a), state.notes[0]);
  }

  function presetText(p) {
    const f = p.f0;
    let t = f.type === "none" ? "Để mô hình tự chọn cao độ"
      : f.type === "note" ? `Giữ nốt ${viName(snapToNote(f.hz))}`
      : f.type === "glide" ? `Luyến ${viName(snapToNote(f.hz))} lên ${viName(snapToNote(f.hz_end))}`
      : `Rung quanh ${viName(snapToNote(f.hz))}`;
    if (p.mode === "compare") t += ", so với mô hình gốc";
    return t;
  }
  function renderSuggestions() {
    let el = $("#suggest");
    if (!el) { el = document.createElement("p"); el.id = "suggest"; el.className = "suggest hint"; $("#instDesc").after(el); }
    const list = state.presets.filter((p) => p.instrument === state.inst);
    el.innerHTML = list.length ? "Thử nhanh: " : "";
    list.forEach((p, i) => {
      const b = document.createElement("button"); b.type = "button"; b.className = "link"; b.textContent = presetText(p);
      b.addEventListener("click", () => applyPreset(p));
      el.appendChild(b);
      if (i < list.length - 1) el.appendChild(document.createTextNode(" hoặc "));
    });
  }
  function applyPreset(p) {
    setMode(p.mode);
    if (p.f0.hz) state.start = snapToNote(p.f0.hz);
    if (p.f0.hz_end) state.end = snapToNote(p.f0.hz_end);
    setF0(p.f0.type);
    setRange("#cfg", p.cfg_scale); setRange("#temp", p.temperature);
    $("#seed").value = p.seed ?? "";
    updateTweakSummary();
  }

  // ------------------------------------------------------------------ mode + pitch type
  function setMode(mode) {
    state.mode = mode;
    $$("#modeSeg button").forEach((b) => b.setAttribute("aria-checked", String(b.dataset.mode === mode)));
    renderReadout(); updateGoNote();
  }
  $$("#modeSeg button").forEach((b) => b.addEventListener("click", () => setMode(b.dataset.mode)));

  function setF0(type) {
    state.f0 = type;
    $$("#f0Seg button").forEach((b) => b.setAttribute("aria-checked", String(b.dataset.f0 === type)));
    state.nextGlideEnd = true;
    drawStrings(); renderReadout();
  }
  $$("#f0Seg button").forEach((b) => b.addEventListener("click", () => setF0(b.dataset.f0)));

  // ------------------------------------------------------------------ the strings
  const stringsEl = $("#strings");
  let stringGeom = [];

  function drawStrings() {
    const svg = stringsEl, n = state.notes.length;
    if (!n) return;
    const w = svg.clientWidth || 800, h = svg.clientHeight || 210;
    svg.setAttribute("viewBox", `0 0 ${w} ${h}`);
    svg.innerHTML = "";
    svg.classList.toggle("free", state.f0 === "none");
    $("#stringsVeil").hidden = state.f0 !== "none";

    const padX = Math.max(22, Math.min(46, w / (n * 1.6))), top = 14, bottom = h - 46;
    const gap = n > 1 ? (w - 2 * padX) / (n - 1) : 0;
    const dense = gap < 36;
    const selected = new Set(state.f0 === "none" ? [] : state.f0 === "glide" ? [state.start, state.end] : [state.start]);
    stringGeom = [];

    state.notes.forEach((m, i) => {
      const x = padX + i * gap, t = n > 1 ? i / (n - 1) : 0;
      const by = top + (0.78 - 0.5 * t) * (bottom - top);       // con nhạn on a diagonal, like a real đàn tranh
      const g = el("g", { class: "str-g" + (selected.has(m) ? " on" : ""), "data-midi": m, role: "option", "aria-selected": String(selected.has(m)), "aria-label": `${viName(m)}, ${western(m)}, ${num(midiToHz(m), 1)} Hz` });
      g.appendChild(el("rect", { class: "str-hit", x: x - gap / 2, y: 0, width: Math.max(gap, 24), height: h, fill: "transparent" }));
      const sw = 3.4 - 2.2 * t;
      const on = selected.has(m);
      if (on && state.f0 === "vibrato") {
        let d = `M${x} ${top}`;
        for (let y = top; y <= bottom; y += 4) d += ` L${x + 2.6 * Math.sin((y - top) / 7)} ${y}`;
        g.appendChild(el("path", { class: "str", d, fill: "none", "stroke-width": sw + 0.6 }));
      } else {
        g.appendChild(el("line", { class: "str", x1: x, y1: top, x2: x, y2: bottom, "stroke-width": on ? sw + 0.8 : sw }));
      }
      g.appendChild(el("path", { class: "bridge", d: `M${x - 8} ${by + 6} L${x} ${by - 7} L${x + 8} ${by + 6} Z` }));
      // dense (narrow screens): label selected strings, plus octave anchors (Hò) not next to a selected one
      const nearSel = state.notes.slice(Math.max(0, i - 2), i + 3).some((x) => x !== m && selected.has(x));
      if (!dense || on || (pc(m) === 0 && !nearSel)) {
        g.appendChild(el("text", { class: "lbl", x, y: h - 24 }, viName(m)));
        g.appendChild(el("text", { class: "lbl-sub", x, y: h - 9 }, western(m)));
      }
      svg.appendChild(g);
      stringGeom.push({ m, x, by });
    });

    if (state.f0 === "glide" && state.start !== state.end) {
      const a = stringGeom.find((s) => s.m === state.start), b = stringGeom.find((s) => s.m === state.end);
      if (a && b) {
        const lift = Math.min(70, 26 + Math.abs(b.x - a.x) * 0.18), mx = (a.x + b.x) / 2, my = Math.min(a.by, b.by) - lift;
        svg.appendChild(el("path", { class: "glide", d: `M${a.x} ${a.by - 10} Q${mx} ${my} ${b.x} ${b.by - 12}` }));
        const ang = Math.atan2(b.by - 12 - my, b.x - mx);
        const hx = b.x, hy = b.by - 10, s = 8;
        svg.appendChild(el("path", { class: "glide-head", d: `M${hx} ${hy} L${hx - s * Math.cos(ang - 0.45)} ${hy - s * Math.sin(ang - 0.45)} L${hx - s * Math.cos(ang + 0.45)} ${hy - s * Math.sin(ang + 0.45)} Z` }));
      }
    }
  }
  function el(tag, attrs, text) {
    const e = document.createElementNS(SVG_NS, tag);
    for (const [k, v] of Object.entries(attrs)) e.setAttribute(k, v);
    if (text != null) e.textContent = text;
    return e;
  }

  stringsEl.addEventListener("click", (e) => {
    const g = e.target.closest(".str-g"); if (!g) return;
    pickNote(Number(g.dataset.midi));
  });
  function pickNote(m) {
    if (state.f0 === "none") setF0("note");
    if (state.f0 === "glide") {
      // alternate: first click after choosing "Luyến" sets the end note, the next one the start note
      if (state.nextGlideEnd && m !== state.start) { state.end = m; state.nextGlideEnd = false; }
      else { state.start = m; state.nextGlideEnd = true; }
    } else state.start = m;
    drawStrings(); renderReadout();
    const g = $(`.str-g[data-midi="${m}"]`, stringsEl);
    if (g) { g.classList.remove("pluck"); void g.getBBox(); g.classList.add("pluck"); }
    playTone(midiToHz(m));
  }
  stringsEl.addEventListener("keydown", (e) => {
    if (!["ArrowLeft", "ArrowRight", "ArrowUp", "ArrowDown"].includes(e.key)) return;
    e.preventDefault();
    const dir = e.key === "ArrowRight" || e.key === "ArrowUp" ? 1 : -1;
    if (state.f0 === "none") setF0("note");
    const key = state.f0 === "glide" ? "end" : "start";
    const i = Math.max(0, Math.min(state.notes.length - 1, state.notes.indexOf(state[key]) + dir));
    state[key] = state.notes[i];
    drawStrings(); renderReadout(); playTone(midiToHz(state[key]));
  });

  // A short plucked reference tone so the chosen note can be heard before generating.
  let actx;
  function playTone(hz) {
    try {
      actx = actx || new (window.AudioContext || window.webkitAudioContext)();
      const t = actx.currentTime, o = actx.createOscillator(), o2 = actx.createOscillator(), g = actx.createGain();
      o.type = "triangle"; o.frequency.value = hz; o2.type = "sine"; o2.frequency.value = hz * 2;
      g.gain.setValueAtTime(0.0001, t); g.gain.exponentialRampToValueAtTime(0.18, t + 0.01); g.gain.exponentialRampToValueAtTime(0.0001, t + 0.9);
      o.connect(g); o2.connect(g); g.connect(actx.destination);
      o.start(t); o2.start(t); o.stop(t + 0.95); o2.stop(t + 0.95);
    } catch { /* audio unavailable: picking still works */ }
  }

  function renderReadout() {
    const dur = num($("#dur").value, 1);
    const n = (m) => `<b>${viName(m)}</b> (${western(m)}, ${num(midiToHz(m), 1)} Hz)`;
    let t = {
      none: "Mô hình tự chọn cao độ, nhánh điều kiện F0 không được dùng.",
      note: `Giữ nốt ${n(state.start)} suốt ${dur} giây.`,
      glide: `Luyến từ ${n(state.start)} lên ${n(state.end)}. Bấm một dây để đổi nốt ${state.nextGlideEnd ? "cuối" : "đầu"}.`,
      vibrato: `Rung quanh ${n(state.start)}, biên độ 35 cent, 5,5 lần mỗi giây.`,
    }[state.f0];
    if (state.f0 !== "none" && state.mode === "base") t += " Mô hình gốc không có nhánh cao độ nên sẽ bỏ qua phần này.";
    if (state.f0 !== "none" && state.mode === "compare") t += " Chỉ bản LoRA dùng cao độ này.";
    $("#pitchReadout").innerHTML = t;
  }

  // ------------------------------------------------------------------ tweaks
  const fmts = { dur: (v) => `${num(v, 1)} s`, cfg: (v) => num(v, 1), temp: (v) => num(v, 2), topp: (v) => num(v, 2) };
  function paintRange(r) { r.style.setProperty("--p", ((r.value - r.min) / (r.max - r.min)) * 100 + "%"); }
  function setRange(sel, v) { const r = $(sel); r.value = v; r.dispatchEvent(new Event("input")); }
  Object.keys(fmts).forEach((id) => {
    const r = $("#" + id), out = $("#" + id + "Out");
    const sync = () => { out.textContent = fmts[id](r.value); paintRange(r); updateTweakSummary(); if (id === "dur") { renderReadout(); updateGoNote(); } };
    r.addEventListener("input", sync); sync();
  });
  $("#seed").addEventListener("input", updateTweakSummary);
  $("#seedRandom").addEventListener("click", () => { $("#seed").value = Math.floor(Math.random() * 1e6); updateTweakSummary(); });
  $("#prompt").addEventListener("input", () => { state.promptEdited = true; updateTweakSummary(); });
  $("#resetPrompt").addEventListener("click", () => { $("#prompt").value = state.byId[state.inst].caption; state.promptEdited = false; updateTweakSummary(); });
  function updateTweakSummary() {
    const s = $("#seed").value.trim();
    const custom = state.promptEdited && $("#prompt").value !== state.byId[state.inst]?.caption;
    $("#tweakSummary").textContent = `(${custom ? "câu mô tả đã sửa, " : ""}${num($("#dur").value, 1)} giây, CFG ${num($("#cfg").value, 1)}, ${s ? "seed " + s : "seed ngẫu nhiên"})`;
  }

  // ------------------------------------------------------------------ timing estimate
  const rtfGuess = () => store.get("rtf", null) || ((state.status?.device || "").startsWith("cuda") ? 3 : 7.5);
  const passes = () => (state.mode === "compare" ? 2 : 1);
  const estimate = () => passes() * (Number($("#dur").value) * rtfGuess() + 1.5);
  function updateGoNote() {
    const s = state.status?.state;
    $("#goNote").textContent = s === "ready" ? `Mất khoảng ${Math.round(estimate())} giây trên ${deviceName(state.status.device)}`
      : s === "error" ? "Mô hình chưa nạp được" : "Đang chờ mô hình nạp xong";
  }

  // ------------------------------------------------------------------ generate
  async function generate() {
    if (state.busy) return;
    const s = state.status?.state;
    if (s !== "ready") { showError(s === "error" ? "Mô hình chưa nạp được. Mở Thông tin mô hình ở cuối trang để xem lỗi và nạp lại." : "Mô hình vẫn đang nạp. Đợi dòng trạng thái ở góc trên báo sẵn sàng rồi bấm lại."); return; }
    const f0 = state.f0 === "none" ? { type: "none" } : { type: state.f0, hz: +midiToHz(state.start).toFixed(2), ...(state.f0 === "glide" ? { hz_end: +midiToHz(state.end).toFixed(2) } : {}) };
    const seedRaw = $("#seed").value.trim();
    const body = {
      instrument: state.inst, prompt: $("#prompt").value.trim() || null, mode: state.mode,
      duration: +$("#dur").value, cfg_scale: +$("#cfg").value, temperature: +$("#temp").value, top_p: +$("#topp").value,
      seed: seedRaw === "" ? -1 : Math.max(0, parseInt(seedRaw, 10) || 0), f0,
    };
    showError(null); setBusy(true);
    try {
      const r = await fetch("/api/generate", { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify(body) });
      const d = await r.json().catch(() => ({}));
      if (!r.ok) throw new Error(detailText(d) || `server trả về mã ${r.status}`);
      const gen = d.variants.filter((v) => v.rtf);
      if (gen.length) store.set("rtf", +(0.5 * rtfGuess() + 0.5 * gen.reduce((a, v) => a + v.rtf, 0) / gen.length).toFixed(2));
      d._at = new Date();
      state.history.unshift(d); state.history = state.history.slice(0, 12);
      setBusy(false); showTake(d);
      $("#results").scrollIntoView?.({ behavior: "smooth", block: "start" });
    } catch (e) {
      setBusy(false);
      showError(`Không sinh được âm thanh: ${e.message}`);
    }
  }
  const detailText = (d) => typeof d.detail === "string" ? d.detail : Array.isArray(d.detail) ? d.detail.map((x) => `${x.loc?.slice(-1)[0]}: ${x.msg}`).join("; ") : "";
  function showError(msg) { const e = $("#error"); e.hidden = !msg; e.textContent = msg || ""; }
  $("#goBtn").addEventListener("click", generate);

  let busyTimer;
  function setBusy(on) {
    state.busy = on;
    document.body.classList.toggle("casting", on);
    $("#goBtn").disabled = on;
    $("#goBtn").textContent = on ? "Đang sinh…" : "Sinh âm thanh";
    clearInterval(busyTimer);
    $("#pending").hidden = !on;
    if (on) {
      pauseAll();
      $("#score").hidden = true; $("#takeNote").hidden = true;
      $("#takeLine").innerHTML = `Đang sinh <b>${state.byId[state.inst].name.toLowerCase()}</b>${state.mode === "compare" ? " bằng LoRA rồi bằng mô hình gốc" : ""}.`;
      const frames = Math.round(Number($("#dur").value) * 50);
      $("#pendingHint").textContent = `Mô hình sinh tuần tự ${frames} khung âm thanh EnCodec, mỗi khung 4 mã, rồi giải mã thành sóng 32 kHz.`;
      const est = estimate(), t0 = performance.now();
      busyTimer = setInterval(() => {
        const sec = (performance.now() - t0) / 1000;
        $("#pendingTime").textContent = `${num(sec, 0)} giây, dự kiến khoảng ${Math.round(est)} giây`;
        $("#pendingBar").style.width = `${Math.min(96, 100 * (1 - Math.exp(-sec / (est * 0.7))))}%`;
      }, 200);
    } else if (state.current) {
      $("#score").hidden = false; renderTakeLine(state.current);
    } else {
      $("#takeLine").textContent = "Chưa có âm thanh nào. Chọn nhạc cụ và nốt, rồi bấm Sinh âm thanh.";
    }
  }

  // ------------------------------------------------------------------ results
  function f0Phrase(f) {
    if (f.type === "none") return "cao độ do mô hình tự chọn";
    const n = (hz) => viName(Math.round(hzToMidi(hz)));
    return f.type === "note" ? `giữ nốt ${n(f.hz)}` : f.type === "glide" ? `luyến ${n(f.hz)} lên ${n(f.hz_end)}` : `rung quanh ${n(f.hz)}`;
  }
  function renderTakeLine(d) {
    const p = d.params;
    const mode = d.mode === "compare" ? "so sánh LoRA với mô hình gốc" : d.mode === "base" ? "mô hình gốc" : "LoRA đã tinh chỉnh";
    $("#takeLine").innerHTML = `<b>${escapeHtml(sentenceCase(d.instrument_name))}</b>, ${f0Phrase(p.f0)}, ${mode}. Seed ${d.seed}, CFG ${num(p.cfg_scale, 1)}, nhiệt độ ${num(p.temperature, 2)}, dài ${num(d.duration, 1)} giây.`;
  }
  function showTake(d) {
    pauseAll();
    state.current = d;
    renderTakeLine(d);
    const note = $("#takeNote"); note.hidden = !d.note; note.textContent = d.note || "";
    const lanes = $("#lanes"); lanes.innerHTML = "";
    d.variants.forEach((v) => lanes.appendChild(buildLane(v, d)));
    $("#score").hidden = false;
    renderHistory();
    requestAnimationFrame(() => { drawRuler(); $$(".lane").forEach(drawLane); });
  }

  const LANE_NAMES = { lora: "LoRA đã tinh chỉnh", retuned: "LoRA + chỉnh cao độ sau khi sinh", base: "Mô hình gốc", real: "Clip thật trong tập huấn luyện" };
  function buildLane(v, take) {
    const lane = $("#laneTpl").content.firstElementChild.cloneNode(true);
    lane.dataset.key = v.key;
    const withF0 = (v.key === "lora" || v.key === "retuned") && take.f0_target;
    $(".lane-name", lane).textContent = LANE_NAMES[v.key] + (withF0 ? " có điều kiện cao độ" : "");
    const a = v.analysis, facts = [];
    if (v.elapsed != null) facts.push(`Sinh trong <b>${num(v.elapsed, 1)} s</b>, RTF ${num(v.rtf, 2)}`);
    else facts.push("Bản thu âm thật, dùng để đối chiếu");
    facts.push(a.median_f0 ? `Cao độ đo được <b>${num(a.median_f0, 0)} Hz</b> (${nearestWestern(a.median_f0)})` : "Không đo được cao độ rõ ràng");
    if (withF0 && a.median_f0) {
      const target = median(take.f0_target), c = 1200 * Math.log2(a.median_f0 / target);
      const cls = Math.abs(c) < 50 ? "near" : Math.abs(c) >= 200 ? "off" : "";
      facts.push(`<span class="${cls}">Lệch ${c > 0 ? "+" : "−"}${num(Math.abs(c), 0)} cent</span> so với mục tiêu`);
    }
    facts.push(`Có cao độ ở ${Math.round(a.voiced_ratio * 100)}% thời gian, đỉnh ${num(a.peak, 2)}`);
    $(".lane-facts", lane).innerHTML = facts.map((f) => `<li>${f}</li>`).join("");
    const dl = $(".lane-dl", lane); dl.href = v.audio_url; dl.setAttribute("download", v.audio_url.split("/").pop());

    const audio = $("audio", lane); audio.src = v.audio_url;
    lane._v = v; lane._take = take; lane._audio = audio; lane._img = specImage(a.mel);
    $(".play", lane).addEventListener("click", () => (audio.paused ? audio.play() : audio.pause()));
    audio.addEventListener("play", () => { pauseAll(audio); lane.classList.add("playing"); $(".play", lane).setAttribute("aria-label", "Dừng"); state.active = lane; tick(); });
    audio.addEventListener("pause", () => { lane.classList.remove("playing"); $(".play", lane).setAttribute("aria-label", "Phát"); });
    audio.addEventListener("ended", () => drawLane(lane));
    $(".lane-canvas", lane).addEventListener("click", (e) => {
      const r = e.currentTarget.getBoundingClientRect();
      if (audio.duration) { audio.currentTime = ((e.clientX - r.left) / r.width) * audio.duration; drawLane(lane); if (audio.paused) audio.play(); }
    });
    return lane;
  }
  const median = (xs) => { const s = [...xs].sort((a, b) => a - b); return s[Math.floor(s.length / 2)]; };
  function pauseAll(except) { $$(".lane audio").forEach((a) => a !== except && a.pause()); }
  function tick() { const l = state.active; if (!l || l._audio.paused) return; drawLane(l); requestAnimationFrame(tick); }

  // ------------------------------------------------------------------ canvas drawing
  function fit(cv) {
    const dpr = Math.min(2, window.devicePixelRatio || 1), w = cv.clientWidth, h = cv.clientHeight;
    if (cv.width !== Math.round(w * dpr) || cv.height !== Math.round(h * dpr)) { cv.width = Math.round(w * dpr); cv.height = Math.round(h * dpr); }
    const ctx = cv.getContext("2d"); ctx.setTransform(dpr, 0, 0, dpr, 0, 0);
    return { ctx, w, h };
  }
  // Ink-on-paper colormap in light mode, indigo-to-moonlight in dark mode.
  function lut() {
    const stops = darkNow()
      ? [[0, [26, 35, 55]], [0.35, [40, 54, 100]], [0.65, [100, 122, 200]], [0.85, [180, 195, 240]], [1, [245, 247, 252]]]
      : [[0, [243, 245, 239]], [0.3, [214, 220, 226]], [0.6, [120, 136, 186]], [0.82, [43, 59, 114]], [1, [16, 22, 40]]];
    const out = new Uint8ClampedArray(256 * 3);
    for (let i = 0; i < 256; i++) {
      const x = i / 255; let k = 0; while (k < stops.length - 2 && x > stops[k + 1][0]) k++;
      const [x0, c0] = stops[k], [x1, c1] = stops[k + 1], t = (x - x0) / (x1 - x0);
      for (let j = 0; j < 3; j++) out[i * 3 + j] = c0[j] + (c1[j] - c0[j]) * t;
    }
    return out;
  }
  function specImage(mel) {
    const bytes = Uint8Array.from(atob(mel.data), (c) => c.charCodeAt(0)), L = lut();
    const off = document.createElement("canvas"); off.width = mel.cols; off.height = mel.rows;
    const ctx = off.getContext("2d"), img = ctx.createImageData(mel.cols, mel.rows);
    for (let r = 0; r < mel.rows; r++) for (let c = 0; c < mel.cols; c++) {
      const v = bytes[r * mel.cols + c], p = ((mel.rows - 1 - r) * mel.cols + c) * 4;
      img.data[p] = L[v * 3]; img.data[p + 1] = L[v * 3 + 1]; img.data[p + 2] = L[v * 3 + 2]; img.data[p + 3] = 255;
    }
    ctx.putImageData(img, 0, 0);
    return off;
  }
  function rethemeLanes() {
    $$(".lane").forEach((l) => { l._img = specImage(l._v.analysis.mel); drawLane(l); });
    drawRuler(); drawStrings();
  }
  function yForHz(hz, freqs, top, h) {
    const n = freqs.length;
    if (hz <= freqs[0]) return top + h;
    if (hz >= freqs[n - 1]) return top;
    let lo = 0, hi = n - 1;
    while (hi - lo > 1) { const mid = (lo + hi) >> 1; if (freqs[mid] <= hz) lo = mid; else hi = mid; }
    return top + h - ((lo + (hz - freqs[lo]) / (freqs[hi] - freqs[lo])) / (n - 1)) * h;
  }

  function drawRuler() {
    const cv = $("#ruler"); if (!cv || !state.current || $("#score").hidden) return;
    const { ctx, w, h } = fit(cv), dur = state.current.duration;
    ctx.clearRect(0, 0, w, h);
    ctx.strokeStyle = css("--rule-2"); ctx.fillStyle = css("--ink-3"); ctx.font = `12px ${css("--font")}`; ctx.textBaseline = "top";
    for (let t = 0; t <= dur + 1e-6; t += 0.5) {
      const x = Math.min(w - 1, (t / dur) * w), major = Math.abs(t - Math.round(t)) < 1e-6;
      ctx.beginPath(); ctx.moveTo(x + 0.5, h); ctx.lineTo(x + 0.5, h - (major ? 8 : 4)); ctx.stroke();
      if (major) { ctx.textAlign = t === 0 ? "left" : t >= dur ? "right" : "center"; ctx.fillText(`${t} s`, x, 0); }
    }
  }

  function drawLane(lane) {
    const v = lane._v, a = v.analysis, audio = lane._audio;
    const { ctx, w, h } = fit($(".lane-canvas", lane));
    const waveH = 34, specTop = waveH + 6, specH = h - specTop;
    const prog = audio.duration ? audio.currentTime / audio.duration : 0;
    const laneColor = getComputedStyle(lane).getPropertyValue("--lane").trim();
    ctx.clearRect(0, 0, w, h);

    // waveform envelope
    const peaks = a.peaks, maxP = Math.max(0.05, ...peaks), bars = Math.max(60, Math.floor(w / 3)), bw = w / bars, mid = waveH / 2;
    for (let i = 0; i < bars; i++) {
      const i0 = Math.floor((i / bars) * peaks.length), i1 = Math.max(i0 + 1, Math.floor(((i + 1) / bars) * peaks.length));
      let p = 0; for (let k = i0; k < i1; k++) p = Math.max(p, peaks[k]);
      const bh = Math.max(1, (p / maxP) * mid);
      ctx.fillStyle = (i + 0.5) / bars <= prog ? laneColor : css("--rule-2");
      ctx.fillRect(i * bw, mid - bh, Math.max(1, bw - 1), bh * 2);
    }

    // spectrogram
    ctx.imageSmoothingEnabled = true; ctx.imageSmoothingQuality = "high";
    ctx.drawImage(lane._img, 0, specTop, w, specH);
    const freqs = a.mel.freqs;
    if ($("#overlay").checked) {
      const dur = a.duration, target = (v.key === "lora" || v.key === "retuned") ? lane._take.f0_target : null;
      ctx.lineJoin = "round"; ctx.lineCap = "round";
      if (target) {
        ctx.setLineDash([6, 4]); ctx.lineWidth = 2; ctx.strokeStyle = css("--son"); ctx.beginPath();
        target.forEach((hz, i) => { const x = (i / 50 / dur) * w, y = yForHz(hz, freqs, specTop, specH); i ? ctx.lineTo(x, y) : ctx.moveTo(x, y); });
        ctx.stroke(); ctx.setLineDash([]);
      }
      const trace = (width, color) => {
        ctx.lineWidth = width; ctx.strokeStyle = color; ctx.beginPath(); let pen = false;
        a.f0_track.forEach((hz, i) => {
          if (hz == null) { pen = false; return; }
          const x = (i / a.f0_fps / dur) * w, y = yForHz(hz, freqs, specTop, specH);
          pen ? ctx.lineTo(x, y) : ctx.moveTo(x, y); pen = true;
        });
        ctx.stroke();
      };
      trace(5, css("--halo")); trace(2.4, css("--nghe"));
    }
    // frequency labels last, so pitch lines never cover them
    ctx.font = `11px ${css("--font")}`; ctx.textBaseline = "middle"; ctx.textAlign = "left";
    let lastY = Infinity;
    for (const f of [500, 1000, 2000, 4000]) {
      const y = yForHz(f, freqs, specTop, specH), label = f >= 1000 ? `${f / 1000} kHz` : `${f} Hz`;
      if (lastY - y < 20 || y > specTop + specH - 8) continue;   // skip labels that would collide
      lastY = y;
      ctx.fillStyle = css("--halo"); ctx.fillRect(4, y - 8, ctx.measureText(label).width + 8, 16);
      ctx.fillStyle = css("--ink-2"); ctx.fillText(label, 8, y);
    }
    if (prog > 0) {
      ctx.fillStyle = laneColor; ctx.fillRect(prog * w - 1, 0, 2, h);
    }
  }

  $("#overlay").addEventListener("change", () => $$(".lane").forEach(drawLane));
  let rafResize;
  new ResizeObserver(() => { cancelAnimationFrame(rafResize); rafResize = requestAnimationFrame(() => { drawStrings(); drawRuler(); $$(".lane").forEach(drawLane); }); }).observe(document.body);

  // ------------------------------------------------------------------ history
  function renderHistory() {
    $("#history").hidden = state.history.length < 2;
    const ol = $("#historyList"); ol.innerHTML = "";
    state.history.forEach((d) => {
      const li = document.createElement("li"), b = document.createElement("button");
      b.type = "button"; b.setAttribute("aria-current", String(d === state.current));
      const mode = d.mode === "compare" ? "so sánh" : d.mode === "base" ? "mô hình gốc" : "LoRA";
      b.innerHTML = `<span>${escapeHtml(sentenceCase(d.instrument_name))},${f0Phrase(d.params.f0)}, ${mode}, seed ${d.seed}</span><time>${d._at.toLocaleTimeString("vi-VN")}</time>`;
      b.addEventListener("click", () => showTake(d));
      li.appendChild(b); ol.appendChild(li);
    });
  }

  // ------------------------------------------------------------------ keyboard
  document.addEventListener("keydown", (e) => {
    if ((e.ctrlKey || e.metaKey) && e.key === "Enter") { e.preventDefault(); generate(); return; }
    const t = document.activeElement;
    const typing = /^(INPUT|TEXTAREA|SELECT)$/.test(t?.tagName) || t?.isContentEditable;
    if (e.code === "Space" && !typing && !t?.closest?.("button, [role=listbox], summary")) {
      const lane = state.active && document.body.contains(state.active) ? state.active : $(".lane");
      if (lane) { e.preventDefault(); lane._audio.paused ? lane._audio.play() : lane._audio.pause(); }
    }
  });

  // ------------------------------------------------------------------ boot
  $(".results").id = "results";
  setMode("lora"); setF0("none");
  loadCatalogue().catch((e) => showError("Không tải được danh sách nhạc cụ: " + e.message));
  poll();
})();
