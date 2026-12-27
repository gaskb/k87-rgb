"""Hardware profiles and HID endpoint domain models."""

from __future__ import annotations

from dataclasses import asdict, dataclass
from typing import Any

VENDOR_USAGE_PAGE_MIN = 0xFF00


@dataclass(frozen=True, slots=True)
class DeviceProfile:
    """Static metadata describing a supported keyboard model."""

    name: str
    vendor_id: int
    product_id: int
    controller: str
    key_count: int
    product_ids: tuple[int, ...] = ()

    @property
    def all_product_ids(self) -> tuple[int, ...]:
        return self.product_ids or (self.product_id,)


K87_WIRELESS_PID = 0x50C3
K87_WIRED_PID = 0x50C2

K87_PROFILE = DeviceProfile(
    name="Ziyoulang K87 RGB Tri-Mode",
    vendor_id=0x320F,
    product_id=K87_WIRELESS_PID,
    controller="EVision / Sonix",
    key_count=87,
    product_ids=(K87_WIRELESS_PID, K87_WIRED_PID),
)


@dataclass(frozen=True, slots=True)
class HidEndpointInfo:
    """Normalized, read-only metadata for a single HID interface endpoint."""

    vendor_id: int
    product_id: int
    interface_number: int
    usage_page: int
    usage: int
    path: str
    manufacturer: str
    product: str
    serial_number: str
    release_number: int

    @property
    def is_vendor_defined(self) -> bool:
        """Return True when the HID usage page is in the vendor-defined range."""
        return self.usage_page >= VENDOR_USAGE_PAGE_MIN

    def to_dict(self) -> dict[str, Any]:
        """Serialize endpoint info with both numeric and hex representations."""
        raw = asdict(self)
        raw["vendor_id_hex"] = f"0x{self.vendor_id:04X}"
        raw["product_id_hex"] = f"0x{self.product_id:04X}"
        raw["usage_page_hex"] = f"0x{self.usage_page:04X}"
        raw["usage_hex"] = f"0x{self.usage:04X}"
        raw["is_vendor_defined"] = self.is_vendor_defined
        return raw


def parse_hex_id(value: str, label: str = "ID") -> int:
    """Validate and parse a 16-bit USB hex identifier (e.g. '320F' or '0x320F')."""
    cleaned = value.strip()
    if cleaned.lower().startswith("0x"):
        cleaned = cleaned[2:]
    if not cleaned:
        raise ValueError(f"{label} cannot be empty.")
    try:
        parsed = int(cleaned, 16)
    except ValueError as exc:
        raise ValueError(f"Invalid hexadecimal {label}: {value!r}") from exc
    if not (0x0000 <= parsed <= 0xFFFF):
        raise ValueError(f"{label} out of 16-bit range (0x0000-0xFFFF): {value!r}")
    return parsed


def format_udev_rules(
    vendor_id: int = K87_PROFILE.vendor_id,
    product_id: int | None = None,
) -> str:
    """Return Linux udev rules granting non-root HID access to the target VID/PID(s)."""
    vid = f"{vendor_id:04x}"
    pids = (
        (product_id,)
        if product_id is not None
        else (K87_PROFILE.all_product_ids if vendor_id == K87_PROFILE.vendor_id else (K87_PROFILE.product_id,))
    )
    pid_labels = "/".join(f"{p:04X}" for p in pids)
    lines = [f"# Ziyoulang K87 RGB Tri-Mode (EVision / Sonix {vid.upper()}:{pid_labels})"]
    for pid_val in pids:
        pid = f"{pid_val:04x}"
        lines.append(
            f'KERNEL=="hidraw*", SUBSYSTEM=="hidraw", ATTRS{{idVendor}}=="{vid}", '
            f'ATTRS{{idProduct}}=="{pid}", MODE="0660", TAG+="uaccess"'
        )
        lines.append(
            f'SUBSYSTEM=="usb", ATTRS{{idVendor}}=="{vid}", '
            f'ATTRS{{idProduct}}=="{pid}", MODE="0660", TAG+="uaccess"'
        )
    return "\n".join(lines) + "\n"
