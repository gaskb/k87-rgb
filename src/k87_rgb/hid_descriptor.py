"""Read-only USB HID Report Descriptor reader and parser (HID 1.11)."""

from __future__ import annotations

import logging
from collections.abc import Callable
from dataclasses import asdict, dataclass
from typing import Any

from k87_rgb.hid_inspector import HidInspectionError, configure_hidapi_for_platform

logger = logging.getLogger(__name__)

DescriptorReaderFn = Callable[[str], bytes]

_SHORT_ITEM_SIZES = (0, 1, 2, 4)

# Main item tags (bType == 0)
_MAIN_INPUT = 0x08
_MAIN_OUTPUT = 0x09
_MAIN_FEATURE = 0x0B

# Global item tags (bType == 1)
_GLOBAL_USAGE_PAGE = 0x00
_GLOBAL_REPORT_SIZE = 0x07
_GLOBAL_REPORT_ID = 0x08
_GLOBAL_REPORT_COUNT = 0x09
_GLOBAL_PUSH = 0x0A
_GLOBAL_POP = 0x0B

# Local item tags (bType == 2)
_LOCAL_USAGE = 0x00
_LOCAL_USAGE_MIN = 0x01
_LOCAL_USAGE_MAX = 0x02


@dataclass(frozen=True, slots=True)
class HidReportSpec:
    """Summary of a single HID report (direction + Report ID) from a descriptor."""

    direction: str  # "input", "output", or "feature"
    report_id: int
    bit_length: int
    usage_page: int

    @property
    def payload_bytes(self) -> int:
        """Byte length of the report payload (excluding the optional Report ID byte)."""
        return (self.bit_length + 7) // 8

    @property
    def total_bytes(self) -> int:
        """Total transfer size including the leading Report ID byte when report_id > 0."""
        return self.payload_bytes + (1 if self.report_id > 0 else 0)

    def to_dict(self) -> dict[str, Any]:
        data = asdict(self)
        data["report_id_hex"] = f"0x{self.report_id:02X}"
        data["usage_page_hex"] = f"0x{self.usage_page:04X}"
        data["payload_bytes"] = self.payload_bytes
        data["total_bytes"] = self.total_bytes
        return data


@dataclass(frozen=True, slots=True)
class HidDescriptorSummary:
    """Parsed view of a raw HID Report Descriptor."""

    raw_bytes: bytes
    reports: tuple[HidReportSpec, ...]

    @property
    def raw_hex(self) -> str:
        return " ".join(f"{b:02X}" for b in self.raw_bytes)

    def to_dict(self) -> dict[str, Any]:
        return {
            "length": len(self.raw_bytes),
            "raw_hex": self.raw_hex,
            "reports": [r.to_dict() for r in self.reports],
        }


def parse_report_descriptor(raw: bytes) -> HidDescriptorSummary:
    """Parse raw USB HID 1.11 report descriptor bytes into structured report specs."""
    usage_page = 0
    report_size = 0
    report_count = 0
    report_id = 0
    global_stack: list[tuple[int, int, int, int]] = []

    # Key: (direction, report_id) -> [total_bits, first_seen_usage_page]
    accumulated: dict[tuple[str, int], list[int]] = {}
    order: list[tuple[str, int]] = []

    idx = 0
    length = len(raw)
    while idx < length:
        prefix = raw[idx]
        idx += 1

        if prefix == 0xFE:
            # Long item: next byte is data size, followed by long tag and payload.
            if idx + 1 >= length:
                break
            data_size = raw[idx]
            idx += 2 + data_size
            continue

        item_size = _SHORT_ITEM_SIZES[prefix & 0x03]
        item_type = (prefix >> 2) & 0x03
        item_tag = (prefix >> 4) & 0x0F

        if idx + item_size > length:
            logger.warning("Truncated HID descriptor item at offset %d.", idx - 1)
            break

        payload = raw[idx : idx + item_size]
        idx += item_size
        value = int.from_bytes(payload, "little", signed=False) if payload else 0

        if item_type == 1:  # Global
            if item_tag == _GLOBAL_USAGE_PAGE:
                usage_page = value
            elif item_tag == _GLOBAL_REPORT_SIZE:
                report_size = value
            elif item_tag == _GLOBAL_REPORT_ID:
                report_id = value
            elif item_tag == _GLOBAL_REPORT_COUNT:
                report_count = value
            elif item_tag == _GLOBAL_PUSH:
                global_stack.append((usage_page, report_size, report_count, report_id))
            elif item_tag == _GLOBAL_POP and global_stack:
                usage_page, report_size, report_count, report_id = global_stack.pop()
        elif item_type == 0:  # Main
            direction: str | None = None
            if item_tag == _MAIN_INPUT:
                direction = "input"
            elif item_tag == _MAIN_OUTPUT:
                direction = "output"
            elif item_tag == _MAIN_FEATURE:
                direction = "feature"

            if direction is not None:
                key = (direction, report_id)
                bits = report_size * report_count
                if key not in accumulated:
                    accumulated[key] = [bits, usage_page]
                    order.append(key)
                else:
                    accumulated[key][0] += bits
        elif item_type == 2:  # Local (parsed for completeness, cleared on Main)
            _ = item_tag in (_LOCAL_USAGE, _LOCAL_USAGE_MIN, _LOCAL_USAGE_MAX)

    reports = tuple(
        HidReportSpec(
            direction=direction,
            report_id=rep_id,
            bit_length=accumulated[(direction, rep_id)][0],
            usage_page=accumulated[(direction, rep_id)][1],
        )
        for direction, rep_id in order
    )
    return HidDescriptorSummary(raw_bytes=bytes(raw), reports=reports)


def _default_descriptor_reader(path: str) -> bytes:
    try:
        import hid  # type: ignore[import-untyped]
    except ImportError as exc:
        raise HidInspectionError(
            "The 'hidapi' package is not installed. Run: pip install -e ."
        ) from exc

    configure_hidapi_for_platform(hid)
    dev = hid.device()
    try:
        dev.open_path(path.encode("utf-8"))
        if not hasattr(dev, "get_report_descriptor"):
            raise HidInspectionError(
                "Installed hidapi build does not expose get_report_descriptor()."
            )
        raw = bytes(dev.get_report_descriptor())
        logger.info("Read %d-byte HID report descriptor from %s", len(raw), path)
        return raw
    except HidInspectionError:
        raise
    except Exception as exc:  # pragma: no cover - OS/device access path
        from k87_rgb.protocol import os_hid_error_hint

        hint = os_hid_error_hint(exc)
        suffix = f" {hint}" if hint else ""
        raise HidInspectionError(
            f"Unable to read HID report descriptor from {path}: {exc}.{suffix}"
        ) from exc
    finally:
        try:
            dev.close()
        except Exception:  # pragma: no cover - best-effort cleanup
            pass


def read_report_descriptor(
    path: str,
    reader: DescriptorReaderFn | None = None,
) -> HidDescriptorSummary:
    """Open an HID endpoint in read-only mode and parse its Report Descriptor."""
    read_fn = reader or _default_descriptor_reader
    raw = read_fn(path)
    return parse_report_descriptor(raw)


def format_descriptor_summary(summary: HidDescriptorSummary) -> str:
    """Format parsed report descriptor details as indented diagnostic lines."""
    lines = [f"      Descriptor ({len(summary.raw_bytes)} bytes):"]
    if not summary.reports:
        lines.append("        (no Input/Output/Feature reports parsed)")
    else:
        for rep in summary.reports:
            id_label = f"0x{rep.report_id:02X}" if rep.report_id > 0 else "none (0x00)"
            lines.append(
                f"        - {rep.direction.upper():<7} | ReportID={id_label:<11} | "
                f"Payload={rep.payload_bytes} B (Total={rep.total_bytes} B, {rep.bit_length} bits) | "
                f"UsagePage=0x{rep.usage_page:04X}"
            )
    lines.append(f"      Raw Hex : {summary.raw_hex}")
    return "\n".join(lines)
