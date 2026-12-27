/* K87 RGB Studio main controller */
(() => {
  const SWATCHES = [
    "#00A8FF", "#FF2A6D", "#05FFA1", "#FFBE0B",
    "#9B5DE5", "#FF5400", "#FFFFFF", "#000000",
  ];

  const state = {
    keys: [],
    modes: [],
    colorsByLed: {},
    activeColor: "#00A8FF",
    mapSize: 128,
    testingIndex: null,
    debounceTimer: null,
  };

  const $ = (id) => document.getElementById(id);

  function showToast(msg, isError = false) {
    const toast = $("toast");
    toast.textContent = msg;
    toast.className = `toast show${isError ? " error" : ""}`;
    clearTimeout(toast._t);
    toast._t = setTimeout(() => toast.classList.remove("show"), 2600);
  }

  async function api(path, options = {}) {
    const res = await fetch(path, {
      headers: { "Content-Type": "application/json" },
      ...options,
    });
    const data = await res.json();
    if (!res.ok) throw new Error(data.detail || `HTTP ${res.status}`);
    return data;
  }

  function initTheme() {
    const savedTheme = localStorage.getItem("k87-theme");
    const prefersDark = window.matchMedia("(prefers-color-scheme: dark)").matches;
    document.documentElement.dataset.theme = savedTheme || (prefersDark ? "dark" : "light");

    const savedSeed = localStorage.getItem("k87-seed") || "indigo";
    document.documentElement.dataset.seed = savedSeed;
    $("seedSelect").value = savedSeed;

    $("themeToggle").addEventListener("click", () => {
      const next = document.documentElement.dataset.theme === "dark" ? "light" : "dark";
      document.documentElement.dataset.theme = next;
      localStorage.setItem("k87-theme", next);
    });
    $("seedSelect").addEventListener("change", (ev) => {
      document.documentElement.dataset.seed = ev.target.value;
      localStorage.setItem("k87-seed", ev.target.value);
    });
  }

  function initTabs() {
    document.querySelectorAll(".tab-btn").forEach((btn) => {
      btn.addEventListener("click", () => {
        document.querySelectorAll(".tab-btn").forEach((b) => b.classList.remove("active"));
        document.querySelectorAll(".tab-panel").forEach((p) => p.classList.remove("active"));
        btn.classList.add("active");
        $(`tab-${btn.dataset.tab}`).classList.add("active");
      });
    });
  }

  let colorStripApi = null;

  function setActiveColor(hex, fromStrip = false) {
    const norm = hex.toUpperCase();
    state.activeColor = norm;
    $("activeColor").value = norm;
    $("activeColorHex").value = norm;
    document.querySelectorAll(".swatch").forEach((s) => {
      s.classList.toggle("active", s.dataset.hex === norm);
    });
    if (!fromStrip && colorStripApi) colorStripApi.syncFromHex(norm);
  }

  function initSwatches() {
    const bar = $("swatchBar");
    bar.innerHTML = "";
    for (const hex of SWATCHES) {
      const btn = document.createElement("button");
      btn.type = "button";
      btn.className = "swatch";
      btn.dataset.hex = hex;
      btn.style.background = hex;
      btn.title = hex;
      btn.addEventListener("click", () => setActiveColor(hex));
      bar.appendChild(btn);
    }
    setActiveColor(state.activeColor);

    $("activeColor").addEventListener("input", (ev) => setActiveColor(ev.target.value));
    $("activeColorHex").addEventListener("change", (ev) => {
      const val = ev.target.value.trim();
      if (/^#?[0-9A-Fa-f]{6}$/.test(val)) {
        setActiveColor(val.startsWith("#") ? val : `#${val}`);
      }
    });

    if (window.K87ColorStrip) {
      colorStripApi = window.K87ColorStrip.init({
        hueEl: $("hueStrip"),
        hueThumbEl: $("hueThumb"),
        lightEl: $("lightStrip"),
        lightThumbEl: $("lightThumb"),
        initialHex: state.activeColor,
        onColorChange: (hex) => setActiveColor(hex, true),
      });
    }
  }

  function scheduleDirectSend() {
    if (!$("livePreviewToggle").checked) return;
    clearTimeout(state.debounceTimer);
    state.debounceTimer = setTimeout(sendDirectFrame, 90);
  }

  async function sendDirectFrame() {
    try {
      await api("/api/rgb/direct", {
        method: "POST",
        body: JSON.stringify({ led_colors: state.colorsByLed, background: "#000000" }),
      });
    } catch (err) {
      showToast(err.message, true);
    }
  }

  function fillGroup(group) {
    const color = group === "clear" ? "#000000" : state.activeColor;
    for (const key of state.keys) {
      if (group === "all" || group === "clear" || key.group === group) {
        state.colorsByLed[key.led_index] = color;
      }
    }
    window.K87KeyboardUI.refreshAllKeyVisuals($("keyboardChassis"), state.colorsByLed);
    scheduleDirectSend();
  }

  function renderPresets(presets) {
    const container = $("presetsList");
    container.innerHTML = "";
    const names = Object.keys(presets);
    if (!names.length) {
      container.innerHTML = `<span style="color:var(--md-on-surface-variant);font-size:0.86rem;">Nessun preset salvato.</span>`;
      return;
    }
    for (const name of names) {
      const chip = document.createElement("span");
      chip.className = "preset-chip";
      const loadBtn = document.createElement("button");
      loadBtn.textContent = name;
      loadBtn.addEventListener("click", () => {
        state.colorsByLed = {};
        for (const [k, v] of Object.entries(presets[name])) state.colorsByLed[Number(k)] = v;
        window.K87KeyboardUI.refreshAllKeyVisuals($("keyboardChassis"), state.colorsByLed);
        scheduleDirectSend();
        showToast(`Preset "${name}" caricato`);
      });
      const delBtn = document.createElement("button");
      delBtn.textContent = "×";
      delBtn.title = "Elimina preset";
      delBtn.addEventListener("click", async () => {
        try {
          const res = await api(`/api/presets/${encodeURIComponent(name)}`, { method: "DELETE" });
          renderPresets(res.presets);
          showToast(`Preset "${name}" eliminato`);
        } catch (err) {
          showToast(err.message, true);
        }
      });
      chip.append(loadBtn, delBtn);
      container.appendChild(chip);
    }
  }

  function renderAllViews() {
    window.K87KeyboardUI.renderKeyboard(
      $("keyboardChassis"),
      state.keys,
      state.colorsByLed,
      () => state.activeColor,
      () => scheduleDirectSend(),
    );
    window.K87KeyboardUI.renderMatrix(
      $("matrixGrid"),
      state.keys,
      state.mapSize,
      state.testingIndex,
      async (idx) => {
        state.testingIndex = idx;
        $("remapIndexInput").value = idx;
        renderAllViews();
        try {
          await api("/api/rgb/test-index", {
            method: "POST",
            body: JSON.stringify({ led_index: idx, color: state.activeColor === "#000000" ? "#FF3366" : state.activeColor }),
          });
          showToast(`LED #${idx} acceso in RAM`);
        } catch (err) {
          showToast(err.message, true);
        }
      },
    );

    const sel = $("remapKeySelect");
    const prev = sel.value;
    sel.innerHTML = "";
    for (const k of state.keys) {
      const opt = document.createElement("option");
      opt.value = k.key_id;
      opt.textContent = `${k.label} (${k.key_id}) — attuale #${k.led_index}`;
      sel.appendChild(opt);
    }
    if (prev) sel.value = prev;
  }

  async function refreshStatus() {
    const st = await api("/api/status");
    const dot = $("statusDot");
    if (st.connected) {
      dot.className = "status-dot connected";
      $("statusText").textContent = `${st.device_name} (${st.vendor_id}:${st.product_id}) · EVision V2`;
      state.mapSize = st.map_size || 128;
    } else {
      dot.className = "status-dot disconnected";
      $("statusText").textContent = `Tastiera non connessa (${st.error || "verifica USB"})`;
    }
    $("uiVersionBadge").textContent = `UI v${st.ui_version}`;
    $("apiVersionBadge").textContent = `API v${st.api_version}`;
    $("aboutVersion").textContent = `v${st.ui_version}`;
  }

  function wireActions() {
    document.querySelectorAll("[data-fill]").forEach((btn) => {
      btn.addEventListener("click", () => fillGroup(btn.dataset.fill));
    });

    $("sendDirectBtn").addEventListener("click", async () => {
      await sendDirectFrame();
      showToast("Frame RGB inviato in RAM (refresh continuo attivo)");
    });

    $("saveCustomBtn").addEventListener("click", async () => {
      try {
        await api("/api/rgb/custom", {
          method: "POST",
          body: JSON.stringify({
            led_colors: state.colorsByLed,
            background: "#000000",
            colorset: 0,
            brightness: Number($("hwBrightness").value) || 4,
          }),
        });
        showToast("Schema Per-Key salvato nella flash della tastiera!");
      } catch (err) {
        showToast(err.message, true);
      }
    });

    const resetAction = async () => {
      try {
        await api("/api/rgb/reset", { method: "POST" });
        state.testingIndex = null;
        renderAllViews();
        showToast("Modalità hardware ripristinata");
      } catch (err) {
        showToast(err.message, true);
      }
    };
    $("resetDirectBtn").addEventListener("click", resetAction);
    $("mapperResetBtn").addEventListener("click", resetAction);

    $("savePresetBtn").addEventListener("click", async () => {
      const name = $("presetNameInput").value.trim();
      if (!name) return showToast("Inserisci un nome per il preset", true);
      try {
        const res = await api("/api/presets", {
          method: "POST",
          body: JSON.stringify({ name, colors: state.colorsByLed }),
        });
        $("presetNameInput").value = "";
        renderPresets(res.presets);
        showToast(`Preset "${name}" salvato`);
      } catch (err) {
        showToast(err.message, true);
      }
    });

    $("hwBrightness").addEventListener("input", (e) => { $("hwBrightnessVal").textContent = e.target.value; });
    $("hwSpeed").addEventListener("input", (e) => { $("hwSpeedVal").textContent = e.target.value; });

    $("applyHwModeBtn").addEventListener("click", async () => {
      try {
        await api("/api/rgb/mode", {
          method: "POST",
          body: JSON.stringify({
            mode: Number($("hwModeSelect").value),
            color: $("hwColor").value,
            brightness: Number($("hwBrightness").value),
            speed: Number($("hwSpeed").value),
            random_colors: $("hwRandom").checked,
          }),
        });
        showToast("Modalità hardware applicata sulla tastiera!");
      } catch (err) {
        showToast(err.message, true);
      }
    });

    $("saveRemapBtn").addEventListener("click", async () => {
      try {
        await api("/api/keymap", {
          method: "POST",
          body: JSON.stringify({
            key_id: $("remapKeySelect").value,
            led_index: Number($("remapIndexInput").value),
          }),
        });
        const layout = await api("/api/layout");
        state.keys = layout.keys;
        renderAllViews();
        showToast("Mappatura tasto salvata!");
      } catch (err) {
        showToast(err.message, true);
      }
    });

    $("aboutBtn").addEventListener("click", () => $("aboutModal").classList.add("open"));
    $("closeAboutBtn").addEventListener("click", () => $("aboutModal").classList.remove("open"));
    $("aboutModal").addEventListener("click", (ev) => {
      if (ev.target === $("aboutModal")) $("aboutModal").classList.remove("open");
    });
  }

  async function bootstrap() {
    initTheme();
    initTabs();
    initSwatches();
    wireActions();

    await refreshStatus();
    const layout = await api("/api/layout");
    state.keys = layout.keys;
    state.modes = layout.modes;

    const modeSel = $("hwModeSelect");
    for (const m of state.modes) {
      const opt = document.createElement("option");
      opt.value = m.id;
      opt.textContent = m.name;
      if (m.id === 6) opt.selected = true; // Static default
      modeSel.appendChild(opt);
    }

    const savedState = await api("/api/state");
    if (savedState && savedState.led_colors) {
      for (const [k, v] of Object.entries(savedState.led_colors)) {
        state.colorsByLed[Number(k)] = v;
      }
    }

    renderAllViews();
    const presetsData = await api("/api/presets");
    renderPresets(presetsData.presets);
  }

  bootstrap().catch((err) => showToast(`Errore avvio UI: ${err.message}`, true));
})();
