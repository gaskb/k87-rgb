"""EVision V2 RGB lighting controller (RAM direct mode, hardware modes, custom per-key)."""

from __future__ import annotations

import logging
from dataclasses import dataclass
from enum import IntEnum

from k87_rgb.protocol import (
    CMD_BEGIN_CONFIGURE,
    CMD_END_CONFIGURE,
    CMD_READ_CONFIG,
    CMD_V2_END_DYNAMIC_COLORS,
    CMD_V2_SEND_DYNAMIC_COLORS,
    CMD_WRITE_CONFIG,
    CMD_WRITE_CUSTOM_COLORS,
    EVisionClient,
    EVisionProtocolError,
)

logger = logging.getLogger(__name__)

DEFAULT_MAP_SIZE = 128
LED_CHUNK_SIZE = 24  # Telink/EVision K87 accepts max 24 bytes (8 RGB LEDs) per LED packet
MAX_BRIGHTNESS = 4
MAX_SPEED = 5
MAX_COLORSET = 9

OFFSET_CURRENT_PROFILE = 0x00
OFFSET_FIRST_PROFILE = 0x01
PROFILE_STRIDE = 0x40
CUSTOM_COLORSET_STRIDE = 512

PARAM_MODE = 0x00
PARAM_BRIGHTNESS = 0x01
PARAM_SPEED = 0x02
PARAM_DIRECTION = 0x03
PARAM_RANDOM_COLOR = 0x04
PARAM_MODE_COLOR = 0x05
PARAM_COLOR_OFFSET = 0x08
PARAM_LED_MODE_COLOR = 0x11
PARAM_CURRENT_CUSTOM_MODE = 0x19
CONFIG_TOTAL_SIZE = 48
CONFIG_BLOCK_SIZE = 18


class EVisionMode(IntEnum):
    """Hardware lighting modes supported by EVision V2 controllers."""

    COLOR_WAVE_SHORT = 0x01
    COLOR_WAVE_LONG = 0x02
    COLOR_WHEEL = 0x03
    SPECTRUM_CYCLE = 0x04
    BREATHING = 0x05
    STATIC = 0x06
    REACTIVE = 0x07
    REACTIVE_RIPPLE = 0x08
    REACTIVE_LINE = 0x09
    STARLIGHT_FAST = 0x0A
    BLOOMING = 0x0B
    RAINBOW_WAVE_VERTICAL = 0x0C
    HURRICANE = 0x0D
    ACCUMULATE = 0x0E
    STARLIGHT_SLOW = 0x0F
    VISOR = 0x10
    SURMOUNT = 0x11
    RAINBOW_WAVE_CIRCLE = 0x12
    CUSTOM = 0x13  # Verified on Ziyoulang K87 (reads onboard CMD 0x0B Slot 0 flash)


@dataclass(frozen=True, slots=True)
class RGBColor:
    """Validated 8-bit sRGB color."""

    r: int
    g: int
    b: int

    def __post_init__(self) -> None:
        for channel, val in (("r", self.r), ("g", self.g), ("b", self.b)):
            if not (0 <= val <= 255):
                raise ValueError(f"RGB channel {channel!r} must be 0..255, got {val}.")

    @classmethod
    def from_hex(cls, value: str) -> RGBColor:
        """Parse '#RRGGBB' or 'RRGGBB' hex color string."""
        cleaned = value.strip()
        if cleaned.startswith("#"):
            cleaned = cleaned[1:]
        if len(cleaned) != 6:
            raise ValueError(f"Expected 6-digit hex color (e.g. #FF0088), got {value!r}.")
        try:
            r = int(cleaned[0:2], 16)
            g = int(cleaned[2:4], 16)
            b = int(cleaned[4:6], 16)
        except ValueError as exc:
            raise ValueError(f"Invalid hex color: {value!r}") from exc
        return cls(r=r, g=g, b=b)

    def to_hex(self) -> str:
        return f"#{self.r:02X}{self.g:02X}{self.b:02X}"

    def to_bytes(self) -> bytes:
        return bytes((self.r, self.g, self.b))


BLACK = RGBColor(0, 0, 0)


def _clamp(value: int, low: int, high: int, label: str) -> int:
    if value < low or value > high:
        clamped = max(low, min(high, value))
        logger.warning("%s=%d out of range [%d..%d], clamped to %d.", label, value, low, high, clamped)
        return clamped
    return value


class EVisionRGBController:
    """High-level EVision V2 RGB controller supporting RAM-direct and persistent modes."""

    def __init__(self, client: EVisionClient, map_size: int | None = None) -> None:
        self._client = client
        self._map_size = map_size

    def resolve_map_size(self) -> int:
        """Return cached map_size or query capabilities (CMD 0x03) once."""
        if self._map_size is not None:
            return self._map_size
        probe = self._client.probe_readonly()
        if probe.map_size is not None and 1 <= probe.map_size <= 255:
            self._map_size = probe.map_size
        else:
            logger.warning(
                "Could not determine map_size from capabilities; falling back to %d.",
                DEFAULT_MAP_SIZE,
            )
            self._map_size = DEFAULT_MAP_SIZE
        return self._map_size

    def build_matrix_buffer(
        self,
        led_colors: dict[int, RGBColor],
        background: RGBColor = BLACK,
        map_size: int | None = None,
    ) -> bytes:
        """Build a 3 * map_size RGB byte buffer for EVision V2 matrix uploads."""
        slots = map_size if map_size is not None else self.resolve_map_size()
        buf = bytearray(background.to_bytes() * slots)
        for index, color in led_colors.items():
            if not (0 <= index < slots):
                raise ValueError(f"LED index {index} out of range 0..{slots - 1}.")
            offset = index * 3
            buf[offset : offset + 3] = color.to_bytes()
        return bytes(buf)

    def set_direct_all(self, color: RGBColor) -> int:
        """Set all LED slots to one color in RAM (CMD 0x12, 24-byte chunks, zero flash writes)."""
        slots = self.resolve_map_size()
        payload = color.to_bytes() * slots
        self._client.write_chunked(
            CMD_V2_SEND_DYNAMIC_COLORS, offset=0, data=payload, chunk_size=LED_CHUNK_SIZE
        )
        logger.info("Applied direct RAM color %s to %d LED slots.", color.to_hex(), slots)
        return slots

    def set_direct_leds(
        self,
        led_colors: dict[int, RGBColor],
        background: RGBColor = BLACK,
    ) -> int:
        """Upload a full per-key RGB frame in RAM (CMD 0x12, 24-byte chunks, zero flash writes)."""
        slots = self.resolve_map_size()
        payload = self.build_matrix_buffer(led_colors, background=background, map_size=slots)
        self._client.write_chunked(
            CMD_V2_SEND_DYNAMIC_COLORS, offset=0, data=payload, chunk_size=LED_CHUNK_SIZE
        )
        logger.info(
            "Applied direct RAM frame (%d custom LEDs, bg=%s) across %d slots.",
            len(led_colors),
            background.to_hex(),
            slots,
        )
        return slots

    def set_direct_single(self, led_index: int, color: RGBColor) -> None:
        """Update a single LED slot in RAM (CMD 0x12 at offset = led_index * 3)."""
        slots = self.resolve_map_size()
        if not (0 <= led_index < slots):
            raise ValueError(f"LED index {led_index} out of range 0..{slots - 1}.")
        self._client.write_chunked(
            CMD_V2_SEND_DYNAMIC_COLORS,
            offset=led_index * 3,
            data=color.to_bytes(),
        )
        logger.info("Set direct RAM LED #%d to %s.", led_index, color.to_hex())

    def end_direct(self) -> None:
        """Exit RAM direct mode (CMD 0x13) and restore onboard hardware lighting."""
        resp = self._client.query(CMD_V2_END_DYNAMIC_COLORS)
        if not resp.ok:
            raise EVisionProtocolError(
                f"CMD 0x13 (END_DYNAMIC_COLORS) returned status={resp.status}."
            )
        logger.info("Exited direct RAM RGB mode; onboard lighting restored.")

    def set_hardware_mode(
        self,
        mode: EVisionMode,
        color: RGBColor = RGBColor(255, 255, 255),
        brightness: int = MAX_BRIGHTNESS,
        speed: int = 2,
        direction: int = 0,
        random_colors: bool = False,
        custom_colorset: int = 0,
    ) -> None:
        """Persist a hardware lighting mode via 48-byte read-modify-write at offset 0."""
        brightness = _clamp(brightness, 0, MAX_BRIGHTNESS, "brightness")
        speed = _clamp(speed, 0, MAX_SPEED, "speed")
        custom_colorset = _clamp(custom_colorset, 0, MAX_COLORSET, "custom_colorset")

        self._client.query(CMD_BEGIN_CONFIGURE)
        try:
            cfg_raw = self._client.read_chunked(CMD_READ_CONFIG, 0, CONFIG_TOTAL_SIZE)
            buf = bytearray(cfg_raw.ljust(CONFIG_TOTAL_SIZE, b"\x00")[:CONFIG_TOTAL_SIZE])

            current_profile = buf[OFFSET_CURRENT_PROFILE]
            if current_profile > 2:
                current_profile = 0
                buf[OFFSET_CURRENT_PROFILE] = 0

            base = current_profile * PROFILE_STRIDE + OFFSET_FIRST_PROFILE
            if base + PARAM_MODE_COLOR + 3 > len(buf):
                base = OFFSET_FIRST_PROFILE
                buf[OFFSET_CURRENT_PROFILE] = 0

            buf[base + PARAM_MODE] = int(mode)
            buf[base + PARAM_BRIGHTNESS] = brightness
            buf[base + PARAM_SPEED] = speed
            buf[base + PARAM_DIRECTION] = direction & 0xFF
            buf[base + PARAM_RANDOM_COLOR] = 0xFF if random_colors else 0x00
            buf[base + PARAM_MODE_COLOR : base + PARAM_MODE_COLOR + 3] = color.to_bytes()
            buf[base + PARAM_COLOR_OFFSET] = 0x00
            if mode == EVisionMode.CUSTOM and (base + PARAM_CURRENT_CUSTOM_MODE) < len(buf):
                buf[base + PARAM_CURRENT_CUSTOM_MODE] = custom_colorset

            self._client.write_chunked(CMD_WRITE_CONFIG, 0, bytes(buf))
        finally:
            self._client.query(CMD_END_CONFIGURE)

    def set_custom_colors(
        self,
        led_colors: dict[int, RGBColor],
        colorset: int = 0,
        background: RGBColor = BLACK,
        activate: bool = True,
        brightness: int = MAX_BRIGHTNESS,
    ) -> int:
        """Persist per-key RGB colors to an onboard custom colorset (CMD 0x0B)."""
        colorset = _clamp(colorset, 0, MAX_COLORSET, "colorset")
        slots = self.resolve_map_size()
        payload = self.build_matrix_buffer(led_colors, background=background, map_size=slots)

        self._client.query(CMD_BEGIN_CONFIGURE)
        try:
            self._client.write_chunked(
                CMD_WRITE_CUSTOM_COLORS,
                offset=CUSTOM_COLORSET_STRIDE * colorset,
                data=payload,
                chunk_size=LED_CHUNK_SIZE,
            )
        finally:
            self._client.query(CMD_END_CONFIGURE)

        if activate:
            self.set_hardware_mode(
                EVisionMode.CUSTOM,
                brightness=brightness,
                custom_colorset=colorset,
            )
        return slots
