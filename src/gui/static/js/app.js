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

  // ------------------------------------------------------------------ pitch helpers (chỉ để hiển thị cao độ đo được)
  const WESTERN = ["C", "C♯", "D", "D♯", "E", "F", "F♯", "G", "G♯", "A", "A♯", "B"];
  const hzToMidi = (hz) => 69 + 12 * Math.log2(hz / 440);
  const pc = (m) => ((m % 12) + 12) % 12;
  const octave = (m) => Math.floor(m / 12) - 1;
  const western = (m) => WESTERN[pc(m)] + octave(m);
  const nearestWestern = (hz) => western(Math.round(hzToMidi(hz)));

  // ------------------------------------------------------------------ state
  const state = {
    instruments: [], byId: {}, presets: [], attrControl: {},
    inst: store.get("instrument", "dan_bau"),
    mode: "lora",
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
      ["Điều khiển cao độ", s.state === "ready" ? (s.f0_mode || "Không có") : "—"],
      ["Tham số đã huấn luyện", s.trainable_params ? s.trainable_params.toLocaleString("vi-VN") : "—"],
      ["Thiết bị", s.state === "ready" ? `${deviceName(s.device)}, ${s.dtype}` : "—"],
      ["Thời gian nạp", s.load_seconds ? `${num(s.load_seconds, 1)} s` : "—"],
      ...(s.eval || []),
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
    state.instruments = d.instruments; state.presets = d.presets; state.attrControl = d.attr_control || {};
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
    if ($$("#capAttrs select").some((s) => s.value)) composeCaption();      // giữ thuộc tính, đổi tên nhạc cụ
    else if (!state.promptEdited || !p.value.trim() || p.value === prevCaption) { p.value = inst.caption; state.promptEdited = false; }
    renderSuggestions(); renderAttrTags(); updateTweakSummary();
  }

  // Nhãn cạnh từng thuộc tính: mô hình có bám theo thuộc tính đó với nhạc cụ đang chọn không (đo trên Kaggle).
  function renderAttrTags() {
    const ctl = state.attrControl, name = state.byId[state.inst].name.toLowerCase(), followed = [];
    $$(".attr-tag").forEach((t) => {
      const m = ctl[t.dataset.for]?.[state.inst];
      if (!m) { t.textContent = ""; t.className = "attr-tag"; return; }
      const strong = m.sig && m.win >= 0.7, weak = m.sig && !strong;
      t.textContent = strong ? `bám ${Math.round(m.win * 100)}%` : weak ? `bám yếu ${Math.round(m.win * 100)}%` : "chưa bám";
      t.className = "attr-tag " + (strong ? "ok" : weak ? "weak" : "no");
      t.title = `Win rate ${num(m.win, 2)} (0,5 = không khác gì khi không nói)${m.sig ? ", có ý nghĩa thống kê" : ", không có ý nghĩa thống kê"}`;
      if (m.sig) followed.push(t.closest("label").querySelector("span").firstChild.textContent.trim().toLowerCase());
    });
    $("#capHint").textContent = (followed.length
      ? `Với ${name}, đo được mô hình bám theo: ${followed.join(", ")}. `
      : `Với ${name}, chưa đo được thuộc tính nào mô hình bám theo rõ ràng; câu mô tả chủ yếu quyết định nhạc cụ và âm sắc chung. `)
      + "Phần trăm = khả năng clip sinh với giá trị cao (sáng, nhanh, mạnh…) thật sự đo được cao hơn clip sinh với giá trị thấp; 50% là như ngẫu nhiên. "
      + "Các mức (trầm/cao, chậm/nhanh…) là tương đối trong từng nhạc cụ.";
  }

  const presetText = (p) => p.label;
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
    const attrs = p.attrs || {};
    $$("#capAttrs select").forEach((s) => { s.value = attrs[s.dataset.attr] ?? ""; });
    composeCaption();
    setRange("#cfg", p.cfg_scale); setRange("#temp", p.temperature);
    $("#seed").value = p.seed ?? "";
    updateTweakSummary();
  }

  // ------------------------------------------------------------------ mode + pitch type
  function setMode(mode) {
    state.mode = mode;
    $$("#modeSeg button").forEach((b) => b.setAttribute("aria-checked", String(b.dataset.mode === mode)));
    updateGoNote();
  }
  $$("#modeSeg button").forEach((b) => b.addEventListener("click", () => setMode(b.dataset.mode)));

  // ------------------------------------------------------------------ tweaks
  const fmts = { dur: (v) => `${num(v, 1)} s`, cfg: (v) => num(v, 1), temp: (v) => num(v, 2), topp: (v) => num(v, 2) };
  function paintRange(r) { r.style.setProperty("--p", ((r.value - r.min) / (r.max - r.min)) * 100 + "%"); }
  function setRange(sel, v) { const r = $(sel); r.value = v; r.dispatchEvent(new Event("input")); }
  Object.keys(fmts).forEach((id) => {
    const r = $("#" + id), out = $("#" + id + "Out");
    const sync = () => { out.textContent = fmts[id](r.value); paintRange(r); updateTweakSummary(); if (id === "dur") updateGoNote(); };
    r.addEventListener("input", sync); sync();
  });
  $("#seed").addEventListener("input", updateTweakSummary);
  $("#seedRandom").addEventListener("click", () => { $("#seed").value = Math.floor(Math.random() * 1e6); updateTweakSummary(); });
  $("#prompt").addEventListener("input", () => { state.promptEdited = true; updateTweakSummary(); });
  $("#resetPrompt").addEventListener("click", () => {
    $$("#capAttrs select").forEach((s) => { s.value = ""; });
    $("#prompt").value = state.byId[state.inst].caption; state.promptEdited = false; updateTweakSummary();
  });

  // Ghép câu mô tả từ thuộc tính (server dùng đúng cách đặt câu lúc huấn luyện).
  function captionAttrs() {
    const a = { instrument: state.inst };
    $$("#capAttrs select").forEach((s) => {
      if (!s.value) return;
      a[s.dataset.attr] = s.dataset.attr === "vibrato" ? true : s.value;
    });
    return a;
  }
  const anyAttr = () => $$("#capAttrs select").some((s) => s.value);
  async function composeCaption() {
    if (!anyAttr()) { $("#prompt").value = state.byId[state.inst].caption; state.promptEdited = false; updateTweakSummary(); return; }
    try {
      const r = await fetch("/api/caption", { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify(captionAttrs()) });
      const d = await r.json();
      if (!r.ok) throw new Error(detailText(d) || `server trả về mã ${r.status}`);
      $("#prompt").value = d.caption; state.promptEdited = true; updateTweakSummary();
    } catch (e) { showError(`Không ghép được câu mô tả: ${e.message}`); }
  }
  $$("#capAttrs select").forEach((s) => s.addEventListener("change", composeCaption));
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
    const seedRaw = $("#seed").value.trim();
    const body = {
      instrument: state.inst, prompt: $("#prompt").value.trim() || null, mode: state.mode,
      duration: +$("#dur").value, cfg_scale: +$("#cfg").value, temperature: +$("#temp").value, top_p: +$("#topp").value,
      seed: seedRaw === "" ? -1 : Math.max(0, parseInt(seedRaw, 10) || 0),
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
      $("#takeLine").textContent = "Chưa có âm thanh nào. Chọn nhạc cụ, mô tả nếu muốn, rồi bấm Sinh âm thanh.";
    }
  }

  // ------------------------------------------------------------------ results
  function renderTakeLine(d) {
    const p = d.params;
    const mode = d.mode === "compare" ? "so sánh LoRA với mô hình gốc" : d.mode === "base" ? "mô hình gốc" : "LoRA đã tinh chỉnh";
    $("#takeLine").innerHTML = `<b>${escapeHtml(sentenceCase(d.instrument_name))}</b>, ${mode}. Seed ${d.seed}, CFG ${num(p.cfg_scale, 1)}, nhiệt độ ${num(p.temperature, 2)}, dài ${num(d.duration, 1)} giây.`;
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

  const LANE_NAMES = { lora: "LoRA đã tinh chỉnh", base: "Mô hình gốc", real: "Clip thật, tập test (người chơi chưa gặp khi huấn luyện)" };
  function buildLane(v, take) {
    const lane = $("#laneTpl").content.firstElementChild.cloneNode(true);
    lane.dataset.key = v.key;
    $(".lane-name", lane).textContent = LANE_NAMES[v.key] || v.label;
    const a = v.analysis, facts = [];
    if (v.elapsed != null) facts.push(`Sinh trong <b>${num(v.elapsed, 1)} s</b>, RTF ${num(v.rtf, 2)}`);
    else facts.push(`Bản thu thật để đối chiếu${v.label?.includes("nguồn ") ? ", " + escapeHtml(v.label.slice(v.label.indexOf("nguồn ")).replace(/\)$/, "")) : ""}`);
    facts.push(a.median_f0 ? `Cao độ đo được <b>${num(a.median_f0, 0)} Hz</b> (${nearestWestern(a.median_f0)})` : "Không đo được cao độ rõ ràng");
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
    drawRuler();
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
      const dur = a.duration;
      ctx.lineJoin = "round"; ctx.lineCap = "round";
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
  new ResizeObserver(() => { cancelAnimationFrame(rafResize); rafResize = requestAnimationFrame(() => { drawRuler(); $$(".lane").forEach(drawLane); }); }).observe(document.body);

  // ------------------------------------------------------------------ history
  function renderHistory() {
    $("#history").hidden = state.history.length < 2;
    const ol = $("#historyList"); ol.innerHTML = "";
    state.history.forEach((d) => {
      const li = document.createElement("li"), b = document.createElement("button");
      b.type = "button"; b.setAttribute("aria-current", String(d === state.current));
      const mode = d.mode === "compare" ? "so sánh" : d.mode === "base" ? "mô hình gốc" : "LoRA";
      b.innerHTML = `<span>${escapeHtml(sentenceCase(d.instrument_name))}, ${mode}, seed ${d.seed}</span><time>${d._at.toLocaleTimeString("vi-VN")}</time>`;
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
  setMode("lora");
  loadCatalogue().catch((e) => showError("Không tải được danh sách nhạc cụ: " + e.message));
  poll();
})();
