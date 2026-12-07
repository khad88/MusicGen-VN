/* MusicGen-VN Studio — frontend (vanilla JS, no external libraries). API: see src/gui/app.py */
(() => {
  "use strict";

  const $ = (s, el = document) => el.querySelector(s);
  const $$ = (s, el = document) => [...el.querySelectorAll(s)];
  const store = {
    get(k, d) { try { const v = localStorage.getItem("mgvn:" + k); return v === null ? d : JSON.parse(v); } catch { return d; } },
    set(k, v) { try { localStorage.setItem("mgvn:" + k, JSON.stringify(v)); } catch { /* storage unavailable */ } },
  };
  // No thousands grouping: in vi-VN "1.016 Hz" would read as a decimal.
  const num = (x, d = 1) => Number(x).toLocaleString("vi-VN", { minimumFractionDigits: d, maximumFractionDigits: d, useGrouping: false });
  const sentenceCase = (s) => s.replace(/(?<=\s)\S/g, (c) => c.toLowerCase());
  const escapeHtml = (s) => String(s).replace(/[&<>"]/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;" }[c]));

  // ------------------------------------------------------------------ pitch helpers (chỉ để hiển thị cao độ đo được)
  const WESTERN = ["C", "C♯", "D", "D♯", "E", "F", "F♯", "G", "G♯", "A", "A♯", "B"];
  const hzToMidi = (hz) => 69 + 12 * Math.log2(hz / 440);
  const nearestWestern = (hz) => { const m = Math.round(hzToMidi(hz)); return WESTERN[((m % 12) + 12) % 12] + (Math.floor(m / 12) - 1); };

  // ------------------------------------------------------------------ attributes the caption can carry
  // key = trường của POST /api/caption; thứ tự hiển thị trong từng nhóm giữ theo danh sách này.
  const ATTRS = [
    { key: "brightness", label: "Độ sáng", opts: [["mellow", "Ấm, dịu"], ["bright", "Sáng, trong"]] },
    { key: "pace", label: "Tốc độ", opts: [["slow", "Chậm"], ["moderate", "Vừa"], ["fast", "Nhanh"]] },
    { key: "pitch_register", label: "Âm vực", opts: [["low", "Trầm"], ["middle", "Trung"], ["high", "Cao"]] },
    { key: "vibrato", label: "Rung", opts: [["1", "Có rung"]] },
    { key: "dynamics", label: "Độ mạnh", opts: [["soft", "Nhẹ"], ["strong", "Mạnh"]] },
    { key: "contour", label: "Hướng giai điệu", opts: [["rising", "Đi lên"], ["falling", "Đi xuống"], ["winding", "Uốn lượn"], ["steady", "Đều"]] },
    { key: "phrase", label: "Kiểu câu nhạc", opts: [["melodic", "Giai điệu"], ["few_notes", "Vài nốt"], ["single_note", "Một nốt ngân"]] },
  ];

  const DESCRIPTIONS = {
    dan_bau: "Một dây, uốn cần để luyến và rung",
    dan_tranh: "Nhiều dây, gảy rõ nét, nhấn dây luyến láy",
    sao_truc: "Sáo tre, tiếng hơi trong, luyến và rung hơi",
  };

  // ------------------------------------------------------------------ state
  const state = {
    instruments: [], byId: {}, presets: [], attrControl: {},
    inst: store.get("instrument", "dan_bau"),
    mode: "lora", attrs: {},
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
      ready: `Sẵn sàng trên ${deviceName(s.device)}`,
      error: "Không nạp được mô hình. Xem Thông tin mô hình ở cuối trang.",
    }[s.state];
    setStatus(s.state, text);
    const pill = $("#modelPill");
    pill.hidden = !s.run; pill.textContent = s.run ? `LoRA ${s.run}` : "";
    const rows = [
      ["Mô hình nền", s.base_model],
      ["Checkpoint", s.checkpoint + (s.checkpoint_mb ? `, ${num(s.checkpoint_mb, 1)} MB` : "")],
      ["LoRA", s.lora ? `hạng ${s.lora.r}, alpha ${s.lora.alpha}, gắn vào ${s.lora.targets.join(", ")}` : "—"],
      ["Điều khiển cao độ", s.state === "ready" ? (s.f0_mode || "Không có") : "—"],
      ["Tham số đã huấn luyện", s.trainable_params ? s.trainable_params.toLocaleString("vi-VN") : "—"],
      ["Thiết bị", s.state === "ready" ? `${deviceName(s.device)}, ${s.dtype}` : "—"],
      ["Thời gian nạp", s.load_seconds ? `${num(s.load_seconds, 1)} s` : "—"],
      ...(s.state === "error" ? [["Lỗi", s.message]] : []),
    ];
    $("#modelInfo").innerHTML = rows.map(([k, v]) => `<dt>${k}</dt><dd>${escapeHtml(v ?? "—")}</dd>`).join("");
    $("#reloadBtn").hidden = s.state !== "error";
    $("#evalCard").hidden = !s.eval;
    if (s.eval) $("#evalList").innerHTML = s.eval.map(([k, v]) => `<dt>${escapeHtml(k)}</dt><dd>${escapeHtml(v)}</dd>`).join("");
    updateGoNote();
  }
  $("#reloadBtn").addEventListener("click", async () => { await fetch("/api/load", { method: "POST" }); poll(); });

  // ------------------------------------------------------------------ instruments
  async function loadCatalogue() {
    const d = await (await fetch("/api/presets")).json();
    state.instruments = d.instruments; state.presets = d.presets; state.attrControl = d.attr_control || {};
    state.byId = Object.fromEntries(d.instruments.map((i) => [i.id, i]));
    if (!state.byId[state.inst]) state.inst = d.instruments[0].id;
    const box = $("#instTabs");
    box.innerHTML = "";
    d.instruments.forEach((inst) => {
      const b = document.createElement("button");
      b.type = "button"; b.className = "inst-card"; b.setAttribute("role", "radio"); b.dataset.id = inst.id;
      b.innerHTML = `<b>${escapeHtml(sentenceCase(inst.name))}</b><span>${escapeHtml(DESCRIPTIONS[inst.id] || inst.family)}</span>`;
      b.addEventListener("click", () => selectInstrument(inst.id));
      box.appendChild(b);
    });
    box.addEventListener("keydown", (e) => {
      if (!["ArrowRight", "ArrowLeft", "ArrowDown", "ArrowUp"].includes(e.key)) return;
      e.preventDefault();
      const ids = state.instruments.map((i) => i.id), fwd = e.key === "ArrowRight" || e.key === "ArrowDown";
      const next = ids[(ids.indexOf(state.inst) + (fwd ? 1 : ids.length - 1)) % ids.length];
      selectInstrument(next); $(`.inst-card[data-id="${next}"]`).focus();
    });
    selectInstrument(state.inst);
  }

  function selectInstrument(id) {
    const prevCaption = state.byId[state.inst]?.caption;
    state.inst = id; store.set("instrument", id);
    const inst = state.byId[id];
    $$(".inst-card").forEach((b) => { const on = b.dataset.id === id; b.setAttribute("aria-checked", String(on)); b.tabIndex = on ? 0 : -1; });
    const p = $("#prompt");
    if (anyAttr()) composeCaption();      // giữ thuộc tính, đổi tên nhạc cụ
    else if (!state.promptEdited || !p.value.trim() || p.value === prevCaption) { p.value = inst.caption; state.promptEdited = false; }
    renderAttrs(); renderSuggestions(); updateTweakSummary();
  }

  // ------------------------------------------------------------------ attributes
  // Mỗi thuộc tính: nhãn mức bám đo được với nhạc cụ đang chọn. Thuộc tính mô hình bám (có ý nghĩa thống kê) đặt lên trên,
  // phần còn lại gói trong "Thuộc tính khác" để không gợi ý những thứ mô hình chưa làm được.
  const ctlOf = (key) => state.attrControl[key]?.[state.inst];
  const followed = (key) => { const m = ctlOf(key); return !!(m && m.sig && m.win > 0.5); };
  function tagFor(key) {
    const m = ctlOf(key);
    if (!m) return "";
    const strong = m.sig && m.win >= 0.7, weak = m.sig && m.win > 0.5 && !strong;
    const cls = strong ? "ok" : weak ? "weak" : "no";
    const txt = strong ? `bám ${Math.round(m.win * 100)}%` : weak ? `bám yếu ${Math.round(m.win * 100)}%` : "chưa bám";
    const title = `Win rate ${num(m.win, 2)} (0,5 = như không nói)${m.sig ? ", có ý nghĩa thống kê" : ", không có ý nghĩa thống kê"}`;
    return `<em class="attr-tag ${cls}" title="${escapeHtml(title)}">${txt}${m.note ? "*" : ""}</em>`;
  }
  function attrRow(a) {
    const cur = state.attrs[a.key] ?? "", m = ctlOf(a.key);
    const locked = state.mode === "pair" && a.key === "brightness";
    const chips = [["", "Bất kỳ"], ...a.opts].map(([v, l]) =>
      `<button type="button" role="radio" data-v="${v}" aria-checked="${String(cur === v && !locked)}"${locked ? " disabled" : ""}>${l}</button>`).join("");
    return `<div class="attr" data-key="${a.key}">
      <div class="attr-head"><span>${a.label}</span>${tagFor(a.key)}</div>
      <div class="chips" role="radiogroup" aria-label="${a.label}">${chips}</div>
      ${locked ? `<p class="attr-note">Chế độ cặp tự sinh cả hai mức ấm và sáng.</p>` : m?.note ? `<p class="attr-note">* ${escapeHtml(m.note)}</p>` : ""}
    </div>`;
  }
  function renderAttrs() {
    const main = ATTRS.filter((a) => followed(a.key)), more = ATTRS.filter((a) => !followed(a.key));
    $("#attrMain").innerHTML = main.map(attrRow).join("");
    $("#attrMore").innerHTML = more.map(attrRow).join("");
    $("#attrMain").hidden = !main.length;
    if (more.some((a) => state.attrs[a.key])) $("#attrMoreBox").open = true;
    $$(".attr .chips button").forEach((b) => b.addEventListener("click", () => {
      const key = b.closest(".attr").dataset.key;
      if (b.dataset.v) state.attrs[key] = b.dataset.v; else delete state.attrs[key];
      renderAttrs(); composeCaption();
    }));
    const name = state.byId[state.inst].name.toLowerCase();
    $("#capHint").textContent = main.length
      ? `Với ${name}, phép đo cho thấy mô hình làm theo: ${main.map((a) => a.label.toLowerCase()).join(", ")}. Phần trăm = khả năng clip sinh ra thật sự khác theo đúng hướng câu yêu cầu (50% là như ngẫu nhiên).`
      : `Với ${name}, chưa đo được thuộc tính nào mô hình làm theo rõ ràng; câu chủ yếu quyết định nhạc cụ.`;
  }
  const anyAttr = () => Object.keys(state.attrs).length > 0;
  function captionBody(attrs) {
    const a = { instrument: state.inst };
    Object.entries(attrs).forEach(([k, v]) => { a[k] = k === "vibrato" ? true : v; });
    return a;
  }
  async function fetchCaption(attrs) {
    const r = await fetch("/api/caption", { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify(captionBody(attrs)) });
    const d = await r.json();
    if (!r.ok) throw new Error(detailText(d) || `server trả về mã ${r.status}`);
    return d.caption;
  }
  async function composeCaption() {
    if (!anyAttr()) { $("#prompt").value = state.byId[state.inst].caption; state.promptEdited = false; updateTweakSummary(); return; }
    try { $("#prompt").value = await fetchCaption(state.attrs); state.promptEdited = true; updateTweakSummary(); }
    catch (e) { showError(`Không ghép được câu mô tả: ${e.message}`); }
  }
  $("#prompt").addEventListener("input", () => { state.promptEdited = true; updateTweakSummary(); });
  $("#resetPrompt").addEventListener("click", () => {
    state.attrs = {}; renderAttrs();
    $("#prompt").value = state.byId[state.inst].caption; state.promptEdited = false; updateTweakSummary();
  });

  // ------------------------------------------------------------------ quick starts (bấm là sinh luôn)
  const QUICK_HINT = {
    compare: "Ba làn: mô hình gốc, MusicGen-VN, một clip thật của người chơi chưa gặp",
    pair: "Hai clip cùng seed, câu chỉ khác \"mellow\" và \"bright\"",
  };
  function renderSuggestions() {
    const el = $("#suggest"); el.innerHTML = "";
    state.presets.filter((p) => p.instrument === state.inst).forEach((p) => {
      const b = document.createElement("button"); b.type = "button"; b.className = "quick-btn";
      b.innerHTML = `<b>${escapeHtml(p.label)}</b><span>${escapeHtml(QUICK_HINT[p.mode] || sentenceCase(state.byId[p.instrument].name))}</span>`;
      b.addEventListener("click", async () => { await applyPreset(p); generate(); });
      el.appendChild(b);
    });
  }
  async function applyPreset(p) {
    setMode(p.mode);
    state.attrs = { ...(p.attrs || {}) }; renderAttrs();
    await composeCaption();
    setRange("#cfg", p.cfg_scale); setRange("#temp", p.temperature);
    $("#seed").value = p.seed ?? "";
    updateTweakSummary();
  }

  // ------------------------------------------------------------------ mode
  function setMode(mode) {
    state.mode = mode;
    $$("#modeSeg button").forEach((b) => b.setAttribute("aria-checked", String(b.dataset.mode === mode)));
    if (mode === "pair" && state.attrs.brightness) { delete state.attrs.brightness; composeCaption(); }
    if (state.byId[state.inst]) renderAttrs();
    $("#promptHint").textContent = mode === "pair"
      ? "Chế độ cặp ghép câu hai lần từ các thuộc tính đã chọn, một lần thêm \"warm, mellow\", một lần thêm \"bright, clear\"; câu sửa tay không được dùng."
      : "Câu được ghép theo đúng cách đặt câu lúc huấn luyện; có thể sửa tay. T5 không đọc được dấu tiếng Việt nên câu viết tiếng Anh, tên nhạc cụ không dấu.";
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
  function updateTweakSummary() {
    const s = $("#seed").value.trim();
    $("#tweakSummary").textContent = `${num($("#dur").value, 1)} s · CFG ${num($("#cfg").value, 1)} · ${s ? "seed " + s : "seed ngẫu nhiên"}`;
  }

  // ------------------------------------------------------------------ timing estimate
  const rtfGuess = () => store.get("rtf", null) || ((state.status?.device || "").startsWith("cuda") ? 3 : 7.5);
  const passes = () => (state.mode === "compare" || state.mode === "pair" ? 2 : 1);
  const estimate = () => passes() * (Number($("#dur").value) * rtfGuess() + 1.5);
  function updateGoNote() {
    const s = state.status?.state;
    $("#goNote").textContent = s === "ready" ? `Khoảng ${Math.round(estimate())} giây trên ${deviceName(state.status.device)}`
      : s === "error" ? "Mô hình chưa nạp được" : "Đang chờ mô hình nạp xong";
  }

  // ------------------------------------------------------------------ generate
  async function callGenerate(body) {
    const r = await fetch("/api/generate", { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify(body) });
    const d = await r.json().catch(() => ({}));
    if (!r.ok) throw new Error(detailText(d) || `server trả về mã ${r.status}`);
    return d;
  }
  // Cặp ấm / sáng: hai lần sinh bằng LoRA, cùng seed, câu chỉ khác phần âm sắc.
  async function generatePair(base) {
    const others = { ...state.attrs }; delete others.brightness;
    const [capM, capB] = await Promise.all([fetchCaption({ ...others, brightness: "mellow" }), fetchCaption({ ...others, brightness: "bright" })]);
    const m = await callGenerate({ ...base, mode: "lora", prompt: capM });
    const b = await callGenerate({ ...base, mode: "lora", prompt: capB, seed: m.seed });
    const tag = (v, key, prompt) => ({ ...v, key, prompt });
    return { ...m, mode: "pair", prompt: `${capM} | ${capB}`,
      variants: [tag(m.variants[0], "mellow", capM), tag(b.variants[0], "bright", capB)] };
  }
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
      const d = state.mode === "pair" ? await generatePair(body) : await callGenerate(body);
      const gen = d.variants.filter((v) => v.rtf);
      if (gen.length) store.set("rtf", +(0.5 * rtfGuess() + 0.5 * gen.reduce((a, v) => a + v.rtf, 0) / gen.length).toFixed(2));
      d._at = new Date();
      state.history.unshift(d); state.history = state.history.slice(0, 12);
      setBusy(false); showTake(d);
      if (matchMedia("(max-width: 920px)").matches) $("#results").scrollIntoView?.({ behavior: "smooth", block: "start" });
    } catch (e) {
      setBusy(false);
      showError(`Không sinh được âm thanh: ${e.message}`);
    }
  }
  const detailText = (d) => typeof d.detail === "string" ? d.detail : Array.isArray(d.detail) ? d.detail.map((x) => `${x.loc?.slice(-1)[0]}: ${x.msg}`).join("; ") : "";
  function showError(msg) { const e = $("#error"); e.hidden = !msg; e.textContent = msg || ""; }
  $("#goBtn").addEventListener("click", generate);

  const MODE_TEXT = { lora: "MusicGen-VN", base: "mô hình gốc", compare: "so sánh mô hình gốc, MusicGen-VN và clip thật", pair: "cặp tiếng ấm / tiếng sáng cùng seed" };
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
      $("#score").hidden = true; $("#takeNote").hidden = true; $("#empty").hidden = true;
      $("#takeLine").innerHTML = `Đang sinh <b>${escapeHtml(state.byId[state.inst].name.toLowerCase())}</b>, ${MODE_TEXT[state.mode]}.`;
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
      $("#empty").hidden = false; $("#takeLine").textContent = "";
    }
  }

  // ------------------------------------------------------------------ results
  function renderTakeLine(d) {
    const p = d.params;
    $("#takeLine").innerHTML = `<b>${escapeHtml(sentenceCase(d.instrument_name))}</b>, ${MODE_TEXT[d.mode] || d.mode}. Seed ${d.seed}, CFG ${num(p.cfg_scale, 1)}, nhiệt độ ${num(p.temperature, 2)}, ${num(d.duration, 1)} giây.`;
  }
  function showTake(d) {
    pauseAll();
    state.current = d;
    renderTakeLine(d);
    let note = d.note || "";
    if (d.mode === "pair") {
      const [m, b] = d.variants.map((v) => v.analysis.centroid_hz);
      if (m && b) note = `Độ sáng đo được (spectral centroid): tiếng sáng ${b > m ? "cao hơn" : "không cao hơn"} tiếng ấm ${num(Math.abs(b - m), 0)} Hz. Một cặp có thể ngược hướng; phép đo 32 cặp cho tỉ lệ đúng hướng như nhãn ở mục Độ sáng.`;
    }
    $("#takeNote").hidden = !note; $("#takeNote").textContent = note;
    const lanes = $("#lanes"); lanes.innerHTML = "";
    d.variants.forEach((v) => lanes.appendChild(buildLane(v, d)));
    $("#score").hidden = false; $("#empty").hidden = true;
    renderHistory();
    requestAnimationFrame(() => { drawRuler(); $$(".lane").forEach(drawLane); });
  }

  const LANE_NAMES = {
    lora: "MusicGen-VN", base: "Mô hình gốc", real: "Clip thật, tập test",
    mellow: "Tiếng ấm (\"warm, mellow\")", bright: "Tiếng sáng (\"bright, clear\")",
  };
  function buildLane(v, take) {
    const lane = $("#laneTpl").content.firstElementChild.cloneNode(true);
    lane.dataset.key = v.key;
    $(".lane-name", lane).textContent = LANE_NAMES[v.key] || v.label;
    const a = v.analysis, facts = [];
    if (v.elapsed != null) facts.push(`Sinh trong <b>${num(v.elapsed, 1)} s</b>, RTF ${num(v.rtf, 2)}`);
    else facts.push(`Người chơi chưa gặp khi huấn luyện${v.label?.includes("nguồn ") ? ", " + escapeHtml(v.label.slice(v.label.indexOf("nguồn ")).replace(/\)$/, "")) : ""}`);
    if (a.centroid_hz) facts.push(`Độ sáng (centroid) <b>${num(a.centroid_hz, 0)} Hz</b>`);
    facts.push(a.median_f0 ? `Cao độ giữa <b>${num(a.median_f0, 0)} Hz</b> (${nearestWestern(a.median_f0)}), có cao độ ${Math.round(a.voiced_ratio * 100)}% thời gian` : "Không đo được cao độ rõ ràng");
    $(".lane-facts", lane).innerHTML = facts.map((f) => `<li>${f}</li>`).join("");
    const dl = $(".lane-dl", lane); dl.href = v.audio_url; dl.setAttribute("download", v.audio_url.split("/").pop());
    if (v.prompt) dl.title = v.prompt;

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
  const HIST_MODE = { compare: "so sánh", base: "mô hình gốc", lora: "MusicGen-VN", pair: "cặp ấm/sáng" };
  function renderHistory() {
    $("#history").hidden = state.history.length < 2;
    const ol = $("#historyList"); ol.innerHTML = "";
    state.history.forEach((d) => {
      const li = document.createElement("li"), b = document.createElement("button");
      b.type = "button"; b.setAttribute("aria-current", String(d === state.current));
      b.innerHTML = `<span>${escapeHtml(sentenceCase(d.instrument_name))}, ${HIST_MODE[d.mode] || d.mode}, seed ${d.seed}</span><time>${d._at.toLocaleTimeString("vi-VN")}</time>`;
      b.addEventListener("click", () => showTake(d));
      li.appendChild(b); ol.appendChild(li);
    });
  }

  // ------------------------------------------------------------------ keyboard
  document.addEventListener("keydown", (e) => {
    if ((e.ctrlKey || e.metaKey) && e.key === "Enter") { e.preventDefault(); generate(); return; }
    const t = document.activeElement;
    const typing = /^(INPUT|TEXTAREA|SELECT)$/.test(t?.tagName) || t?.isContentEditable;
    if (e.code === "Space" && !typing && !t?.closest?.("button, summary")) {
      const lane = state.active && document.body.contains(state.active) ? state.active : $(".lane");
      if (lane) { e.preventDefault(); lane._audio.paused ? lane._audio.play() : lane._audio.pause(); }
    }
  });

  // ------------------------------------------------------------------ boot
  setMode("lora");
  loadCatalogue().catch((e) => showError("Không tải được danh sách nhạc cụ: " + e.message));
  poll();
})();
