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
  const reducedMotion = matchMedia("(prefers-reduced-motion: reduce)");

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
  const noteLabel = (hz) => { const m = Math.round(hzToMidi(hz)); return PENTA[pc(m)] !== undefined ? `${viName(m)} (${western(m)})` : western(m); };

  // ------------------------------------------------------------------ state
  const state = {
    instruments: [], byId: {}, groups: [],
    inst: store.get("instrument", "dan_bau"),
    sel: store.get("caption", {}),
    n: store.get("variants", 2),
    f0: "none", notes: [], start: 60, end: 67, nextGlideEnd: true,
    status: null, history: [], current: null, active: null, promptEdited: false, busy: false,
    blind: store.get("blind", false), tally: { right: 0, total: 0 },
  };

  // ------------------------------------------------------------------ theme (lacquer by default)
  const root = document.documentElement;
  if (store.get("theme", "dark") === "light") root.dataset.theme = "light";
  const lightNow = () => root.dataset.theme === "light";
  const css = (n, el = root) => getComputedStyle(el).getPropertyValue(n).trim();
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
    const changed = root.dataset.inst !== id;
    state.inst = id; store.set("instrument", id);
    root.dataset.inst = id;
    const inst = state.byId[id];
    $$(".inst-tab").forEach((b) => { const on = b.dataset.id === id; b.setAttribute("aria-selected", String(on)); b.tabIndex = on ? 0 : -1; });
    $("#instAbout").textContent = inst.about;
    if (!state.promptEdited) setPrompt(buildPrompt());

    const lo = Math.ceil(hzToMidi(inst.range_hz[0])), hi = Math.floor(hzToMidi(inst.range_hz[1]));
    state.notes = [];
    for (let m = lo; m <= hi; m++) if (PENTA[pc(m)] !== undefined) state.notes.push(m);
    const target = hzToMidi(inst.default_hz);
    const si = state.notes.reduce((best, m, i) => (Math.abs(m - target) < Math.abs(state.notes[best] - target) ? i : best), 0);
    state.start = state.notes[si];
    state.end = state.notes[Math.min(state.notes.length - 1, si + 3)];
    state.nextGlideEnd = true;
    drawStrings(); renderReadout(); renderRealOption(); updateGoNote();
    drawEmblem(changed);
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
          state.promptEdited = false;
          setPrompt(buildPrompt(), state.sel[g.id] === o.id ? o.phrase : null);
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
  // The mirror behind the textarea repeats its text invisibly; a <mark> there lights up the phrase a chip just added.
  function setPrompt(text, phrase = null) { $("#prompt").value = text; renderMirror(phrase); }
  function renderMirror(phrase) {
    const t = $("#prompt").value, i = phrase ? t.lastIndexOf(phrase) : -1;
    $("#promptMirror").innerHTML = (i < 0 ? escapeHtml(t)
      : escapeHtml(t.slice(0, i)) + `<mark>${escapeHtml(phrase)}</mark>` + escapeHtml(t.slice(i + phrase.length))) + "\n";
    $("#promptMirror").scrollTop = $("#prompt").scrollTop;
  }
  $("#prompt").addEventListener("input", () => { state.promptEdited = $("#prompt").value !== buildPrompt(); renderMirror(null); paintChips(); });
  $("#prompt").addEventListener("scroll", () => { $("#promptMirror").scrollTop = $("#prompt").scrollTop; });
  $("#rebuildPrompt").addEventListener("click", () => { state.promptEdited = false; setPrompt(buildPrompt()); paintChips(); });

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
      job_id: "job" + Date.now().toString(36) + Math.random().toString(36).slice(2, 8),
    };
    state.job = body.job_id; state.prog = null;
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
      setBusy(false); showTake(d, true);
      $("#results").scrollIntoView?.({ behavior: "smooth", block: "start" });
    } catch (e) {
      setBusy(false);
      showError(`Không sinh được âm thanh: ${e.message}`);
    }
  }
  const detailText = (d) => typeof d.detail === "string" ? d.detail : Array.isArray(d.detail) ? d.detail.map((x) => `${x.loc?.slice(-1)[0]}: ${x.msg}`).join("; ") : "";
  function showError(msg) { const e = $("#error"); e.hidden = !msg; e.textContent = msg || ""; }
  $("#goBtn").addEventListener("click", generate);

  // ------------------------------------------------------------------ progress: the 4 EnCodec codebooks, step by step
  const PASS_NAMES = { lora: "LoRA", base: "Mô hình gốc" };
  function buildPasses(keys, frames) {
    const box = $("#passes"); box.innerHTML = "";
    keys.forEach((k) => {
      const row = document.createElement("div"); row.className = "pass"; row.dataset.key = k; row.dataset.state = "waiting";
      row.innerHTML = `<p class="pass-label">${PASS_NAMES[k]}<small>${state.n} bản cùng lượt</small></p><canvas aria-hidden="true"></canvas>`;
      box.appendChild(row);
    });
    state.progFrames = frames;
  }
  function drawPass(row, steps, frames) {
    const { ctx, w, h } = fit($("canvas", row)), K = 4, gap = 2, rh = (h - gap * (K - 1)) / K, cw = w / frames;
    const lane = css("--lane", row) || css("--accent", row);
    ctx.clearRect(0, 0, w, h);
    for (let k = 0; k < K; k++) {
      const y = k * (rh + gap);
      ctx.fillStyle = css("--rule", row); ctx.fillRect(0, y, w, rh);
      // codebook k of frame t is sampled at step t + k (delay pattern), so row k trails row k-1 by one step
      const done = Math.max(0, Math.min(frames, steps - k));
      if (done > 0) { ctx.fillStyle = lane; ctx.fillRect(0, y, done * cw, rh); }
      if (done > 0 && done < frames) { ctx.fillStyle = css("--ink", row); ctx.fillRect((done - 1) * cw, y, Math.max(2, cw), rh); }
    }
  }
  function renderProgress(sec) {
    const p = state.prog, frames = p?.frames || state.progFrames, total = p?.total || frames + 3;
    const rows = $$("#passes .pass");
    const generating = p && (p.phase === "lora" || p.phase === "base");
    const finished = !p ? 0 : generating ? p.pass_index : p.phase === "queued" ? 0 : p.pass_index + 1;
    rows.forEach((row, i) => {
      const steps = i < finished ? total : generating && i === p.pass_index ? p.step : 0;
      row.dataset.state = i < finished ? "done" : steps > 0 ? "running" : "waiting";
      drawPass(row, steps, frames);
    });
    let text;
    if (!p || p.phase === "queued") text = "Đang chờ mô hình";
    else if (generating) text = `${PASS_NAMES[p.phase]}: bước ${p.step} trên ${total}`;
    else text = `Phân tích phổ và cao độ: ${Math.min(p.analysed, p.to_analyse)} trên ${p.to_analyse} clip`;
    $("#pendingTime").textContent = `${text}, ${num(sec, 0)} giây`;
  }
  let polling = false;
  async function pollProgress() {
    if (polling || !state.busy) return;
    polling = true;
    try {
      const r = await fetch(`/api/progress/${state.job}`);
      if (r.ok) { const p = await r.json(); if (p.job === state.job && state.busy) state.prog = p; }
    } catch { /* keep the last known progress */ }
    polling = false;
  }

  let busyTimer;
  function setBusy(on, est) {
    state.busy = on;
    $("#goBtn").disabled = on;
    $("#goBtn").textContent = on ? "Đang sinh…" : state.n === 1 ? "Sinh 1 bản" : `Sinh ${state.n} bản`;
    clearInterval(busyTimer);
    $("#pending").hidden = !on;
    if (on) {
      $("#results").dataset.inst = state.inst;
      pauseAll();
      $("#boardWrap").hidden = true; $("#takeNote").hidden = true;
      const extra = $("#withBase").checked ? ", rồi cùng số bản bằng mô hình gốc" : "";
      $("#takeLine").innerHTML = `Đang sinh ${state.n} bản <b>${escapeHtml(state.byId[state.inst].name.toLowerCase())}</b> bằng LoRA${extra}.`;
      const frames = Math.round(Number($("#dur").value) * 50);
      buildPasses(["lora", ...($("#withBase").checked ? ["base"] : [])], frames);
      $("#pendingHint").textContent = `Mỗi hàng là một bảng mã EnCodec, mỗi ô là một khung 20 ms (${frames} khung cho ${num($("#dur").value, 1)} giây). Ở mỗi bước, mô hình sinh mã cho cả 4 hàng, hàng dưới chậm hơn hàng trên một bước (delay pattern của MusicGen), nên mép sáng có dạng bậc thang. Dự kiến khoảng ${Math.max(1, Math.round(est))} giây.`;
      const t0 = performance.now();
      const tick = () => { pollProgress(); renderProgress((performance.now() - t0) / 1000); };
      tick();
      busyTimer = setInterval(tick, 150);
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
  function showTake(d, fresh = false) {
    pauseAll();
    state.current = d;
    $("#results").dataset.inst = d.instrument;
    renderTakeLine(d);
    const note = $("#takeNote"); note.hidden = !d.note; note.textContent = d.note || "";
    const canBlind = d.groups.length > 1, blind = state.blind && canBlind;
    $("#blindBtn").hidden = !canBlind;
    $("#blindBtn").setAttribute("aria-pressed", String(blind));
    $("#blindBar").hidden = !blind;
    if (blind) renderBlind(d);
    else renderBoard(d);
    $("#legendTarget").hidden = !d.f0_target || (blind && !d._revealed);
    $("#boardWrap").hidden = false;
    renderHistory();
    if (fresh && !reducedMotion.matches) gild($$(".cell"));
    else requestAnimationFrame(() => $$(".cell").forEach(drawCell));
  }
  function renderBoard(d) {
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
        const cell = clip ? buildCell(clip, g, d) : document.createElement("div");
        cell._row = i;
        board.appendChild(cell);
      });
    }
  }

  // ------------------------------------------------------------------ blind listening
  // All clips of the take, shuffled and unlabelled; guess each source, then flip the labels.
  const GUESS = { real: "Thật", lora: "LoRA", base: "Gốc" };
  const LETTERS = "ABCDEFGHIJKL";
  function renderBlind(d) {
    const board = $("#board"); board.innerHTML = "";
    const items = d.groups.flatMap((g) => g.clips.map((c) => ({ g, c })));
    if (!d._order || d._order.length !== items.length) {
      d._order = items.map((_, i) => i);
      for (let i = d._order.length - 1; i > 0; i--) { const j = Math.floor(Math.random() * (i + 1)); [d._order[i], d._order[j]] = [d._order[j], d._order[i]]; }
      d._guess = {}; d._revealed = false; d._scored = false;
    }
    const cols = d.groups.length;
    board.style.setProperty("--cols", cols);
    d._order.forEach((idx, pos) => {
      const { g, c } = items[idx], cell = buildCell(c, g, d);
      Object.assign(cell, { _row: Math.floor(pos / cols), _pos: pos, _idx: idx, _letter: LETTERS[pos] });
      if (d._revealed) showLabel(cell, d); else hideLabel(cell, d);
      board.appendChild(cell);
    });
    renderBlindBar(d);
  }
  function hideLabel(cell, d) {
    cell.classList.add("blind"); cell.dataset.key = "blind";
    $(".cell-name", cell).textContent = `Mẫu ${cell._letter}`;
    const box = document.createElement("div");
    box.className = "guess"; box.setAttribute("role", "group"); box.setAttribute("aria-label", `Đoán nguồn của mẫu ${cell._letter}`);
    box.innerHTML = "<span>Bạn đoán</span>" + d.groups.map((g) => `<button type="button" class="chip" data-k="${g.key}">${GUESS[g.key]}</button>`).join("");
    const paint = () => $$(".chip", box).forEach((b) => b.setAttribute("aria-pressed", String(d._guess[cell._idx] === b.dataset.k)));
    box.addEventListener("click", (e) => {
      const b = e.target.closest(".chip"); if (!b || d._revealed) return;
      d._guess[cell._idx] = d._guess[cell._idx] === b.dataset.k ? null : b.dataset.k;
      paint(); renderBlindBar(d);
    });
    paint();
    $(".cell-canvas", cell).after(box);
  }
  function showLabel(cell, d) {
    const key = cell._g.key, guess = d._guess[cell._idx];
    cell.classList.remove("blind"); cell.dataset.key = key;
    $(".guess", cell)?.remove();
    $(".cell-name", cell).textContent = `Mẫu ${cell._letter}: ${GROUP_NAMES[key](d)}`;
    const verdict = document.createElement("li");
    verdict.innerHTML = !guess ? "Bạn chưa đoán mẫu này"
      : guess === key ? '<span class="near">Bạn đoán đúng</span>' : `<span class="off">Bạn đoán ${GUESS[guess]}</span>`;
    $(".cell-facts", cell).prepend(verdict);
    drawCell(cell);
  }
  function blindScore(d) {
    const guessed = Object.entries(d._guess).filter(([, k]) => k);
    const items = d.groups.flatMap((g) => g.clips.map(() => g.key));
    return { guessed: guessed.length, right: guessed.filter(([i, k]) => items[i] === k).length, total: items.length };
  }
  function renderBlindBar(d) {
    const s = blindScore(d);
    $("#revealBtn").hidden = d._revealed;
    $("#blindText").innerHTML = d._revealed
      ? `Đúng <b>${s.right} trên ${s.guessed}</b> mẫu đã đoán. Cả phiên: ${state.tally.right} trên ${state.tally.total}. Sinh lượt mới để nghe mù tiếp.`
      : `Nghe từng mẫu rồi đoán nguồn của nó. Đã đoán ${s.guessed} trên ${s.total} mẫu.`;
  }
  function reveal() {
    const d = state.current;
    if (!d || d._revealed) return;
    pauseAll();
    d._revealed = true;
    if (!d._scored) { const s = blindScore(d); state.tally.right += s.right; state.tally.total += s.guessed; d._scored = true; }
    renderBlindBar(d);
    $("#legendTarget").hidden = !d.f0_target;
    const P = "perspective(1000px) rotateY(";
    $$(".cell").sort((a, b) => a._pos - b._pos).forEach((cell, i) => {
      if (reducedMotion.matches) { showLabel(cell, d); return; }
      const out = cell.animate([{ transform: P + "0deg)" }, { transform: P + "90deg)" }],
        { duration: 170, delay: i * 80, easing: "cubic-bezier(.4,0,1,1)", fill: "forwards" });
      out.finished.then(() => {
        showLabel(cell, d);
        cell.animate([{ transform: P + "-90deg)" }, { transform: P + "0deg)" }], { duration: 230, easing: "cubic-bezier(0,0,.2,1)" });
        out.cancel();
      });
    });
  }
  $("#revealBtn").addEventListener("click", reveal);
  $("#blindBtn").addEventListener("click", () => {
    state.blind = !state.blind; store.set("blind", state.blind);
    if (state.current) showTake(state.current);
  });
  // The one orchestrated moment: spectrograms are laid down left to right like gold leaf, row after row.
  function gild(cells) {
    const t0 = performance.now(), DUR = 900, STAGGER = 90;
    cells.forEach((c) => { c._reveal = 0; });
    const frame = (now) => {
      let running = false;
      cells.forEach((c) => {
        const t = Math.min(1, Math.max(0, (now - t0 - c._row * STAGGER) / DUR));
        c._reveal = 1 - Math.pow(1 - t, 3);
        if (t < 1) running = true;
        drawCell(c);
      });
      if (running) requestAnimationFrame(frame);
    };
    requestAnimationFrame(frame);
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
    cell._c = c; cell._g = g; cell._take = take; cell._audio = audio; cell._img = specImage(a.mel, take.instrument);
    $(".play", cell).addEventListener("click", () => (audio.paused ? audio.play() : audio.pause()));
    audio.addEventListener("play", () => { pauseAll(audio); cell.classList.add("playing"); $(".play", cell).setAttribute("aria-label", "Dừng"); state.active = cell; tick(); });
    audio.addEventListener("pause", () => { cell.classList.remove("playing"); $(".play", cell).setAttribute("aria-label", "Phát"); drawCell(cell); });
    audio.addEventListener("ended", () => drawCell(cell));
    const cv = $(".cell-canvas", cell);
    cv.addEventListener("click", (e) => {
      const r = e.currentTarget.getBoundingClientRect();
      if (audio.duration) { audio.currentTime = ((e.clientX - r.left) / r.width) * audio.duration; drawCell(cell); if (audio.paused) audio.play(); }
    });
    let hoverRaf;
    const hover = (pt) => { cell._hover = pt; cancelAnimationFrame(hoverRaf); hoverRaf = requestAnimationFrame(() => drawCell(cell)); };
    cv.addEventListener("pointermove", (e) => { if (e.pointerType === "mouse") hover({ x: e.offsetX, y: e.offsetY }); });
    cv.addEventListener("pointerleave", () => hover(null));
    return cell;
  }
  const median = (xs) => { const s = [...xs].sort((a, b) => a - b); return s[Math.floor(s.length / 2)]; };
  function pauseAll(except) { $$(".cell audio").forEach((a) => a !== except && a.pause()); }
  function tick() { const c = state.active; if (!c || c._audio.paused) return; drawCell(c); requestAnimationFrame(tick); }

  // ------------------------------------------------------------------ instrument emblem
  // One drawing per instrument, played once when it is chosen: the đàn bầu's single string sounding a harmonic
  // while the rod bends it, the đàn tranh's sixteen strings swept in a glissando past their diagonal of bridges,
  // the sáo trúc's six finger holes uncovered one by one from the far end, each letting out a breath.
  const emblemEl = $("#emblem");
  let emblemRaf = 0, emblemW = 0;
  const clamp01 = (x) => Math.max(0, Math.min(1, x));
  function drawEmblem(play) {
    cancelAnimationFrame(emblemRaf);
    const svg = emblemEl, w = svg.clientWidth || 900, h = svg.clientHeight || 76;
    emblemW = svg.clientWidth;
    svg.setAttribute("viewBox", `0 0 ${w} ${h}`);
    svg.innerHTML = "";
    const frame = (EMBLEMS[state.inst] || EMBLEMS.dan_bau)(svg, w, h);
    if (!play || reducedMotion.matches) { frame(Infinity); return; }
    const t0 = performance.now();
    const step = (now) => { if (frame((now - t0) / 1000)) emblemRaf = requestAnimationFrame(step); else frame(Infinity); };
    emblemRaf = requestAnimationFrame(step);
  }
  const EMBLEMS = {
    dan_bau(svg, w, h) {
      const x0 = 8, xr = Math.min(w - 40, w * 0.9), by = h - 20, L = h - 12;
      svg.append(svgEl("rect", { class: "e-fill", x: x0, y: by, width: xr - x0 + 22, height: 9, rx: 4.5 }));
      const peg = svgEl("rect", { class: "e-fill", x: x0 + 6, y: by - 14, width: 6, height: 14, rx: 2 });
      const rod = svgEl("path", { class: "e-line", "stroke-width": 3 });
      const gourd = svgEl("ellipse", { class: "e-fill", rx: 15, ry: 12 });
      const str = svgEl("path", { class: "e-hot", "stroke-width": 1.6 });
      const node = svgEl("circle", { class: "e-gold", r: 3 });
      svg.append(peg, str, rod, gourd, node);
      let phase = 0, last = 0;
      return (t) => {
        const done = !isFinite(t);
        const bend = done ? 0 : 0.26 * Math.sin(Math.PI * clamp01((t - 0.35) / 1.3));   // the rod is pushed, then released
        const amp = done ? 0 : 10 * Math.exp(-t / 1.1);
        if (!done) { phase += 2 * Math.PI * 5.5 * (1 + 1.6 * bend) * (t - last); last = t; }
        const ang = -0.12 - bend, at = (f) => [xr + L * f * Math.sin(ang), by - L * f * Math.cos(ang)];
        const [tx, ty] = at(1), [mx, my] = at(0.55), [px, py] = at(0.42), [gx, gy] = at(0.3);
        rod.setAttribute("d", `M${xr} ${by} Q${mx + 4} ${my} ${tx} ${ty}`);
        gourd.setAttribute("cx", gx + 4); gourd.setAttribute("cy", gy);
        const ax = x0 + 9, ay = by - 12, N = 64;
        let d = "";
        for (let i = 0; i <= N; i++) {
          const u = i / N, y = ay + (py - ay) * u + amp * Math.sin(2 * Math.PI * u) * Math.cos(phase);   // 2nd harmonic: node at the middle
          d += `${i ? "L" : "M"}${(ax + (px - ax) * u).toFixed(1)} ${y.toFixed(1)}`;
        }
        str.setAttribute("d", d);
        node.setAttribute("cx", (ax + px) / 2); node.setAttribute("cy", (ay + py) / 2);
        return t < 2.4;
      };
    },
    dan_tranh(svg, w, h) {
      const n = 16, L = 10, R = w - 10;
      const yAt = (i, x) => { const yl = 5 + i * ((h - 10) / (n - 1)), yr = 15 + i * ((h - 30) / (n - 1)); return yl + (yr - yl) * (x - L) / (R - L); };
      const bx = (i) => L + (R - L) * (0.6 - 0.28 * (i / (n - 1)));   // con nhạn on a diagonal
      svg.append(svgEl("path", { class: "e-line", "stroke-width": 2.5, d: `M${L} ${yAt(0, L) - 3}L${L} ${yAt(n - 1, L) + 3}M${R} ${yAt(0, R) - 3}L${R} ${yAt(n - 1, R) + 3}` }));
      const strings = [];
      for (let i = 0; i < n; i++) {
        const sw = 1.5 - 0.7 * (i / (n - 1)), x = bx(i), y = yAt(i, x);
        svg.append(svgEl("path", { class: "e-line", "stroke-width": sw, d: `M${L} ${yAt(i, L)}L${x} ${y}` }));
        const cold = svgEl("path", { class: "e-line", "stroke-width": sw });
        const hot = svgEl("path", { class: "e-hot", "stroke-width": sw + 0.5, opacity: 0 });
        svg.append(cold, hot, svgEl("path", { class: "e-fill", d: `M${x - 4.5} ${y + 2.5}L${x} ${y - 4}L${x + 4.5} ${y + 2.5}Z` }));
        strings.push({ i, x, cold, hot, sw });
      }
      return (t) => {
        strings.forEach(({ i, x, cold, hot }) => {
          const ti = t - 0.15 - i * 0.05, amp = !isFinite(t) || ti < 0 ? 0 : 2.6 * Math.exp(-ti / 0.4);
          let d = "";
          for (let k = 0; k <= 24; k++) {
            const u = k / 24, xx = x + (R - x) * u, y = yAt(i, xx) + (amp ? amp * Math.sin(Math.PI * u) * Math.cos(2 * Math.PI * (8 + i * 0.7) * ti) : 0);
            d += `${k ? "L" : "M"}${xx.toFixed(1)} ${y.toFixed(1)}`;
          }
          cold.setAttribute("d", d); hot.setAttribute("d", d); hot.setAttribute("opacity", Math.min(1, amp / 1.2).toFixed(2));
        });
        return t < 0.15 + 0.05 * n + 1.8;
      };
    },
    sao_truc(svg, w, h) {
      const L = 12, R = w - 12, th = 18, top = h / 2 - th / 2 + 6, cy = top + th / 2, X = (f) => L + (R - L) * f;
      svg.append(svgEl("rect", { class: "e-fill", x: L, y: top, width: R - L, height: th, rx: th / 2 }));
      for (const f of [0.035, 0.45, 0.955]) svg.append(svgEl("path", { class: "e-line", "stroke-width": 1, d: `M${X(f)} ${top + 1}V${top + th - 1}M${X(f) + 3.5} ${top + 1}V${top + th - 1}` }));
      svg.append(svgEl("ellipse", { class: "e-hole", cx: X(0.13), cy, rx: 6, ry: 4.2 }));   // embouchure
      const holes = [0.56, 0.605, 0.65, 0.735, 0.78, 0.825].map((f) => {
        const x = X(f);
        svg.append(svgEl("ellipse", { class: "e-hole", cx: x, cy, rx: 4.6, ry: 3.4 }));
        const glow = svgEl("ellipse", { class: "e-accent", cx: x, cy, rx: 4.6, ry: 3.4, opacity: 0 });
        const air = svgEl("path", { class: "e-air", opacity: 0 });
        svg.append(glow, air);
        return { x, glow, air };
      });
      const breath = svgEl("path", { class: "e-air", opacity: 0 });
      svg.append(breath);
      const wisp = (x, y0, s, lean) => `M${x} ${y0}C${x + 5 * lean} ${y0 - 8 - 6 * s} ${x - 6 * lean} ${y0 - 14 - 10 * s} ${x + 2 * lean} ${y0 - 20 - 14 * s}`;
      return (t) => {
        const done = !isFinite(t);
        // breath across the embouchure for the whole phrase
        const bs = done ? 1 : clamp01(t / 1.9);
        breath.setAttribute("d", wisp(X(0.13) - 3, cy - 5, bs, -1));
        breath.setAttribute("opacity", done ? 0 : (0.8 * Math.sin(Math.PI * bs)).toFixed(2));
        holes.forEach((hole, i) => {
          const tk = 0.25 + (holes.length - 1 - i) * 0.2, dt = t - tk;   // uncovered from the far end: the scale rises
          const g = done || dt < 0 ? 0 : Math.exp(-dt / 0.45), s = clamp01(dt / 1.0);
          hole.glow.setAttribute("opacity", g.toFixed(2));
          hole.air.setAttribute("d", wisp(hole.x, cy - 5, s, 1));
          hole.air.setAttribute("opacity", done || dt < 0 ? 0 : (0.85 * (1 - s)).toFixed(2));
        });
        return t < 0.25 + 0.2 * holes.length + 1.2;
      };
    },
  };

  // ------------------------------------------------------------------ canvas drawing
  function fit(cv) {
    const dpr = Math.min(2, window.devicePixelRatio || 1), w = cv.clientWidth, h = cv.clientHeight;
    if (cv.width !== Math.round(w * dpr) || cv.height !== Math.round(h * dpr)) { cv.width = Math.round(w * dpr); cv.height = Math.round(h * dpr); }
    const ctx = cv.getContext("2d"); ctx.setTransform(dpr, 0, 0, dpr, 0, 0);
    return { ctx, w, h };
  }
  // Gold leaf on lacquer: silence is the instrument's lacquer, energy rises through its pigment into gold and eggshell.
  const LACQUER = {
    dan_bau: { dark: [[42, 28, 24], [58, 32, 26], [140, 52, 34]], light: [[233, 231, 225], [218, 212, 200], [150, 60, 34], [42, 27, 22]] },
    dan_tranh: { dark: [[27, 33, 41], [33, 45, 58], [56, 110, 134]], light: [[228, 231, 234], [207, 214, 220], [44, 100, 124], [19, 27, 35]] },
    sao_truc: { dark: [[29, 36, 25], [38, 50, 30], [92, 118, 50]], light: [[230, 232, 222], [212, 215, 198], [76, 102, 38], [23, 30, 17]] },
  };
  const LUTS = {};
  function lut(inst) {
    const L = LACQUER[inst] || LACQUER.dan_bau, key = (inst || "dan_bau") + (lightNow() ? ":light" : ":dark");
    if (LUTS[key]) return LUTS[key];
    const stops = lightNow()
      ? [[0, L.light[0]], [0.5, L.light[1]], [0.7, [190, 148, 80]], [0.86, L.light[2]], [1, L.light[3]]]
      : [[0, L.dark[0]], [0.5, L.dark[1]], [0.7, L.dark[2]], [0.86, [214, 160, 70]], [1, [246, 236, 214]]];
    const out = new Uint8ClampedArray(256 * 3);
    for (let i = 0; i < 256; i++) {
      const x = i / 255; let k = 0; while (k < stops.length - 2 && x > stops[k + 1][0]) k++;
      const [x0, c0] = stops[k], [x1, c1] = stops[k + 1], t = (x - x0) / (x1 - x0);
      for (let j = 0; j < 3; j++) out[i * 3 + j] = c0[j] + (c1[j] - c0[j]) * t;
    }
    return (LUTS[key] = out);
  }
  function specImage(mel, inst) {
    const bytes = Uint8Array.from(atob(mel.data), (c) => c.charCodeAt(0)), L = lut(inst);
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
    $$(".cell").forEach((c) => { c._img = specImage(c._c.analysis.mel, c._take.instrument); drawCell(c); });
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
    const cs = getComputedStyle(cell), V = (n) => cs.getPropertyValue(n).trim();
    const laneColor = V("--lane");
    ctx.clearRect(0, 0, w, h);

    // waveform envelope; the played part takes the lane colour
    const peaks = a.peaks, maxP = Math.max(0.05, ...peaks), bars = Math.max(40, Math.floor(w / 3)), bw = w / bars, mid = waveH / 2;
    for (let i = 0; i < bars; i++) {
      const i0 = Math.floor((i / bars) * peaks.length), i1 = Math.max(i0 + 1, Math.floor(((i + 1) / bars) * peaks.length));
      let p = 0; for (let k = i0; k < i1; k++) p = Math.max(p, peaks[k]);
      const bh = Math.max(1, (p / maxP) * mid);
      ctx.fillStyle = (i + 0.5) / bars <= prog ? laneColor : V("--rule-2");
      ctx.fillRect(i * bw, mid - bh, Math.max(1, bw - 1), bh * 2);
    }

    const rv = cell._reveal ?? 1, edge = rv * w;
    ctx.save();
    ctx.beginPath(); ctx.rect(0, specTop, edge, specH); ctx.clip();
    ctx.imageSmoothingEnabled = true; ctx.imageSmoothingQuality = "high";
    ctx.drawImage(cell._img, 0, specTop, w, specH);
    const freqs = a.mel.freqs;
    if ($("#overlay").checked) {
      const dur = a.duration, target = cell._g.key === "lora" && !cell.classList.contains("blind") ? cell._take.f0_target : null;
      ctx.lineJoin = "round"; ctx.lineCap = "round";
      if (target) {
        ctx.setLineDash([6, 4]); ctx.lineWidth = 2; ctx.strokeStyle = V("--accent"); ctx.beginPath();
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
      trace(4.5, V("--halo")); trace(2, V("--ink"));
    }
    // 3. While playing, the leaf just behind the playhead catches the light and fades back.
    if (!audio.paused && prog > 0 && !reducedMotion.matches) {
      const img = cell._img, x = prog * w, trail = Math.max(28, (w * 0.35) / a.duration), N = 14;
      ctx.globalCompositeOperation = lightNow() ? "multiply" : "lighter";
      for (let i = 0; i < N; i++) {
        const x0 = x - trail * (1 - i / N), x1 = x - trail * (1 - (i + 1) / N);
        if (x1 <= 0) continue;
        ctx.globalAlpha = (lightNow() ? 0.5 : 0.55) * Math.pow((i + 1) / N, 2);
        ctx.drawImage(img, (Math.max(0, x0) / w) * img.width, 0, ((x1 - Math.max(0, x0)) / w) * img.width, img.height, Math.max(0, x0), specTop, x1 - Math.max(0, x0), specH);
      }
      ctx.globalAlpha = 1; ctx.globalCompositeOperation = "source-over";
    }
    ctx.restore();
    if (rv < 1 && edge > 0) {   // the leaf's leading edge
      const g = ctx.createLinearGradient(edge - 18, 0, edge, 0);
      g.addColorStop(0, "rgba(0,0,0,0)"); g.addColorStop(1, V("--gold"));
      ctx.fillStyle = g; ctx.fillRect(Math.max(0, edge - 18), specTop, Math.min(18, edge), specH);
      ctx.fillStyle = V("--egg"); ctx.fillRect(edge - 1, specTop, 1.5, specH);
    }
    ctx.font = `11px ${V("--font")}`; ctx.textBaseline = "middle"; ctx.textAlign = "left";
    let lastY = Infinity;
    for (const f of [500, 1000, 2000, 4000]) {
      const y = yForHz(f, freqs, specTop, specH), label = f >= 1000 ? `${f / 1000} kHz` : `${f} Hz`;
      if (lastY - y < 18 || y > specTop + specH - 8) continue;
      lastY = y;
      ctx.fillStyle = V("--halo"); ctx.fillRect(3, y - 8, ctx.measureText(label).width + 8, 16);
      ctx.fillStyle = V("--ink-2"); ctx.fillText(label, 7, y);
    }
    if (prog > 0) { ctx.fillStyle = laneColor; ctx.fillRect(prog * w - 1, 0, 2, h); }

    ctx.font = `600 12px ${V("--font")}`;
    const tag = (text, x, y, color) => {   // a small label box kept inside the spectrogram
      const tw = ctx.measureText(text).width + 12, th = 20;
      const bx = x + 10 + tw > w ? x - 10 - tw : x + 10, by = Math.min(Math.max(specTop + 2, y - th - 4), specTop + specH - th - 2);
      ctx.fillStyle = V("--halo"); ctx.fillRect(bx, by, tw, th);
      ctx.fillStyle = color; ctx.textBaseline = "middle"; ctx.textAlign = "left"; ctx.fillText(text, bx + 6, by + th / 2 + 0.5);
    };
    // The note sounding under the playhead, read from the measured pitch track.
    if (prog > 0 && prog < 1 && rv === 1) {
      const fi = Math.round(prog * a.duration * a.f0_fps);
      let hz = null;
      for (let k = 0; k <= 3 && hz == null; k++) hz = a.f0_track[fi - k] ?? a.f0_track[fi + k] ?? null;
      if (hz) {
        const x = prog * w, y = yForHz(hz, freqs, specTop, specH);
        ctx.beginPath(); ctx.arc(x, y, 4, 0, Math.PI * 2); ctx.fillStyle = V("--ink"); ctx.fill();
        ctx.lineWidth = 2; ctx.strokeStyle = V("--halo"); ctx.stroke();
        tag(noteLabel(hz), x, y, V("--ink"));
      }
    }
    // Hover: time, frequency and nearest note under the cursor.
    const hv = cell._hover;
    if (hv && rv === 1) {
      ctx.save();
      ctx.setLineDash([3, 3]); ctx.lineWidth = 1; ctx.strokeStyle = V("--ink-2");
      ctx.beginPath(); ctx.moveTo(hv.x + 0.5, 0); ctx.lineTo(hv.x + 0.5, h);
      const inSpec = hv.y >= specTop;
      if (inSpec) { ctx.moveTo(0, hv.y + 0.5); ctx.lineTo(w, hv.y + 0.5); }
      ctx.stroke(); ctx.restore();
      const t = (hv.x / w) * a.duration;
      const f0 = inSpec ? hzForY(hv.y, freqs, specTop, specH) : null, f = f0 > 30 ? f0 : null;   // mel bin 0 is 0 Hz
      tag(`${num(t, 2)} s` + (f ? `, ${Math.round(f)} Hz, gần ${noteLabel(f)}` : ""), hv.x, inSpec ? hv.y : specTop + 22, V("--ink-2"));
    }
  }
  function hzForY(y, freqs, top, h) {
    const n = freqs.length, pos = Math.min(n - 1, Math.max(0, ((top + h - y) / h) * (n - 1))), lo = Math.min(n - 2, Math.floor(pos));
    return freqs[lo] + (freqs[lo + 1] - freqs[lo]) * (pos - lo);
  }

  $("#overlay").addEventListener("change", () => $$(".cell").forEach(drawCell));
  let rafResize;
  new ResizeObserver(() => {
    cancelAnimationFrame(rafResize);
    rafResize = requestAnimationFrame(() => {
      drawStrings(); $$(".cell").forEach(drawCell);
      if (emblemEl.clientWidth !== emblemW) drawEmblem(false);
    });
  }).observe(document.body);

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
