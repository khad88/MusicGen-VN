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
  const escapeHtml = (s) => String(s).replace(/[&<>"]/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;" }[c]));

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
    instruments: [], byId: {}, groups: [],
    inst: store.get("instrument", "dan_bau"),
    sel: store.get("caption", {}),
    n: store.get("variants", 2),
    f0: "none", notes: [], start: 60, end: 67, nextGlideEnd: true,
    status: null, history: [], current: null, active: null, promptEdited: false, busy: false,
  };

  // ------------------------------------------------------------------ theme (lacquer by default)
  const root = document.documentElement;
  if (store.get("theme", "dark") === "light") root.dataset.theme = "light";
  const lightNow = () => root.dataset.theme === "light";
  const css = (n) => getComputedStyle(root).getPropertyValue(n).trim();
  $("#themeBtn").addEventListener("click", () => {
    if (lightNow()) delete root.dataset.theme; else root.dataset.theme = "light";
    store.set("theme", lightNow() ? "light" : "dark");
    retheme();
  });

  // ------------------------------------------------------------------ engine status
  let pollTimer;
  async function poll() {
    clearTimeout(pollTimer);
    try {
      const s = await (await fetch("/api/status")).json();
      state.status = s; renderStatus();
      if (s.state === "idle" || s.state === "loading") pollTimer = setTimeout(poll, 1500);
    } catch {
      setStatus("error", "Không kết nối được server. Kiểm tra cửa sổ đang chạy run.py.");
      pollTimer = setTimeout(poll, 3000);
    }
  }
  const deviceName = (d) => {
    d = d || "";
    if (d.startsWith("cuda")) return "GPU " + (d.match(/\((.*)\)/)?.[1] || "CUDA");
    if (d.startsWith("mps")) return "GPU Apple";
    return "CPU";
  };
  function setStatus(st, text) { $("#status").dataset.state = st; $("#statusText").textContent = text; }
  function renderStatus() {
    const s = state.status;
    setStatus(s.state, {
      idle: "Đang chuẩn bị nạp mô hình…",
      loading: s.message,
      ready: `Mô hình ${s.run} sẵn sàng trên ${deviceName(s.device)}`,
      error: "Không nạp được mô hình. Xem chi tiết ở Thông tin kỹ thuật cuối trang.",
    }[s.state]);
    const rows = [
      ["Mô hình nền", s.base_model],
      ["Checkpoint", s.checkpoint + (s.checkpoint_mb ? `, ${num(s.checkpoint_mb, 1)} MB` : "")],
      ["Dữ liệu huấn luyện", s.dataset_revision ? `revision ${s.dataset_revision}` : "không ghi trong checkpoint"],
      ["LoRA", s.lora ? `hạng ${s.lora.r}, alpha ${s.lora.alpha}, gắn vào ${s.lora.targets.join(", ")}` : "—"],
      ["Nhánh cao độ", s.state === "ready" ? (s.has_f0_encoder ? `Có, ${s.f0_mode}` : "Không có trong checkpoint") : "—"],
      ["Tham số đã huấn luyện", s.trainable_params ? s.trainable_params.toLocaleString("vi-VN") : "—"],
      ["Thiết bị", s.state === "ready" ? `${deviceName(s.device)}, ${s.dtype}` : "—"],
      ["Thời gian nạp", s.load_seconds ? `${num(s.load_seconds, 1)} s` : "—"],
      ["Clip thật để so sánh", s.real_dir ? `${s.real_dir} (${Object.values(s.real_clips).reduce((a, b) => a + b, 0)} clip)` : "Không có ở máy này"],
      ...(s.state === "error" ? [["Lỗi", s.message]] : []),
    ];
    $("#modelInfo").innerHTML = rows.map(([k, v]) => `<dt>${k}</dt><dd>${escapeHtml(v ?? "—")}</dd>`).join("");
    $("#reloadBtn").hidden = s.state !== "error";

    const f = s.facts;
    $("#measured").hidden = !f;
    if (f) {
      $("#measuredTitle").textContent = `Mô hình ${s.run} đã được đo như thế nào`;
      $("#measuredTrained").textContent = `Huấn luyện trên ${f.trained}.`;
      $("#facts").innerHTML = f.facts.map((x) => `<dt>${escapeHtml(x.label)}</dt><dd><strong>${escapeHtml(x.value)}</strong><span>${escapeHtml(x.note)}</span></dd>`).join("");
    }
    $("#captionNote").hidden = !f?.caption_note;
    $("#captionNote").textContent = f?.caption_note || "";
    $("#pitchNote").textContent = f?.pitch_note || "Mô hình nhận một đường cao độ mục tiêu qua nhánh điều kiện F0.";
    renderRealOption(); updateGoNote();
  }
  $("#reloadBtn").addEventListener("click", async () => { await fetch("/api/load", { method: "POST" }); poll(); });

  // ------------------------------------------------------------------ catalogue: instruments + caption vocabulary
  async function loadCatalogue() {
    const d = await (await fetch("/api/catalogue")).json();
    state.instruments = d.instruments; state.groups = d.caption_groups;
    state.byId = Object.fromEntries(d.instruments.map((i) => [i.id, i]));
    if (!state.byId[state.inst]) state.inst = d.instruments[0].id;
    const tabs = $("#instTabs");
    tabs.innerHTML = "";
    d.instruments.forEach((inst) => {
      const b = document.createElement("button");
      b.type = "button"; b.className = "inst-tab"; b.setAttribute("role", "tab"); b.dataset.id = inst.id; b.textContent = inst.name;
      b.addEventListener("click", () => selectInstrument(inst.id));
      tabs.appendChild(b);
    });
    tabs.addEventListener("keydown", (e) => {
      if (e.key !== "ArrowRight" && e.key !== "ArrowLeft") return;
      const ids = state.instruments.map((i) => i.id);
      const next = ids[(ids.indexOf(state.inst) + (e.key === "ArrowRight" ? 1 : ids.length - 1)) % ids.length];
      selectInstrument(next); $(`.inst-tab[data-id="${next}"]`).focus();
    });
    renderGroups();
    selectInstrument(state.inst);
  }

  function selectInstrument(id) {
    state.inst = id; store.set("instrument", id);
    const inst = state.byId[id];
    $$(".inst-tab").forEach((b) => { const on = b.dataset.id === id; b.setAttribute("aria-selected", String(on)); b.tabIndex = on ? 0 : -1; });
    $("#instAbout").textContent = inst.about;
    if (!state.promptEdited) $("#prompt").value = buildPrompt();

    const lo = Math.ceil(hzToMidi(inst.range_hz[0])), hi = Math.floor(hzToMidi(inst.range_hz[1]));
    state.notes = [];
    for (let m = lo; m <= hi; m++) if (PENTA[pc(m)] !== undefined) state.notes.push(m);
    const target = hzToMidi(inst.default_hz);
    const si = state.notes.reduce((best, m, i) => (Math.abs(m - target) < Math.abs(state.notes[best] - target) ? i : best), 0);
    state.start = state.notes[si];
    state.end = state.notes[Math.min(state.notes.length - 1, si + 3)];
    state.nextGlideEnd = true;
    drawStrings(); renderReadout(); renderRealOption(); updateGoNote();
  }

  // ------------------------------------------------------------------ caption builder
  function renderGroups() {
    const box = $("#groups"); box.innerHTML = "";
    state.groups.forEach((g) => {
      const row = document.createElement("div"); row.className = "group"; row.setAttribute("role", "group");
      const label = document.createElement("span"); label.className = "group-label"; label.id = "g-" + g.id; label.textContent = g.label;
      row.setAttribute("aria-labelledby", label.id);
      const chips = document.createElement("div"); chips.className = "chips";
      g.options.forEach((o) => {
        const b = document.createElement("button");
        b.type = "button"; b.className = "chip"; b.dataset.group = g.id; b.dataset.opt = o.id; b.textContent = o.label;
        b.title = o.phrase;
        b.addEventListener("click", () => {
          state.sel[g.id] = state.sel[g.id] === o.id ? null : o.id;
          if (state.sel.shape === "single") state.sel.pace = null;   // never paired in training
          store.set("caption", state.sel);
          state.promptEdited = false; $("#prompt").value = buildPrompt();
          paintChips(); updateTweakSummary();
        });
        chips.appendChild(b);
      });
      row.append(label, chips); box.appendChild(row);
    });
    paintChips();
  }
  function paintChips() {
    $$(".chip").forEach((b) => {
      b.setAttribute("aria-pressed", String(state.sel[b.dataset.group] === b.dataset.opt));
      b.disabled = b.dataset.group === "pace" && state.sel.shape === "single";
    });
    $("#rebuildPrompt").hidden = !state.promptEdited;
  }
  function buildPrompt() {
    const inst = state.byId[state.inst];
    if (!inst) return "";
    const phrases = state.groups.map((g) => g.options.find((o) => o.id === state.sel[g.id])?.phrase).filter(Boolean);
    return phrases.length ? `A recording of ${inst.caption_name}: ${phrases.join(", ")}.` : inst.caption;
  }
  $("#prompt").addEventListener("input", () => { state.promptEdited = $("#prompt").value !== buildPrompt(); paintChips(); });
  $("#rebuildPrompt").addEventListener("click", () => { state.promptEdited = false; $("#prompt").value = buildPrompt(); paintChips(); });

  // ------------------------------------------------------------------ launch options
  function setCount(n) {
    state.n = n; store.set("variants", n);
    $$("#countSeg button").forEach((b) => b.setAttribute("aria-checked", String(+b.dataset.n === n)));
    $("#goBtn").textContent = n === 1 ? "Sinh 1 bản" : `Sinh ${n} bản`;
    updateGoNote();
  }
  $$("#countSeg button").forEach((b) => b.addEventListener("click", () => setCount(+b.dataset.n)));
  $("#withBase").checked = store.get("withBase", false);
  $("#withReal").checked = store.get("withReal", true);
  $("#withBase").addEventListener("change", (e) => { store.set("withBase", e.target.checked); updateGoNote(); });
  $("#withReal").addEventListener("change", (e) => { store.set("withReal", e.target.checked); updateGoNote(); });
  function realCount() { return state.status?.real_clips?.[state.inst] ?? 0; }
  function renderRealOption() {
    const n = realCount(), box = $("#withReal"), lbl = box.closest("label");
    box.disabled = !n; lbl.classList.toggle("off", !n);
    $("#withRealText").textContent = n ? `Clip thật từ tập test (${n} clip người chơi mô hình chưa nghe)`
      : state.status ? "Clip thật từ tập test (máy này chưa có dữ liệu)" : "Clip thật từ tập test";
  }

  // ------------------------------------------------------------------ experimental pitch
  function setF0(type) {
    state.f0 = type;
    $$("#f0Seg button").forEach((b) => b.setAttribute("aria-checked", String(b.dataset.f0 === type)));
    state.nextGlideEnd = true;
    drawStrings(); renderReadout();
  }
  $$("#f0Seg button").forEach((b) => b.addEventListener("click", () => setF0(b.dataset.f0)));
  $("#pitchDrawer").addEventListener("toggle", drawStrings);

  const stringsEl = $("#strings");
  let stringGeom = [];
  function drawStrings() {
    const svg = stringsEl, n = state.notes.length;
    if (!n || !$("#pitchDrawer").open) return;
    const w = svg.clientWidth || 800, h = svg.clientHeight || 190;
    svg.setAttribute("viewBox", `0 0 ${w} ${h}`);
    svg.innerHTML = "";
    svg.classList.toggle("free", state.f0 === "none");

    const padX = Math.max(22, Math.min(46, w / (n * 1.6))), top = 14, bottom = h - 46;
    const gap = n > 1 ? (w - 2 * padX) / (n - 1) : 0;
    const dense = gap < 36;
    const selected = new Set(state.f0 === "none" ? [] : state.f0 === "glide" ? [state.start, state.end] : [state.start]);
    stringGeom = [];

    state.notes.forEach((m, i) => {
      const x = padX + i * gap, t = n > 1 ? i / (n - 1) : 0;
      const by = top + (0.78 - 0.5 * t) * (bottom - top);       // con nhạn on a diagonal, like a real đàn tranh
      const on = selected.has(m);
      const g = svgEl("g", { class: "str-g" + (on ? " on" : ""), "data-midi": m, role: "option", "aria-selected": String(on), "aria-label": `${viName(m)}, ${western(m)}, ${num(midiToHz(m), 1)} Hz` });
      g.appendChild(svgEl("rect", { class: "str-hit", x: x - gap / 2, y: 0, width: Math.max(gap, 24), height: h, fill: "transparent" }));
      const sw = 3.2 - 2 * t;
      if (on && state.f0 === "vibrato") {
        let d = `M${x} ${top}`;
        for (let y = top; y <= bottom; y += 4) d += ` L${x + 2.6 * Math.sin((y - top) / 7)} ${y}`;
        g.appendChild(svgEl("path", { class: "str", d, fill: "none", "stroke-width": sw + 0.6 }));
      } else {
        g.appendChild(svgEl("line", { class: "str", x1: x, y1: top, x2: x, y2: bottom, "stroke-width": on ? sw + 0.8 : sw }));
      }
      g.appendChild(svgEl("path", { class: "bridge", d: `M${x - 8} ${by + 6} L${x} ${by - 7} L${x + 8} ${by + 6} Z` }));
      const nearSel = state.notes.slice(Math.max(0, i - 2), i + 3).some((x2) => x2 !== m && selected.has(x2));
      if (!dense || on || (pc(m) === 0 && !nearSel)) {
        g.appendChild(svgEl("text", { class: "lbl", x, y: h - 24 }, viName(m)));
        g.appendChild(svgEl("text", { class: "lbl-sub", x, y: h - 9 }, western(m)));
      }
      svg.appendChild(g);
      stringGeom.push({ m, x, by });
    });

    if (state.f0 === "glide" && state.start !== state.end) {
      const a = stringGeom.find((s) => s.m === state.start), b = stringGeom.find((s) => s.m === state.end);
      if (a && b) {
        const lift = Math.min(70, 26 + Math.abs(b.x - a.x) * 0.18), mx = (a.x + b.x) / 2, my = Math.min(a.by, b.by) - lift;
        svg.appendChild(svgEl("path", { class: "glide", d: `M${a.x} ${a.by - 10} Q${mx} ${my} ${b.x} ${b.by - 12}` }));
        const ang = Math.atan2(b.by - 12 - my, b.x - mx), hx = b.x, hy = b.by - 10, s = 8;
        svg.appendChild(svgEl("path", { class: "glide-head", d: `M${hx} ${hy} L${hx - s * Math.cos(ang - 0.45)} ${hy - s * Math.sin(ang - 0.45)} L${hx - s * Math.cos(ang + 0.45)} ${hy - s * Math.sin(ang + 0.45)} Z` }));
      }
    }
  }
  function svgEl(tag, attrs, text) {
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
  function f0Phrase(f) {
    if (f.type === "none") return null;
    const n = (hz) => viName(Math.round(hzToMidi(hz)));
    return f.type === "note" ? `giữ nốt ${n(f.hz)}` : f.type === "glide" ? `luyến ${n(f.hz)} lên ${n(f.hz_end)}` : `rung quanh ${n(f.hz)}`;
  }
  function currentF0() {
    return state.f0 === "none" ? { type: "none" } : { type: state.f0, hz: +midiToHz(state.start).toFixed(2), ...(state.f0 === "glide" ? { hz_end: +midiToHz(state.end).toFixed(2) } : {}) };
  }
  function renderReadout() {
    const dur = num($("#dur").value, 1);
    const n = (m) => `<b>${viName(m)}</b> (${western(m)}, ${num(midiToHz(m), 1)} Hz)`;
    $("#pitchReadout").innerHTML = {
      none: "Không đặt cao độ. Bấm một dây để đặt nốt cho bản LoRA.",
      note: `Giữ nốt ${n(state.start)} suốt ${dur} giây.`,
      glide: `Luyến từ ${n(state.start)} lên ${n(state.end)}. Bấm một dây để đổi nốt ${state.nextGlideEnd ? "cuối" : "đầu"}.`,
      vibrato: `Rung quanh ${n(state.start)}, biên độ 35 cent, 5,5 lần mỗi giây.`,
    }[state.f0] + (state.f0 !== "none" ? " Chỉ các bản LoRA nhận cao độ này." : "");
    $("#pitchSummary").textContent = f0Phrase(currentF0()) ? `(${f0Phrase(currentF0())})` : "(không đặt)";
  }

  // ------------------------------------------------------------------ sampling tweaks
  const DEFAULTS = { dur: 4, cfg: 3.5, temp: 1 };
  const fmts = { dur: (v) => `${num(v, 1)} s`, cfg: (v) => num(v, 1), temp: (v) => num(v, 2) };
  function paintRange(r) { r.style.setProperty("--p", ((r.value - r.min) / (r.max - r.min)) * 100 + "%"); }
  function setRange(sel, v) { const r = $(sel); r.value = v; r.dispatchEvent(new Event("input")); }
  Object.keys(fmts).forEach((id) => {
    const r = $("#" + id), out = $("#" + id + "Out");
    const sync = () => { out.textContent = fmts[id](r.value); paintRange(r); updateTweakSummary(); if (id === "dur") { renderReadout(); updateGoNote(); } };
    r.addEventListener("input", sync); sync();
  });
  $("#seed").addEventListener("input", updateTweakSummary);
  $("#seedRandom").addEventListener("click", () => { $("#seed").value = Math.floor(Math.random() * 1e6); updateTweakSummary(); });
  $("#resetTweaks").addEventListener("click", () => { Object.entries(DEFAULTS).forEach(([k, v]) => setRange("#" + k, v)); $("#seed").value = ""; updateTweakSummary(); });
  function updateTweakSummary() {
    const s = $("#seed").value.trim();
    const changed = Object.entries(DEFAULTS).some(([k, v]) => +$("#" + k).value !== v);
    $("#tweakSummary").textContent = `(${changed ? "đã đổi, " : "mặc định, "}${num($("#dur").value, 1)} giây, CFG ${num($("#cfg").value, 1)}, ${s ? "seed " + s : "seed ngẫu nhiên"})`;
  }

  // ------------------------------------------------------------------ timing estimate
  // Seconds ≈ per pass: overhead + clips × audio seconds × cost; measured on T4, M2 Pro (MPS) and CPU. Then a learned factor.
  const COST = { cuda: [2, 0.15], mps: [4, 0.28], cpu: [10, 2.6] };
  function estimate() {
    const dev = (state.status?.device || "cpu").split(" ")[0];
    const [c0, c1] = COST[dev] || COST.cpu, n = state.n, dur = +$("#dur").value;
    const passes = 1 + ($("#withBase").checked ? 1 : 0);
    const clips = n * passes + ($("#withReal").checked && realCount() ? n : 0);
    return store.get("speed", 1) * (passes * (c0 + n * dur * c1) + clips * 0.45);
  }
  function updateGoNote() {
    const s = state.status?.state;
    $("#goNote").textContent = s === "ready" ? `Khoảng ${Math.max(1, Math.round(estimate()))} giây trên ${deviceName(state.status.device)}`
      : s === "error" ? "Mô hình chưa nạp được" : "Đang chờ mô hình nạp xong";
  }

  // ------------------------------------------------------------------ generate
  async function generate() {
    if (state.busy) return;
    const s = state.status?.state;
    if (s !== "ready") { showError(s === "error" ? "Mô hình chưa nạp được. Mở Thông tin kỹ thuật ở cuối trang để xem lỗi và nạp lại." : "Mô hình vẫn đang nạp. Đợi dòng trạng thái ở góc trên báo sẵn sàng rồi bấm lại."); return; }
    const seedRaw = $("#seed").value.trim();
    const body = {
      instrument: state.inst, prompt: $("#prompt").value.trim() || null, variants: state.n,
      with_base: $("#withBase").checked, with_real: $("#withReal").checked && realCount() > 0,
      duration: +$("#dur").value, cfg_scale: +$("#cfg").value, temperature: +$("#temp").value,
      seed: seedRaw === "" ? -1 : Math.max(0, parseInt(seedRaw, 10) || 0), f0: currentF0(),
    };
    const est = estimate(), t0 = performance.now();
    showError(null); setBusy(true, est);
    try {
      const r = await fetch("/api/generate", { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify(body) });
      const d = await r.json().catch(() => ({}));
      if (!r.ok) throw new Error(detailText(d) || `server trả về mã ${r.status}`);
      const took = (performance.now() - t0) / 1000;
      store.set("speed", +Math.min(4, Math.max(0.25, 0.5 * store.get("speed", 1) + 0.5 * store.get("speed", 1) * took / est)).toFixed(3));
      d._at = new Date(); d._run = state.status.run;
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
  function setBusy(on, est) {
    state.busy = on;
    $("#goBtn").disabled = on;
    $("#goBtn").textContent = on ? "Đang sinh…" : state.n === 1 ? "Sinh 1 bản" : `Sinh ${state.n} bản`;
    clearInterval(busyTimer);
    $("#pending").hidden = !on;
    if (on) {
      pauseAll();
      $("#boardWrap").hidden = true; $("#takeNote").hidden = true;
      const extra = $("#withBase").checked ? ", rồi cùng số bản bằng mô hình gốc" : "";
      $("#takeLine").innerHTML = `Đang sinh ${state.n} bản <b>${escapeHtml(state.byId[state.inst].name.toLowerCase())}</b> bằng LoRA${extra}.`;
      const frames = Math.round(Number($("#dur").value) * 50);
      $("#pendingHint").textContent = `Mỗi bản là ${frames} bước sinh mã EnCodec (4 mã mỗi bước), giải mã thành sóng 32 kHz. Các bản sinh cùng một lượt.`;
      const t0 = performance.now();
      busyTimer = setInterval(() => {
        const sec = (performance.now() - t0) / 1000;
        $("#pendingTime").textContent = `${num(sec, 0)} giây, dự kiến khoảng ${Math.max(1, Math.round(est))} giây`;
        $("#pendingBar").style.width = `${Math.min(96, 100 * (1 - Math.exp(-sec / (est * 0.7))))}%`;
      }, 200);
    } else if (state.current) {
      $("#boardWrap").hidden = false; renderTakeLine(state.current);
    } else {
      $("#takeLine").textContent = "Chọn nhạc cụ, mô tả tiếng đàn, rồi bấm Sinh âm thanh.";
    }
  }

  // ------------------------------------------------------------------ results board
  function renderTakeLine(d) {
    const p = d.params, f0 = f0Phrase(p.f0);
    $("#takeLine").innerHTML = `<b>${escapeHtml(d.instrument_name)}</b>, “${escapeHtml(d.prompt)}”${f0 ? `, ${f0}` : ""}. Seed ${d.seed}, CFG ${num(p.cfg_scale, 1)}, nhiệt độ ${num(p.temperature, 2)}.`;
  }
  const GROUP_NAMES = { lora: (d) => `LoRA ${d._run || ""}`.trim(), base: () => "Mô hình gốc", real: () => "Clip thật" };
  function groupSub(g, d) {
    if (g.key === "real") return "Tập test, người chơi mô hình chưa nghe";
    return `${g.clips.length} bản trong ${num(g.elapsed, 1)} giây`;
  }
  function showTake(d) {
    pauseAll();
    state.current = d;
    renderTakeLine(d);
    const note = $("#takeNote"); note.hidden = !d.note; note.textContent = d.note || "";
    const board = $("#board"); board.innerHTML = "";
    board.style.setProperty("--cols", d.groups.length);
    d.groups.forEach((g) => {
      const h = document.createElement("div"); h.className = "col-head"; h.dataset.key = g.key;
      h.innerHTML = `<h3>${escapeHtml(GROUP_NAMES[g.key](d))}</h3><p>${escapeHtml(groupSub(g, d))}</p>`;
      board.appendChild(h);
    });
    for (let i = 0; i < d.variants; i++) {
      d.groups.forEach((g) => {
        const clip = g.clips[i];
        board.appendChild(clip ? buildCell(clip, g, d) : document.createElement("div"));
      });
    }
    $("#legendTarget").hidden = !d.f0_target;
    $("#boardWrap").hidden = false;
    renderHistory();
    requestAnimationFrame(() => $$(".cell").forEach(drawCell));
  }

  function buildCell(c, g, take) {
    const cell = $("#cellTpl").content.firstElementChild.cloneNode(true);
    cell.dataset.key = g.key;
    const word = g.key === "real" ? "Clip" : "Bản";
    $(".cell-name", cell).innerHTML = `${word} ${c.index} <small>${escapeHtml(GROUP_NAMES[g.key](take))}</small>`;
    const a = c.analysis, facts = [];
    facts.push(a.median_f0 ? `Cao độ giữa <b>${num(a.median_f0, 0)} Hz</b>, gần ${nearestWestern(a.median_f0)}` : "Không đo được cao độ rõ ràng");
    if (g.key === "lora" && take.f0_target && a.median_f0) {
      const target = median(take.f0_target), cents = 1200 * Math.log2(a.median_f0 / target);
      const cls = Math.abs(cents) < 50 ? "near" : Math.abs(cents) >= 200 ? "off" : "";
      facts.push(`<span class="${cls}">Lệch ${cents > 0 ? "+" : "−"}${num(Math.abs(cents), 0)} cent</span> so với cao độ đặt`);
    }
    facts.push(`Có cao độ ${Math.round(a.voiced_ratio * 100)}% thời gian`);
    if (c.source) facts.push(escapeHtml(c.source));
    $(".cell-facts", cell).innerHTML = facts.map((f) => `<li>${f}</li>`).join("");
    const dl = $(".cell-dl", cell);
    dl.href = c.audio_url; dl.setAttribute("download", g.key === "real" ? c.audio_url.split("/").pop() + ".wav" : c.audio_url.split("/").pop());
    dl.setAttribute("aria-label", `Tải ${word.toLowerCase()} ${c.index} dạng WAV`);

    const audio = $("audio", cell); audio.src = c.audio_url;
    cell._c = c; cell._g = g; cell._take = take; cell._audio = audio; cell._img = specImage(a.mel);
    $(".play", cell).addEventListener("click", () => (audio.paused ? audio.play() : audio.pause()));
    audio.addEventListener("play", () => { pauseAll(audio); cell.classList.add("playing"); $(".play", cell).setAttribute("aria-label", "Dừng"); state.active = cell; tick(); });
    audio.addEventListener("pause", () => { cell.classList.remove("playing"); $(".play", cell).setAttribute("aria-label", "Phát"); });
    audio.addEventListener("ended", () => drawCell(cell));
    $(".cell-canvas", cell).addEventListener("click", (e) => {
      const r = e.currentTarget.getBoundingClientRect();
      if (audio.duration) { audio.currentTime = ((e.clientX - r.left) / r.width) * audio.duration; drawCell(cell); if (audio.paused) audio.play(); }
    });
    return cell;
  }
  const median = (xs) => { const s = [...xs].sort((a, b) => a - b); return s[Math.floor(s.length / 2)]; };
  function pauseAll(except) { $$(".cell audio").forEach((a) => a !== except && a.pause()); }
  function tick() { const c = state.active; if (!c || c._audio.paused) return; drawCell(c); requestAnimationFrame(tick); }

  // ------------------------------------------------------------------ canvas drawing
  function fit(cv) {
    const dpr = Math.min(2, window.devicePixelRatio || 1), w = cv.clientWidth, h = cv.clientHeight;
    if (cv.width !== Math.round(w * dpr) || cv.height !== Math.round(h * dpr)) { cv.width = Math.round(w * dpr); cv.height = Math.round(h * dpr); }
    const ctx = cv.getContext("2d"); ctx.setTransform(dpr, 0, 0, dpr, 0, 0);
    return { ctx, w, h };
  }
  // Gold leaf on lacquer: silence is the lacquer itself, energy rises through cinnabar into gold and eggshell.
  function lut() {
    const stops = lightNow()
      ? [[0, [233, 231, 225]], [0.5, [218, 212, 200]], [0.7, [190, 148, 80]], [0.86, [150, 60, 34]], [1, [42, 27, 22]]]
      : [[0, [42, 28, 24]], [0.5, [58, 32, 26]], [0.7, [140, 52, 34]], [0.86, [214, 160, 70]], [1, [246, 236, 214]]];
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
  function retheme() {
    $$(".cell").forEach((c) => { c._img = specImage(c._c.analysis.mel); drawCell(c); });
    drawStrings();
  }
  function yForHz(hz, freqs, top, h) {
    const n = freqs.length;
    if (hz <= freqs[0]) return top + h;
    if (hz >= freqs[n - 1]) return top;
    let lo = 0, hi = n - 1;
    while (hi - lo > 1) { const mid = (lo + hi) >> 1; if (freqs[mid] <= hz) lo = mid; else hi = mid; }
    return top + h - ((lo + (hz - freqs[lo]) / (freqs[hi] - freqs[lo])) / (n - 1)) * h;
  }

  function drawCell(cell) {
    const a = cell._c.analysis, audio = cell._audio;
    const { ctx, w, h } = fit($(".cell-canvas", cell));
    const waveH = 26, specTop = waveH + 4, specH = h - specTop;
    const prog = audio.duration ? audio.currentTime / audio.duration : 0;
    const laneColor = getComputedStyle(cell).getPropertyValue("--lane").trim();
    ctx.clearRect(0, 0, w, h);

    // waveform envelope; the played part takes the lane colour
    const peaks = a.peaks, maxP = Math.max(0.05, ...peaks), bars = Math.max(40, Math.floor(w / 3)), bw = w / bars, mid = waveH / 2;
    for (let i = 0; i < bars; i++) {
      const i0 = Math.floor((i / bars) * peaks.length), i1 = Math.max(i0 + 1, Math.floor(((i + 1) / bars) * peaks.length));
      let p = 0; for (let k = i0; k < i1; k++) p = Math.max(p, peaks[k]);
      const bh = Math.max(1, (p / maxP) * mid);
      ctx.fillStyle = (i + 0.5) / bars <= prog ? laneColor : css("--rule-2");
      ctx.fillRect(i * bw, mid - bh, Math.max(1, bw - 1), bh * 2);
    }

    ctx.imageSmoothingEnabled = true; ctx.imageSmoothingQuality = "high";
    ctx.drawImage(cell._img, 0, specTop, w, specH);
    const freqs = a.mel.freqs;
    if ($("#overlay").checked) {
      const dur = a.duration, target = cell._g.key === "lora" ? cell._take.f0_target : null;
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
      trace(4.5, css("--halo")); trace(2, css("--ink"));
    }
    ctx.font = `11px ${css("--font")}`; ctx.textBaseline = "middle"; ctx.textAlign = "left";
    let lastY = Infinity;
    for (const f of [500, 1000, 2000, 4000]) {
      const y = yForHz(f, freqs, specTop, specH), label = f >= 1000 ? `${f / 1000} kHz` : `${f} Hz`;
      if (lastY - y < 18 || y > specTop + specH - 8) continue;
      lastY = y;
      ctx.fillStyle = css("--halo"); ctx.fillRect(3, y - 8, ctx.measureText(label).width + 8, 16);
      ctx.fillStyle = css("--ink-2"); ctx.fillText(label, 7, y);
    }
    if (prog > 0) { ctx.fillStyle = laneColor; ctx.fillRect(prog * w - 1, 0, 2, h); }
  }

  $("#overlay").addEventListener("change", () => $$(".cell").forEach(drawCell));
  let rafResize;
  new ResizeObserver(() => { cancelAnimationFrame(rafResize); rafResize = requestAnimationFrame(() => { drawStrings(); $$(".cell").forEach(drawCell); }); }).observe(document.body);

  // ------------------------------------------------------------------ history
  function renderHistory() {
    $("#history").hidden = state.history.length < 2;
    const ol = $("#historyList"); ol.innerHTML = "";
    state.history.forEach((d) => {
      const li = document.createElement("li"), b = document.createElement("button");
      b.type = "button"; b.setAttribute("aria-current", String(d === state.current));
      const f0 = f0Phrase(d.params.f0);
      b.innerHTML = `<span>${escapeHtml(d.instrument_name)}, ${d.variants} bản, “${escapeHtml(d.prompt)}”${f0 ? `, ${f0}` : ""}</span><time>${d._at.toLocaleTimeString("vi-VN")}</time>`;
      b.addEventListener("click", () => showTake(d));
      li.appendChild(b); ol.appendChild(li);
    });
  }

  // ------------------------------------------------------------------ keyboard
  document.addEventListener("keydown", (e) => {
    if ((e.ctrlKey || e.metaKey) && e.key === "Enter") { e.preventDefault(); generate(); return; }
    const t = document.activeElement;
    const typing = /^(INPUT|TEXTAREA|SELECT)$/.test(t?.tagName) || t?.isContentEditable;
    if (e.code === "Space" && !typing && !t?.closest?.("button, a, [role=listbox], summary")) {
      const cell = state.active && document.body.contains(state.active) ? state.active : $(".cell");
      if (cell) { e.preventDefault(); cell._audio.paused ? cell._audio.play() : cell._audio.pause(); }
    }
  });

  // ------------------------------------------------------------------ boot
  setCount([1, 2, 3, 4].includes(state.n) ? state.n : 2);
  setF0("none");
  updateTweakSummary();
  loadCatalogue().catch((e) => showError("Không tải được danh sách nhạc cụ: " + e.message));
  poll();
})();
