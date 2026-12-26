/* Interactive 87-key TKL renderer & 128-LED matrix mapper */
window.K87KeyboardUI = (() => {
  const UNIT_PX = 54;
  const GAP_PX = 5;
  const PAD_X = 16;
  const PAD_Y = 16;

  let isPointerDown = false;
  window.addEventListener("pointerup", () => { isPointerDown = false; });

  function renderKeyboard(container, keys, colorsByLed, getActiveColor, onPaint) {
    container.innerHTML = "";
    for (const key of keys) {
      const el = document.createElement("div");
      el.className = "keycap";
      el.dataset.keyId = key.key_id;
      el.dataset.ledIndex = String(key.led_index);
      el.dataset.group = key.group;

      const left = PAD_X + key.x * UNIT_PX;
      const top = PAD_Y + key.row * UNIT_PX + (key.row > 0 ? 10 : 0);
      const width = key.width * UNIT_PX - GAP_PX;
      const height = UNIT_PX - GAP_PX;

      el.style.left = `${left}px`;
      el.style.top = `${top}px`;
      el.style.width = `${width}px`;
      el.style.height = `${height}px`;

      const lblSpan = document.createElement("span");
      lblSpan.textContent = key.label;
      const idxSpan = document.createElement("span");
      idxSpan.className = "key-idx";
      idxSpan.textContent = `#${key.led_index}`;
      el.append(lblSpan, idxSpan);
      applyKeyVisual(el, colorsByLed[key.led_index] || "#000000");

      const paintThis = () => {
        const hex = getActiveColor();
        colorsByLed[key.led_index] = hex;
        applyKeyVisual(el, hex);
        onPaint(key.led_index, hex);
      };

      el.addEventListener("pointerdown", (ev) => {
        ev.preventDefault();
        isPointerDown = true;
        paintThis();
      });
      el.addEventListener("pointerenter", () => {
        if (isPointerDown) paintThis();
      });

      container.appendChild(el);
    }
  }

  function applyKeyVisual(el, hex) {
    const isOff = !hex || hex.toUpperCase() === "#000000";
    el.style.setProperty("--key-rgb", isOff ? "#3a4052" : hex);
    el.style.setProperty("--key-glow", isOff ? "transparent" : hex);
  }

  function refreshAllKeyVisuals(container, colorsByLed) {
    for (const el of container.querySelectorAll(".keycap")) {
      const idx = Number(el.dataset.ledIndex);
      applyKeyVisual(el, colorsByLed[idx] || "#000000");
    }
  }

  function renderMatrix(container, keys, mapSize, activeTestIndex, onTestIndex) {
    const byLed = new Map();
    for (const k of keys) byLed.set(k.led_index, k.label);

    container.innerHTML = "";
    for (let idx = 0; idx < mapSize; idx++) {
      const btn = document.createElement("button");
      btn.type = "button";
      btn.className = "matrix-cell";
      const label = byLed.get(idx);
      if (label) btn.classList.add("mapped");
      if (idx === activeTestIndex) btn.classList.add("testing");
      const idxSpan = document.createElement("span");
      idxSpan.textContent = String(idx);
      const lblSmall = document.createElement("small");
      lblSmall.textContent = label || "—";
      btn.append(idxSpan, lblSmall);
      btn.addEventListener("click", () => onTestIndex(idx));
      container.appendChild(btn);
    }
  }

  return { renderKeyboard, refreshAllKeyVisuals, renderMatrix };
})();
