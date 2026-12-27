"""Read-only cross-platform HID enumeration and diagnostic formatting."""

from __future__ import annotations

import ctypes
import logging
import sys
from collections.abc import Callable
from typing import Any

from k87_rgb.devices import HidEndpointInfo

logger = logging.getLogger(__name__)

EnumeratorFn = Callable[[int, int], list[dict[str, Any]]]


def configure_hidapi_for_platform(hid_module: Any) -> None:
    """Disable macOS exclusive HID seizing so shared keyboard/vendor interfaces can open."""
    if sys.platform != "darwin":
        return
    try:
        lib_path = getattr(hid_module, "__file__", None)
        if not lib_path:
            return
        lib = ctypes.CDLL(lib_path)
        fn = getattr(lib, "hid_darwin_set_open_exclusive", None)
        if fn is not None:
            fn.argtypes = [ctypes.c_int]
            fn(0)
    except Exception as exc:  # pragma: no cover - platform-specific best effort
        logger.debug("Could not call hid_darwin_set_open_exclusive(0): %s", exc)


class HidInspectionError(RuntimeError):
    """Raised when the HID backend cannot enumerate devices."""


def _decode_path(raw_path: bytes | str | None) -> str:
    if raw_path is None:
        return ""
    if isinstance(raw_path, bytes):
        return raw_path.decode("utf-8", errors="replace")
    return str(raw_path)


def _normalize_device_dict(entry: dict[str, Any]) -> HidEndpointInfo:
    return HidEndpointInfo(
        vendor_id=int(entry.get("vendor_id", 0)),
        product_id=int(entry.get("product_id", 0)),
        interface_number=int(entry.get("interface_number", -1)),
        usage_page=int(entry.get("usage_page", 0)),
        usage=int(entry.get("usage", 0)),
        path=_decode_path(entry.get("path")),
        manufacturer=str(entry.get("manufacturer_string") or ""),
        product=str(entry.get("product_string") or ""),
        serial_number=str(entry.get("serial_number") or ""),
        release_number=int(entry.get("release_number", 0)),
    )


def _default_enumerator(vendor_id: int, product_id: int) -> list[dict[str, Any]]:
    try:
        import hid  # type: ignore[import-untyped]
    except ImportError as exc:
        raise HidInspectionError(
            "The 'hidapi' package is not installed. Run: pip install -e ."
        ) from exc

    try:
        return list(hid.enumerate(vendor_id, product_id))
    except Exception as exc:  # pragma: no cover - OS/driver error path
        raise HidInspectionError(
            f"Failed to enumerate HID devices for {vendor_id:04X}:{product_id:04X}: {exc}"
        ) from exc


def enumerate_endpoints(
    vendor_id: int,
    product_id: int,
    enumerator: EnumeratorFn | None = None,
) -> list[HidEndpointInfo]:
    """Return all HID endpoints for the given VID/PID in read-only mode."""
    enum_fn = enumerator or _default_enumerator
    raw_entries = enum_fn(vendor_id, product_id)
    endpoints = [_normalize_device_dict(entry) for entry in raw_entries]
    endpoints.sort(key=lambda ep: (ep.interface_number, ep.usage_page, ep.usage, ep.path))
    logger.info(
        "Enumerated %d HID endpoint(s) for %04X:%04X (%d vendor-defined).",
        len(endpoints),
        vendor_id,
        product_id,
        sum(1 for ep in endpoints if ep.is_vendor_defined),
    )
    return endpoints


def format_inspection_report(
    endpoints: list[HidEndpointInfo],
    vendor_id: int,
    product_id: int,
) -> str:
    """Format a human-readable diagnostic table of enumerated HID endpoints."""
    header = f"HID Read-Only Inspection — VID 0x{vendor_id:04X} / PID 0x{product_id:04X}"
    if not endpoints:
        return (
            f"{header}\n"
            "No matching HID interfaces found. Verify the keyboard is connected "
            "via USB-C (or 2.4 GHz dongle) and powered on."
        )

    vendor_count = sum(1 for ep in endpoints if ep.is_vendor_defined)
    lines = [
        header,
        f"Found {len(endpoints)} HID endpoint(s) ({vendor_count} vendor-defined):",
        "",
    ]
    for idx, ep in enumerate(endpoints, start=1):
        tag = "[VENDOR]" if ep.is_vendor_defined else "[STD]   "
        lines.append(
            f"  #{idx} {tag} IF={ep.interface_number} | "
            f"UsagePage=0x{ep.usage_page:04X} | Usage=0x{ep.usage:04X} | "
            f"Rel=0x{ep.release_number:04X}"
        )
        if ep.manufacturer or ep.product:
            lines.append(f"      Product : {ep.manufacturer} / {ep.product}".strip())
        if ep.serial_number:
            lines.append(f"      Serial  : {ep.serial_number}")
        lines.append(f"      Path    : {ep.path}")
    return "\n".join(lines)
