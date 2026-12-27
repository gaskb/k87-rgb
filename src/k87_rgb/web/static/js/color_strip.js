/* Interactive Hue + Lightness color strip picker (zero dependencies) */
window.K87ColorStrip = (() => {
  function clamp(v, min, max) {
    return Math.min(max, Math.max(min, v));
  }

  function hslToHex(h, s, l) {
    const c = (1 - Math.abs(2 * l - 1)) * s;
    const x = c * (1 - Math.abs(((h / 60) % 2) - 1));
    const m = l - c / 2;
    let r = 0, g = 0, b = 0;
    if (h < 60) [r, g, b] = [c, x, 0];
    else if (h < 120) [r, g, b] = [x, c, 0];
    else if (h < 180) [r, g, b] = [0, c, x];
    else if (h < 240) [r, g, b] = [0, x, c];
    else if (h < 300) [r, g, b] = [x, 0, c];
    else [r, g, b] = [c, 0, x];
    const toHex = (n) => Math.round((n + m) * 255).toString(16).padStart(2, "0");
    return `#${toHex(r)}${toHex(g)}${toHex(b)}`.toUpperCase();
  }

  function hexToHsl(hex) {
    const clean = (hex || "#00A8FF").replace("#", "");
    if (clean.length !== 6) return { h: 200, s: 1, l: 0.5 };
    const r = parseInt(clean.slice(0, 2), 16) / 255;
    const g = parseInt(clean.slice(2, 4), 16) / 255;
    const b = parseInt(clean.slice(4, 6), 16) / 255;
    const max = Math.max(r, g, b);
    const min = Math.min(r, g, b);
    const d = max - min;
    const l = (max + min) / 2;
    if (d === 0) return { h: 0, s: 0, l };
    const s = d / (1 - Math.abs(2 * l - 1));
    let h = 0;
    if (max === r) h = ((g - b) / d + (g < b ? 6 : 0)) * 60;
    else if (max === g) h = ((b - r) / d + 2) * 60;
    else h = ((r - g) / d + 4) * 60;
    return { h, s, l };
  }

  function init({ hueEl, hueThumbEl, lightEl, lightThumbEl, initialHex, onColorChange }) {
    const initHsl = hexToHsl(initialHex);
    let hue = initHsl.s > 0.01 ? initHsl.h : 200;
    let light = initHsl.l;

    function updateVisuals(hex) {
      hueThumbEl.style.left = `${(hue / 360) * 100}%`;
      hueThumbEl.style.background = hslToHex(hue, 1, 0.5);
      lightEl.style.background = `linear-gradient(to right, #000000 0%, ${hslToHex(hue, 1, 0.5)} 50%, #ffffff 100%)`;
      lightThumbEl.style.left = `${light * 100}%`;
      lightThumbEl.style.background = hex;
    }

    function emit() {
      const hex = hslToHex(hue, 1, light);
      updateVisuals(hex);
      onColorChange(hex);
    }

    function bindStrip(el, onRatio) {
      const pick = (ev) => {
        const rect = el.getBoundingClientRect();
        const ratio = clamp((ev.clientX - rect.left) / rect.width, 0, 1);
        onRatio(ratio);
      };
      el.addEventListener("pointerdown", (ev) => {
        ev.preventDefault();
        el.setPointerCapture(ev.pointerId);
        pick(ev);
      });
      el.addEventListener("pointermove", (ev) => {
        if (ev.buttons & 1) pick(ev);
      });
    }

    bindStrip(hueEl, (ratio) => {
      hue = ratio * 360;
      if (light <= 0.02 || light >= 0.98) light = 0.5;
      emit();
    });

    bindStrip(lightEl, (ratio) => {
      light = ratio;
      emit();
    });

    function syncFromHex(hex) {
      const parsed = hexToHsl(hex);
      if (parsed.s > 0.02) hue = parsed.h;
      light = parsed.l;
      updateVisuals(hex);
    }

    syncFromHex(initialHex);
    return { syncFromHex };
  }

  return { init };
})();
