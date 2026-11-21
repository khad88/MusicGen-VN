/**
 * MusicGen-VN Web Studio — Frontend Application Engine
 *
 * Modules:
 * 1. Theme Controller (Dark / Light with persistence & audio re-theming)
 * 2. Audio Engine (WaveSurfer interactive visualizer & HTML5 fallback)
 * 3. Presets Library Manager (REST sync & quick-fill)
 * 4. Inference Pipeline (State orchestration, progress tracking, telemetry)
 * 5. Toast & Micro-interactions
 */

(function () {
  "use strict";

  // Global application state
  let currentMode = "lora";
  let isGenerating = false;
  let activeWaveSurfer = null;

  // Curated Preset Library (Vietnamese traditional repertoire & benchmark prompts)
  const PRESETS_LIBRARY = [
    {
      label: "Đàn Tranh — Nhẹ nhàng",
      instrument: "Đàn Tranh",
      technique: "[rung_can]",
      prompt: "Tiếng đàn tranh du dương, nhẹ nhàng như gió thoảng, chậm rãi",
      cfg_scale: 3.5,
      duration: 4.0
    },
    {
      label: "Đàn Bầu — Da diết",
      instrument: "Đàn Bầu",
      technique: "[uon_can]",
      prompt: "Đàn bầu rung lên da diết, luyến láy buồn man mác, sâu lắng",
      cfg_scale: 4.0,
      duration: 4.0
    },
    {
      label: "Sáo Trúc — Thanh thản",
      instrument: "Sáo Trúc",
      technique: "[luyen_hoi]",
      prompt: "Sáo trúc ngân nga thanh thản, thoáng nhẹ như mây trôi giữa trưa hè",
      cfg_scale: 3.0,
      duration: 4.0
    },
    {
      label: "Đàn Tranh — Vui tươi",
      instrument: "Đàn Tranh",
      technique: "[phi_ngon]",
      prompt: "Đàn tranh gảy khúc vui tươi, rộn ràng mùa xuân, nhịp điệu linh hoạt",
      cfg_scale: 3.5,
      duration: 4.0
    },
    {
      label: "Đàn Bầu — Trầm lắng",
      instrument: "Đàn Bầu",
      technique: "[uon_can]",
      prompt: "Đàn bầu trầm lắng, uốn lượn chậm rãi, giai điệu cổ kính xa xưa",
      cfg_scale: 4.5,
      duration: 4.0
    },
    {
      label: "Sáo Trúc — Linh hoạt",
      instrument: "Sáo Trúc",
      technique: "[phi_ngon]",
      prompt: "Sáo trúc linh hoạt, luyến hơi dài, trong trẻo vang xa núi đồi",
      cfg_scale: 3.5,
      duration: 4.0
    }
  ];

  /* ==========================================================================
     1. Theme Controller (Dark / Light Mode)
     ========================================================================== */

  function initTheme() {
    const savedTheme = localStorage.getItem("musicgen_vn_theme") ||
      (window.matchMedia("(prefers-color-scheme: light)").matches ? "light" : "dark");
    applyTheme(savedTheme);

    const themeToggleBtn = document.getElementById("themeToggleBtn");
    if (themeToggleBtn) {
      themeToggleBtn.addEventListener("click", () => {
        const current = document.documentElement.getAttribute("data-theme") || "dark";
        const nextTheme = current === "dark" ? "light" : "dark";
        applyTheme(nextTheme);
        showToast(`Chế độ giao diện: ${nextTheme === "dark" ? "Tối" : "Sáng"}`, "info");
      });
    }
  }

  function applyTheme(theme) {
    document.documentElement.setAttribute("data-theme", theme);
    localStorage.setItem("musicgen_vn_theme", theme);

    if (activeWaveSurfer) {
      const isDark = (theme === "dark");
      activeWaveSurfer.setOptions({
        waveColor: isDark ? "#3730a3" : "#cbd5e1",
        progressColor: isDark ? "#818cf8" : "#6366f1",
        cursorColor: isDark ? "#c084fc" : "#4f46e5",
      });
    }

    refreshIcons();
  }

  function refreshIcons() {
    if (window.lucide && typeof window.lucide.createIcons === "function") {
      window.lucide.createIcons();
    }
  }

  /* ==========================================================================
     2. Audio Engine (WaveSurfer & Native Fallback)
     ========================================================================== */

  function formatTime(seconds) {
    if (isNaN(seconds) || seconds < 0) return "0:00";
    const mins = Math.floor(seconds / 60);
    const secs = Math.floor(seconds % 60);
    return `${mins}:${secs < 10 ? "0" : ""}${secs}`;
  }

  function setupWaveSurfer(audioUrl) {
    const container = document.getElementById("waveformContainer");
    const nativePlayer = document.getElementById("nativeAudioPlayer");
    const waveBox = document.getElementById("waveformBox");

    if (window.WaveSurfer && container) {
      waveBox.style.display = "flex";
      nativePlayer.style.display = "none";

      if (activeWaveSurfer) {
        activeWaveSurfer.destroy();
        activeWaveSurfer = null;
      }

      const isDark = (document.documentElement.getAttribute("data-theme") || "dark") === "dark";

      activeWaveSurfer = WaveSurfer.create({
        container: container,
        waveColor: isDark ? "#3730a3" : "#cbd5e1",
        progressColor: isDark ? "#818cf8" : "#6366f1",
        cursorColor: isDark ? "#c084fc" : "#4f46e5",
        cursorWidth: 2,
        barWidth: 3,
        barRadius: 3,
        barGap: 2,
        height: 64,
        normalize: true,
        url: audioUrl,
      });

      const timeDisplay = document.getElementById("waveTimeDisplay");

      activeWaveSurfer.on("ready", (duration) => {
        timeDisplay.textContent = `0:00 / ${formatTime(duration)}`;
        updateWavePlayButton(false);
      });

      activeWaveSurfer.on("audioprocess", (currentTime) => {
        const total = activeWaveSurfer.getDuration() || 0;
        timeDisplay.textContent = `${formatTime(currentTime)} / ${formatTime(total)}`;
      });

      activeWaveSurfer.on("finish", () => {
        updateWavePlayButton(false);
        activeWaveSurfer.seekTo(0);
      });

      activeWaveSurfer.on("play", () => updateWavePlayButton(true));
      activeWaveSurfer.on("pause", () => updateWavePlayButton(false));

    } else {
      // Fallback: native HTML5 audio
      waveBox.style.display = "none";
      nativePlayer.style.display = "block";
      nativePlayer.src = audioUrl;
      nativePlayer.load();
    }
  }

  function toggleWavePlay() {
    if (activeWaveSurfer) {
      activeWaveSurfer.playPause();
    }
  }

  function updateWavePlayButton(isPlaying) {
    const btn = document.getElementById("wavePlayBtn");
    if (btn) {
      btn.innerHTML = isPlaying ? '<i data-lucide="pause"></i>' : '<i data-lucide="play"></i>';
      refreshIcons();
    }
  }

  /* ==========================================================================
     3. Presets Library Manager
     ========================================================================== */

  function renderPresets(presets) {
    const container = document.getElementById("presetListContainer");
    if (!container) return;
    container.innerHTML = "";
    presets.forEach((p) => {
      const item = document.createElement("div");
      item.className = "preset-item";
      item.innerHTML = `
        <div class="preset-item-header">
          <span class="preset-item-name">${p.label}</span>
          <span class="preset-item-tag">${p.technique}</span>
        </div>
        <div class="preset-item-desc">${p.prompt}</div>
      `;
      item.addEventListener("click", () => applyPreset(p));
      container.appendChild(item);
    });
  }

  function applyPreset(preset) {
    const promptEl = document.getElementById("promptInput");
    const charCounter = document.getElementById("charCounter");
    const cfgSlider = document.getElementById("cfgSlider");
    const cfgValBadge = document.getElementById("cfgValBadge");
    const durSlider = document.getElementById("durationSlider");
    const durValBadge = document.getElementById("durationValBadge");

    if (promptEl) {
      promptEl.value = preset.prompt;
      if (charCounter) charCounter.textContent = `${preset.prompt.length} ký tự`;
    }

    const instSel = document.getElementById("instrumentSelect");
    if (instSel) {
      for (let i = 0; i < instSel.options.length; i++) {
        if (instSel.options[i].value === preset.instrument) {
          instSel.selectedIndex = i;
          break;
        }
      }
    }

    const techSel = document.getElementById("techniqueSelect");
    if (techSel) {
      for (let i = 0; i < techSel.options.length; i++) {
        if (techSel.options[i].value === preset.technique) {
          techSel.selectedIndex = i;
          break;
        }
      }
    }

    if (cfgSlider && cfgValBadge) {
      cfgSlider.value = preset.cfg_scale;
      cfgValBadge.textContent = preset.cfg_scale.toFixed(1);
    }

    if (durSlider && durValBadge) {
      durSlider.value = preset.duration;
      durValBadge.textContent = `${preset.duration.toFixed(1)}s`;
    }

    showToast(`Đã áp dụng mẫu: ${preset.label}`, "info");
  }

  async function loadPresetsFromApi() {
    try {
      const res = await fetch("/presets", { method: "POST" });
      if (res.ok) {
        const data = await res.json();
        renderPresets(data);
        return;
      }
    } catch (e) {
      // offline fallback
    }
    renderPresets(PRESETS_LIBRARY);
  }

  /* ==========================================================================
     4. Inference Pipeline & View States
     ========================================================================== */

  function setViewState(state) {
    const emptyView = document.getElementById("viewEmpty");
    const loadingView = document.getElementById("viewLoading");
    const resultView = document.getElementById("viewResult");

    if (emptyView) emptyView.style.display = (state === "empty") ? "flex" : "none";
    if (loadingView) loadingView.style.display = (state === "loading") ? "flex" : "none";
    if (resultView) resultView.style.display = (state === "result") ? "flex" : "none";
  }

  async function handleGenerate() {
    if (isGenerating) return;

    const promptEl = document.getElementById("promptInput");
    const promptText = promptEl ? promptEl.value.trim() : "";
    if (!promptText) {
      showToast("Vui lòng nhập mô tả âm thanh.", "error");
      if (promptEl) promptEl.focus();
      return;
    }

    const cfgSlider = document.getElementById("cfgSlider");
    const durSlider = document.getElementById("durationSlider");

    const payload = {
      prompt: promptText,
      instrument: document.getElementById("instrumentSelect").value,
      technique: document.getElementById("techniqueSelect").value,
      cfg_scale: cfgSlider ? parseFloat(cfgSlider.value) : 3.5,
      duration: durSlider ? parseFloat(durSlider.value) : 4.0,
      mode: currentMode,
    };

    isGenerating = true;
    const btn = document.getElementById("generateBtn");
    const btnText = document.getElementById("generateBtnText");
    if (btn) btn.disabled = true;
    if (btnText) btnText.textContent = "Đang xử lý...";

    setViewState("loading");

    const loadingStages = [
      "Mã hóa văn bản (T5 Text Encoder)...",
      "Gán điều kiện LoRA Transformer...",
      "Sinh token âm nhạc qua KV-Cache...",
      "Giải mã EnCodec Decoder 32 kHz...",
      "Kết xuất Mel-Spectrogram...",
    ];
    let step = 0;
    const stepTimer = setInterval(() => {
      const statusEl = document.getElementById("loadingStatusText");
      if (statusEl && step < loadingStages.length) {
        statusEl.textContent = loadingStages[step++];
      }
    }, 450);

    try {
      const res = await fetch("/generate", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify(payload),
      });

      if (!res.ok) {
        const errJson = await res.json().catch(() => ({}));
        throw new Error(errJson.error || `Lỗi HTTP ${res.status}`);
      }

      const data = await res.json();
      clearInterval(stepTimer);
      displayResults(data, payload);
      setViewState("result");
      showToast("Sinh âm thanh thành công!", "success");

    } catch (err) {
      clearInterval(stepTimer);
      setViewState("empty");
      showToast("Lỗi: " + err.message, "error");
    } finally {
      isGenerating = false;
      if (btn) btn.disabled = false;
      if (btnText) btnText.textContent = "Tạo âm thanh (Ctrl+Enter)";
      refreshIcons();
    }
  }

  function displayResults(data, payload) {
    const isCompare = (payload.mode === "compare" && data.comparison);

    const singlePlayerWrap = document.getElementById("singleTrackPlayer");
    const compGroup = document.getElementById("comparisonTrackGroup");

    if (isCompare) {
      if (singlePlayerWrap) singlePlayerWrap.style.display = "none";
      if (compGroup) compGroup.style.display = "flex";

      const loraAudio = document.getElementById("compAudioLora");
      if (loraAudio) { loraAudio.src = data.comparison.lora.audio_url; loraAudio.load(); }

      const baseAudio = document.getElementById("compAudioBase");
      if (baseAudio) { baseAudio.src = data.comparison.base_zeroshot.audio_url; baseAudio.load(); }

      const realAudio = document.getElementById("compAudioReal");
      if (realAudio) { realAudio.src = data.comparison.real_ref.audio_url; realAudio.load(); }

      const badge = document.getElementById("specModeBadge");
      if (badge) badge.textContent = "Đối chiếu A/B/C";
    } else {
      if (singlePlayerWrap) singlePlayerWrap.style.display = "flex";
      if (compGroup) compGroup.style.display = "none";

      setupWaveSurfer(data.audio_url);

      const titleEl = document.getElementById("resTrackTitle");
      if (titleEl) {
        titleEl.textContent = `${payload.instrument} · ${payload.technique} — ${data.model_mode}`;
      }

      const subEl = document.getElementById("resTrackSub");
      if (subEl) {
        subEl.textContent = `${data.duration_generated.toFixed(1)}s · 32,000 Hz · RTF: ${data.rtf.toFixed(3)}`;
      }

      const dlBtn = document.getElementById("resDownloadBtn");
      if (dlBtn) {
        dlBtn.href = data.audio_url;
        dlBtn.download = `musicgen-vn-${payload.instrument.toLowerCase().replace(/\s/g, '_')}.wav`;
      }

      const badge = document.getElementById("specModeBadge");
      if (badge) badge.textContent = data.model_mode;
    }

    const specImg = document.getElementById("spectrogramImage");
    if (specImg) specImg.src = data.spectrogram_url;

    const rtfEl = document.getElementById("mRtfVal");
    if (rtfEl) {
      rtfEl.textContent = data.rtf.toFixed(3);
      rtfEl.className = "metric-val " + (data.rtf <= 0.70 ? "highlight" : "");
    }

    const durEl = document.getElementById("mDurVal");
    if (durEl) durEl.textContent = `${data.duration_generated.toFixed(1)}s`;

    const latEl = document.getElementById("mLatencyVal");
    if (latEl) latEl.textContent = `${data.inference_time.toFixed(2)}s`;

    refreshIcons();
  }

  /* ==========================================================================
     5. Toast Notification System
     ========================================================================== */

  let toastTimer;
  function showToast(msg, type = "info") {
    const toast = document.getElementById("toastNotification");
    const msgEl = document.getElementById("toastMessage");
    if (!toast || !msgEl) return;

    msgEl.textContent = msg;
    toast.className = `toast-box visible toast-${type}`;
    clearTimeout(toastTimer);
    toastTimer = setTimeout(() => {
      toast.classList.remove("visible");
    }, 3200);
  }

  /* ==========================================================================
     6. Initialization & Global Bindings
     ========================================================================== */

  document.addEventListener("DOMContentLoaded", () => {
    initTheme();
    loadPresetsFromApi();
    setViewState("empty");

    // Slider bindings
    const cfgSlider = document.getElementById("cfgSlider");
    const cfgValBadge = document.getElementById("cfgValBadge");
    if (cfgSlider && cfgValBadge) {
      cfgSlider.addEventListener("input", (e) => {
        cfgValBadge.textContent = parseFloat(e.target.value).toFixed(1);
      });
    }

    const durSlider = document.getElementById("durationSlider");
    const durValBadge = document.getElementById("durationValBadge");
    if (durSlider && durValBadge) {
      durSlider.addEventListener("input", (e) => {
        durValBadge.textContent = `${parseFloat(e.target.value).toFixed(1)}s`;
      });
    }

    // Textarea char counter
    const promptEl = document.getElementById("promptInput");
    const charCounter = document.getElementById("charCounter");
    if (promptEl && charCounter) {
      promptEl.addEventListener("input", () => {
        charCounter.textContent = `${promptEl.value.length} ký tự`;
      });

      promptEl.addEventListener("keydown", (e) => {
        if ((e.ctrlKey || e.metaKey) && e.key === "Enter") {
          handleGenerate();
        }
      });
    }

    // Mode segmented buttons
    const segButtons = document.querySelectorAll("#modeControl .seg-btn");
    segButtons.forEach((btn) => {
      btn.addEventListener("click", () => {
        segButtons.forEach((b) => b.classList.remove("active"));
        btn.classList.add("active");
        currentMode = btn.getAttribute("data-mode");
        showToast(`Chế độ: ${btn.textContent}`, "info");
      });
    });

    // Generate button click
    const genBtn = document.getElementById("generateBtn");
    if (genBtn) {
      genBtn.addEventListener("click", handleGenerate);
    }

    // Wave play button click
    const wavePlayBtn = document.getElementById("wavePlayBtn");
    if (wavePlayBtn) {
      wavePlayBtn.addEventListener("click", toggleWavePlay);
    }

    refreshIcons();
  });

  // Expose key API handlers globally for inline callers if needed
  window.handleGenerate = handleGenerate;
  window.toggleWavePlay = toggleWavePlay;
  window.applyPreset = applyPreset;
})();
