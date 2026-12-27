"""Thread-safe keyboard RGB service with EVision V2 direct-mode keep-alive and local storage."""

from __future__ import annotations

import json
import logging
import threading
from collections.abc import Callable
from pathlib import Path
from typing import Any

from k87_rgb import __version__
from k87_rgb.devices import K87_PROFILE
from k87_rgb.layout import K87_TKL_LAYOUT
from k87_rgb.protocol import (
    EVisionClient,
    EVisionProtocolError,
    HidTransport,
    HidapiTransport,
    find_vendor_endpoint_path,
)
from k87_rgb.rgb_controller import (
    BLACK,
    DEFAULT_MAP_SIZE,
    EVisionMode,
    EVisionRGBController,
    MAX_BRIGHTNESS,
    RGBColor,
)

logger = logging.getLogger(__name__)

KEEPALIVE_INTERVAL_SEC = 0.25  # Refresh full 24-byte-chunked frame before ~500ms watchdog


class KeyboardService:
    """Manages live HID access, RAM keep-alive, keymap overrides, and presets."""

    def __init__(
        self,
        vendor_id: int = K87_PROFILE.vendor_id,
        product_id: int | None = None,
        config_dir: Path | None = None,
        transport_factory: Callable[[str], HidTransport] | None = None,
        endpoint_resolver: Callable[[int, int | None], str] | None = None,
        keepalive_interval: float = KEEPALIVE_INTERVAL_SEC,
    ) -> None:
        self._vid = vendor_id
        self._pid = product_id
        self._config_dir = config_dir or (Path.home() / ".k87-rgb")
        self._transport_factory = transport_factory or HidapiTransport
        self._endpoint_resolver = endpoint_resolver or find_vendor_endpoint_path
        self._keepalive_interval = keepalive_interval

        self._lock = threading.RLock()
        self._client: EVisionClient | None = None
        self._controller: EVisionRGBController | None = None
        self._map_size: int = DEFAULT_MAP_SIZE
        self._direct_active = False
        self._direct_frame_colors: dict[int, RGBColor] = {}
        self._direct_frame_bg: RGBColor = BLACK
        self._stop_event = threading.Event()
        self._keepalive_thread: threading.Thread | None = None

    @property
    def presets_path(self) -> Path:
        return self._config_dir / "presets.json"

    @property
    def keymap_path(self) -> Path:
        return self._config_dir / "keymap.json"

    @property
    def state_path(self) -> Path:
        return self._config_dir / "state.json"

    def _ensure_connected(self) -> tuple[EVisionClient, EVisionRGBController]:
        if self._client is not None and self._controller is not None:
            return self._client, self._controller
        path = self._endpoint_resolver(self._vid, self._pid)
        client = EVisionClient(self._transport_factory(path), endpoint_path=path)
        controller = EVisionRGBController(client)
        self._map_size = controller.resolve_map_size()
        self._client = client
        self._controller = controller
        return client, controller

    def _disconnect_locked(self) -> None:
        self._direct_active = False
        if self._client is not None:
            self._client.close()
        self._client = None
        self._controller = None

    def _ensure_keepalive_started(self) -> None:
        if self._keepalive_thread is not None and self._keepalive_thread.is_alive():
            return
        self._stop_event.clear()
        self._keepalive_thread = threading.Thread(
            target=self._keepalive_loop,
            name="k87-direct-keepalive",
            daemon=True,
        )
        self._keepalive_thread.start()

    def _keepalive_loop(self) -> None:
        while not self._stop_event.wait(self._keepalive_interval):
            with self._lock:
                if not self._direct_active or self._controller is None:
                    continue
                try:
                    self._controller.set_direct_leds(
                        self._direct_frame_colors,
                        background=self._direct_frame_bg,
                    )
                except EVisionProtocolError as exc:
                    logger.warning("Direct RGB refresh failed: %s", exc)
                    self._disconnect_locked()

    def shutdown(self) -> None:
        """Stop keep-alive thread and close HID handle cleanly."""
        self._stop_event.set()
        if self._keepalive_thread is not None and self._keepalive_thread.is_alive():
            self._keepalive_thread.join(timeout=2.0)
        with self._lock:
            self._disconnect_locked()

    def _pid_label(self) -> str:
        if self._pid is not None:
            return f"0x{self._pid:04X}"
        return "/".join(f"0x{p:04X}" for p in K87_PROFILE.all_product_ids)

    def get_status(self) -> dict[str, Any]:
        """Return live device connectivity, protocol info, and versions."""
        with self._lock:
            try:
                client, _ctrl = self._ensure_connected()
                probe = client.probe_readonly()
                return {
                    "connected": True,
                    "device_name": K87_PROFILE.name,
                    "vendor_id": f"0x{self._vid:04X}",
                    "product_id": self._pid_label(),
                    "endpoint_path": client.endpoint_path,
                    "evision_v2": probe.evision_v2_detected,
                    "map_size": probe.map_size or self._map_size,
                    "direct_active": self._direct_active,
                    "ui_version": __version__,
                    "api_version": __version__,
                }
            except EVisionProtocolError as exc:
                self._disconnect_locked()
                return {
                    "connected": False,
                    "error": str(exc),
                    "device_name": K87_PROFILE.name,
                    "vendor_id": f"0x{self._vid:04X}",
                    "product_id": self._pid_label(),
                    "direct_active": False,
                    "ui_version": __version__,
                    "api_version": __version__,
                }

    def get_layout(self) -> list[dict[str, Any]]:
        """Return the 87-key TKL layout with any user LED index overrides applied."""
        overrides = self._load_json(self.keymap_path, default={})
        items: list[dict[str, Any]] = []
        for key in K87_TKL_LAYOUT:
            entry = key.to_dict()
            if key.key_id in overrides:
                entry["led_index"] = int(overrides[key.key_id])
            items.append(entry)
        return items

    def update_keymap_override(self, key_id: str, led_index: int) -> dict[str, int]:
        """Persist a custom key_id -> led_index mapping locally."""
        valid_ids = {k.key_id for k in K87_TKL_LAYOUT}
        if key_id not in valid_ids:
            raise ValueError(f"Unknown key_id: {key_id!r}")
        if not (0 <= led_index < self._map_size):
            raise ValueError(f"led_index must be 0..{self._map_size - 1}, got {led_index}")
        overrides = self._load_json(self.keymap_path, default={})
        overrides[key_id] = led_index
        self._save_json(self.keymap_path, overrides)
        return overrides

    def apply_direct_frame(
        self,
        led_colors: dict[int, str],
        background_hex: str = "#000000",
        persist_state: bool = True,
    ) -> int:
        """Send a full 24-byte-chunked per-key frame in RAM (CMD 0x12) with 250ms refresh."""
        bg = RGBColor.from_hex(background_hex)
        parsed = {int(idx): RGBColor.from_hex(hx) for idx, hx in led_colors.items()}
        with self._lock:
            try:
                _client, ctrl = self._ensure_connected()
                slots = ctrl.set_direct_leds(parsed, background=bg)
            except EVisionProtocolError:
                self._disconnect_locked()
                raise
            self._direct_frame_colors = parsed
            self._direct_frame_bg = bg
            self._direct_active = True
            self._ensure_keepalive_started()
            if persist_state:
                self._save_json(
                    self.state_path,
                    {
                        "mode": "direct",
                        "background": bg.to_hex(),
                        "led_colors": {str(k): v.to_hex() for k, v in parsed.items()},
                    },
                )
            return slots

    def get_saved_state(self) -> dict[str, Any]:
        """Return the last saved per-key state (if any)."""
        return self._load_json(self.state_path, default={})

    def restore_saved_state(self) -> bool:
        """Restore the last saved per-key direct RGB frame on startup."""
        saved = self.get_saved_state()
        if saved.get("mode") != "direct":
            return False
        raw_colors = saved.get("led_colors")
        if not isinstance(raw_colors, dict) or not raw_colors:
            return False
        bg = str(saved.get("background") or "#000000")
        try:
            self.apply_direct_frame(
                {int(k): str(v) for k, v in raw_colors.items()},
                background_hex=bg,
                persist_state=False,
            )
            logger.info("Restored saved per-key RGB state (%d LEDs).", len(raw_colors))
            return True
        except (ValueError, EVisionProtocolError) as exc:
            logger.warning("Could not restore saved RGB state on startup: %s", exc)
            return False

    def test_single_index(self, led_index: int, color_hex: str = "#FF3366") -> int:
        """Highlight a single LED index (0..127) in RAM with all others off."""
        return self.apply_direct_frame(
            {led_index: color_hex},
            background_hex="#000000",
            persist_state=False,
        )

    def save_custom_colors(
        self,
        led_colors: dict[int, str],
        colorset: int = 0,
        background_hex: str = "#000000",
        brightness: int = MAX_BRIGHTNESS,
    ) -> int:
        """Persist per-key RGB colors into onboard keyboard memory (CMD 0x0B + Custom mode)."""
        bg = RGBColor.from_hex(background_hex)
        parsed = {int(idx): RGBColor.from_hex(hx) for idx, hx in led_colors.items()}
        with self._lock:
            try:
                _client, ctrl = self._ensure_connected()
                if self._direct_active:
                    try:
                        ctrl.end_direct()
                    except EVisionProtocolError:
                        pass
                    self._direct_active = False
                slots = ctrl.set_custom_colors(
                    parsed,
                    colorset=colorset,
                    background=bg,
                    activate=True,
                    brightness=brightness,
                )
            except EVisionProtocolError:
                self._disconnect_locked()
                raise
            self._save_json(self.state_path, {"mode": "hardware"})
            return slots

    def apply_hardware_mode(
        self,
        mode_value: int,
        color_hex: str = "#00A8FF",
        brightness: int = MAX_BRIGHTNESS,
        speed: int = 2,
        direction: int = 0,
        random_colors: bool = False,
    ) -> None:
        """Persist a built-in hardware lighting effect (CMD 0x06)."""
        mode = EVisionMode(mode_value)
        color = RGBColor.from_hex(color_hex)
        with self._lock:
            try:
                _client, ctrl = self._ensure_connected()
                if self._direct_active:
                    try:
                        ctrl.end_direct()
                    except EVisionProtocolError:
                        pass
                    self._direct_active = False
                ctrl.set_hardware_mode(
                    mode=mode,
                    color=color,
                    brightness=brightness,
                    speed=speed,
                    direction=direction,
                    random_colors=random_colors,
                )
            except EVisionProtocolError:
                self._disconnect_locked()
                raise
            self._save_json(self.state_path, {"mode": "hardware"})

    def reset_direct(self) -> None:
        """Exit RAM direct mode (CMD 0x13), stop keep-alive, and clear saved direct state."""
        with self._lock:
            self._direct_active = False
            self._save_json(self.state_path, {"mode": "hardware"})
            try:
                _client, ctrl = self._ensure_connected()
                ctrl.end_direct()
            except EVisionProtocolError:
                self._disconnect_locked()
                raise

    def list_presets(self) -> dict[str, dict[str, str]]:
        return self._load_json(self.presets_path, default={})

    def save_preset(self, name: str, colors: dict[str, str]) -> dict[str, dict[str, str]]:
        clean = name.strip()
        if not clean:
            raise ValueError("Preset name cannot be empty.")
        validated = {str(k): RGBColor.from_hex(v).to_hex() for k, v in colors.items()}
        presets = self.list_presets()
        presets[clean] = validated
        self._save_json(self.presets_path, presets)
        return presets

    def delete_preset(self, name: str) -> dict[str, dict[str, str]]:
        presets = self.list_presets()
        presets.pop(name, None)
        self._save_json(self.presets_path, presets)
        return presets

    @staticmethod
    def _load_json(path: Path, default: Any) -> Any:
        if not path.exists():
            return default
        try:
            return json.loads(path.read_text(encoding="utf-8"))
        except Exception as exc:
            logger.warning("Failed reading %s (%s); using default.", path, exc)
            return default

    @staticmethod
    def _save_json(path: Path, payload: Any) -> None:
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(json.dumps(payload, indent=2), encoding="utf-8")
