"""EVision / Sonix 64-byte HID protocol framing and read-only probe client."""

from __future__ import annotations

import logging
import sys
from dataclasses import asdict, dataclass
from typing import Any, Protocol

from k87_rgb.devices import K87_PROFILE
from k87_rgb.hid_inspector import (
    EnumeratorFn,
    HidInspectionError,
    configure_hidapi_for_platform,
    enumerate_endpoints,
)

logger = logging.getLogger(__name__)

EVISION_REPORT_ID = 0x04
EVISION_PACKET_SIZE = 64
EVISION_HEADER_SIZE = 8
EVISION_MAX_PAYLOAD = EVISION_PACKET_SIZE - EVISION_HEADER_SIZE  # 56 bytes
EVISION_V2_MAGIC = bytes((0xAA, 0x55))

# EVision command opcodes (shared framing across V1 and V2)
CMD_BEGIN_CONFIGURE = 0x01
CMD_END_CONFIGURE = 0x02
CMD_READ_CAPABILITIES = 0x03
CMD_READ_CONFIG = 0x05
CMD_WRITE_CONFIG = 0x06
CMD_READ_CUSTOM_COLORS = 0x0A
CMD_WRITE_CUSTOM_COLORS = 0x0B
CMD_V1_SET_COLORS = 0x11
CMD_V2_SEND_DYNAMIC_COLORS = 0x12
CMD_V2_END_DYNAMIC_COLORS = 0x13

DEFAULT_READ_TIMEOUT_MS = 500
EVISION_FALLBACK_INTERFACE = 1


def os_hid_error_hint(exc: Exception | str, platform: str | None = None) -> str:
    """Return an OS-specific troubleshooting hint for HID open/access errors."""
    plat = (platform or sys.platform).lower()
    msg = str(exc).lower()
    if plat.startswith("linux"):
        if any(tok in msg for tok in ("permission", "access", "eacces", "open failed", "unable to open")):
            return "Hint: on Linux install udev permissions via 'k87-rgb udev-rules' and replug the keyboard."
        return "Hint: on Linux verify hidraw/udev permissions ('k87-rgb udev-rules') or pass --interface / --path."
    if plat == "darwin":
        return "Hint: on macOS target the vendor interface (--vendor-only) or grant Input Monitoring to your terminal."
    if plat.startswith("win"):
        return "Hint: on Windows close any competing RGB driver software that may hold the HID interface."
    return ""


class EVisionProtocolError(RuntimeError):
    """Raised when an EVision HID exchange fails or returns invalid data."""


class HidTransport(Protocol):
    """Minimal HID transport interface for dependency injection and testing."""

    def write(self, data: bytes) -> int: ...

    def read(self, max_length: int, timeout_ms: int) -> bytes: ...

    def close(self) -> None: ...


class HidapiTransport:
    """Thin wrapper around hidapi's hid.device opened by path."""

    def __init__(self, path: str) -> None:
        try:
            import hid  # type: ignore[import-untyped]
        except ImportError as exc:
            raise EVisionProtocolError(
                "The 'hidapi' package is not installed. Run: pip install -e ."
            ) from exc

        configure_hidapi_for_platform(hid)
        self._path = path
        self._dev = hid.device()
        try:
            self._dev.open_path(path.encode("utf-8"))
        except Exception as exc:  # pragma: no cover - OS/device access path
            hint = os_hid_error_hint(exc)
            suffix = f" {hint}" if hint else ""
            raise EVisionProtocolError(f"Failed to open HID path {path}: {exc}.{suffix}") from exc

    def write(self, data: bytes) -> int:
        return int(self._dev.write(data))

    def read(self, max_length: int, timeout_ms: int) -> bytes:
        return bytes(self._dev.read(max_length, timeout_ms=timeout_ms))

    def close(self) -> None:
        try:
            self._dev.close()
        except Exception:  # pragma: no cover - best-effort cleanup
            pass


def compute_checksum(packet: bytes | bytearray) -> int:
    """Compute the 16-bit additive checksum over bytes [3..63] of a 64-byte packet."""
    if len(packet) != EVISION_PACKET_SIZE:
        raise ValueError(
            f"Expected {EVISION_PACKET_SIZE}-byte packet, got {len(packet)} bytes."
        )
    return sum(packet[3:]) & 0xFFFF


def build_packet(
    cmd: int,
    offset: int = 0,
    data: bytes = b"",
    size: int | None = None,
) -> bytes:
    """Construct a 64-byte EVision HID output report with Report ID 0x04 and checksum."""
    if not (0x00 <= cmd <= 0xFF):
        raise ValueError(f"Command byte out of range (0x00-0xFF): {cmd}")
    if not (0x0000 <= offset <= 0xFFFF):
        raise ValueError(f"Offset out of 16-bit range (0x0000-0xFFFF): {offset}")

    effective_size = len(data) if size is None else size
    if not (0 <= effective_size <= EVISION_MAX_PAYLOAD):
        raise ValueError(
            f"Payload size must be 0..{EVISION_MAX_PAYLOAD} bytes, got {effective_size}."
        )
    if data and len(data) > effective_size:
        raise ValueError(
            f"Provided data ({len(data)} B) exceeds declared size ({effective_size} B)."
        )

    buf = bytearray(EVISION_PACKET_SIZE)
    buf[0] = EVISION_REPORT_ID
    buf[3] = cmd
    buf[4] = effective_size
    buf[5] = offset & 0xFF
    buf[6] = (offset >> 8) & 0xFF
    if data:
        buf[EVISION_HEADER_SIZE : EVISION_HEADER_SIZE + len(data)] = data

    chksum = compute_checksum(buf)
    buf[1] = chksum & 0xFF
    buf[2] = (chksum >> 8) & 0xFF
    return bytes(buf)


@dataclass(frozen=True, slots=True)
class EVisionResponse:
    """Parsed 64-byte response packet from the keyboard controller."""

    report_id: int
    checksum: int
    cmd: int
    size: int
    offset: int
    status: int
    payload: bytes
    raw: bytes

    @property
    def ok(self) -> bool:
        return self.report_id == EVISION_REPORT_ID and self.status == 0

    def to_dict(self) -> dict[str, Any]:
        return {
            "report_id": f"0x{self.report_id:02X}",
            "checksum": f"0x{self.checksum:04X}",
            "cmd": f"0x{self.cmd:02X}",
            "size": self.size,
            "offset": f"0x{self.offset:04X}",
            "status": self.status,
            "ok": self.ok,
            "payload_hex": " ".join(f"{b:02X}" for b in self.payload),
            "raw_hex": " ".join(f"{b:02X}" for b in self.raw),
        }


def parse_response(raw: bytes) -> EVisionResponse:
    """Parse a 64-byte EVision response packet."""
    if len(raw) != EVISION_PACKET_SIZE:
        raise EVisionProtocolError(
            f"Incomplete EVision response: expected {EVISION_PACKET_SIZE} B, got {len(raw)} B."
        )
    report_id = raw[0]
    checksum = raw[1] | (raw[2] << 8)
    cmd = raw[3]
    size = min(raw[4], EVISION_MAX_PAYLOAD)
    offset = raw[5] | (raw[6] << 8)
    status = raw[7]
    payload = raw[EVISION_HEADER_SIZE : EVISION_HEADER_SIZE + size]
    return EVisionResponse(
        report_id=report_id,
        checksum=checksum,
        cmd=cmd,
        size=size,
        offset=offset,
        status=status,
        payload=payload,
        raw=bytes(raw),
    )


@dataclass(frozen=True, slots=True)
class ProbeResult:
    """Result of a read-only EVision protocol probe."""

    endpoint_path: str
    evision_v2_detected: bool
    capabilities_response: EVisionResponse | None
    config_response: EVisionResponse | None
    map_size: int | None
    macros_size: int | None
    notes: tuple[str, ...]

    def to_dict(self) -> dict[str, Any]:
        data = asdict(self)
        data["capabilities_response"] = (
            self.capabilities_response.to_dict() if self.capabilities_response else None
        )
        data["config_response"] = (
            self.config_response.to_dict() if self.config_response else None
        )
        data["notes"] = list(self.notes)
        return data


class EVisionClient:
    """Client for communicating with an EVision vendor HID endpoint."""

    def __init__(
        self,
        transport: HidTransport,
        endpoint_path: str = "",
        timeout_ms: int = DEFAULT_READ_TIMEOUT_MS,
    ) -> None:
        self._transport = transport
        self.endpoint_path = endpoint_path
        self._timeout_ms = max(50, int(timeout_ms))

    def close(self) -> None:
        self._transport.close()

    def __enter__(self) -> EVisionClient:
        return self

    def __exit__(self, *_args: object) -> None:
        self.close()

    def query(
        self,
        cmd: int,
        offset: int = 0,
        data: bytes = b"",
        size: int | None = None,
    ) -> EVisionResponse:
        """Send a 64-byte EVision command and read the matching 0x04 response."""
        packet = build_packet(cmd=cmd, offset=offset, data=data, size=size)
        logger.info(
            "TX cmd=0x%02X offset=0x%04X size=%d chksum=0x%04X",
            cmd,
            offset,
            packet[4],
            packet[1] | (packet[2] << 8),
        )
        written = self._transport.write(packet)
        if written < 0:
            raise EVisionProtocolError(
                f"HID write failed for cmd=0x{cmd:02X} (returned {written})."
            )

        # Drain unrelated or stale input reports up to 16 attempts before timing out.
        for _ in range(16):
            raw = self._transport.read(EVISION_PACKET_SIZE, self._timeout_ms)
            if not raw:
                raise EVisionProtocolError(
                    f"Timed out ({self._timeout_ms} ms) waiting for response to cmd=0x{cmd:02X}."
                )
            if raw[0] != EVISION_REPORT_ID:
                continue
            resp = parse_response(raw)
            if resp.cmd != cmd or resp.offset != offset:
                logger.debug(
                    "Skipping stale HID reply cmd=0x%02X offset=0x%04X (expected 0x%02X/0x%04X).",
                    resp.cmd,
                    resp.offset,
                    cmd,
                    offset,
                )
                continue
            logger.info(
                "RX cmd=0x%02X offset=0x%04X size=%d status=%d payload=%s",
                resp.cmd,
                resp.offset,
                resp.size,
                resp.status,
                " ".join(f"{b:02X}" for b in resp.payload[:16]),
            )
            return resp

        raise EVisionProtocolError(
            f"Did not receive a Report ID 0x{EVISION_REPORT_ID:02X} response for cmd=0x{cmd:02X}."
        )

    def read_chunked(self, cmd: int, offset: int, size: int) -> bytes:
        """Read an arbitrary-length payload in 56-byte EVision packets."""
        if size < 0:
            raise ValueError(f"Read size must be non-negative, got {size}.")
        result = bytearray()
        remaining = size
        cursor = offset
        while remaining > 0:
            chunk_size = min(remaining, EVISION_MAX_PAYLOAD)
            resp = self.query(cmd=cmd, offset=cursor, size=chunk_size)
            if not resp.ok:
                raise EVisionProtocolError(
                    f"Read failed at cmd=0x{cmd:02X} offset=0x{cursor:04X} (status={resp.status})."
                )
            if not resp.payload:
                raise EVisionProtocolError(
                    f"Empty response payload at cmd=0x{cmd:02X} offset=0x{cursor:04X}."
                )
            result.extend(resp.payload[:remaining])
            step = min(len(resp.payload), remaining)
            cursor += step
            remaining -= step
        return bytes(result)

    def write_chunked(
        self,
        cmd: int,
        offset: int,
        data: bytes,
        chunk_size: int = EVISION_MAX_PAYLOAD,
    ) -> None:
        """Write an arbitrary-length payload in EVision packets of at most chunk_size bytes."""
        if not (1 <= chunk_size <= EVISION_MAX_PAYLOAD):
            raise ValueError(
                f"chunk_size must be 1..{EVISION_MAX_PAYLOAD}, got {chunk_size}."
            )
        cursor = offset
        pos = 0
        total = len(data)
        while pos < total:
            chunk = data[pos : pos + chunk_size]
            resp = self.query(cmd=cmd, offset=cursor, data=chunk)
            if not resp.ok:
                raise EVisionProtocolError(
                    f"Write failed at cmd=0x{cmd:02X} offset=0x{cursor:04X} (status={resp.status})."
                )
            cursor += len(chunk)
            pos += len(chunk)

    def probe_readonly(self) -> ProbeResult:
        """Perform a strictly read-only EVision probe (CMD 0x03 & CMD 0x05)."""
        notes: list[str] = []
        cap_resp: EVisionResponse | None = None
        cfg_resp: EVisionResponse | None = None
        v2_detected = False
        map_size: int | None = None
        macros_size: int | None = None

        try:
            cap_resp = self.query(CMD_READ_CAPABILITIES, offset=0, size=7)
            if cap_resp.ok and cap_resp.payload[:2] == EVISION_V2_MAGIC:
                v2_detected = True
                if len(cap_resp.payload) >= 7:
                    map_size = cap_resp.payload[5]
                    macros_size = cap_resp.payload[6] * 0x80
                notes.append("EVision V2 magic header (0xAA 0x55) confirmed.")
            elif cap_resp.ok:
                notes.append(
                    "Controller replied to CMD 0x03 without 0xAA 0x55 V2 magic."
                )
            else:
                notes.append(f"CMD 0x03 returned non-zero status={cap_resp.status}.")
        except EVisionProtocolError as exc:
            notes.append(f"CMD 0x03 (READ_CAPABILITIES) failed: {exc}")

        try:
            cfg_resp = self.query(CMD_READ_CONFIG, offset=0, size=18)
            if cfg_resp.ok:
                notes.append(
                    f"CMD 0x05 (READ_CONFIG) returned {len(cfg_resp.payload)} bytes."
                )
            else:
                notes.append(f"CMD 0x05 returned non-zero status={cfg_resp.status}.")
        except EVisionProtocolError as exc:
            notes.append(f"CMD 0x05 (READ_CONFIG) failed: {exc}")

        return ProbeResult(
            endpoint_path=self.endpoint_path,
            evision_v2_detected=v2_detected,
            capabilities_response=cap_resp,
            config_response=cfg_resp,
            map_size=map_size,
            macros_size=macros_size,
            notes=tuple(notes),
        )


def find_vendor_endpoint_path(
    vendor_id: int = K87_PROFILE.vendor_id,
    product_id: int | None = None,
    interface_number: int | None = None,
    path_override: str | None = None,
    enumerator: EnumeratorFn | None = None,
) -> str:
    """Locate the vendor HID endpoint path, auto-detecting K87 wired/wireless PIDs when omitted."""
    if path_override and path_override.strip():
        return path_override.strip()

    candidate_pids = (
        (product_id,)
        if product_id is not None
        else (K87_PROFILE.all_product_ids if vendor_id == K87_PROFILE.vendor_id else (K87_PROFILE.product_id,))
    )
    endpoints = []
    for pid in candidate_pids:
        try:
            endpoints = enumerate_endpoints(vendor_id, pid, enumerator=enumerator)
        except HidInspectionError as exc:
            raise EVisionProtocolError(str(exc)) from exc
        if endpoints:
            break

    pid_desc = "/".join(f"{p:04X}" for p in candidate_pids)
    if interface_number is not None:
        matches = [ep for ep in endpoints if ep.interface_number == interface_number]
        vendor_matches = [ep for ep in matches if ep.is_vendor_defined]
        chosen = vendor_matches[0] if vendor_matches else (matches[0] if matches else None)
        if chosen is not None:
            return chosen.path
        raise EVisionProtocolError(
            f"No HID endpoint found on interface {interface_number} for {vendor_id:04X}:{pid_desc}."
        )

    for ep in endpoints:
        if ep.is_vendor_defined:
            return ep.path

    # Linux libusb/older hidraw fallback: usage_page may be reported as 0x0000.
    if endpoints and all(ep.usage_page == 0 for ep in endpoints):
        fallback = [ep for ep in endpoints if ep.interface_number == EVISION_FALLBACK_INTERFACE]
        if fallback:
            logger.warning(
                "All HID endpoints reported usage_page=0x0000; falling back to interface %d (%s).",
                EVISION_FALLBACK_INTERFACE,
                fallback[0].path,
            )
            return fallback[0].path

    raise EVisionProtocolError(
        f"No vendor-defined HID endpoint (UsagePage >= 0xFF00) found for "
        f"{vendor_id:04X}:{pid_desc}. Try 'k87-rgb inspect' and pass --interface or --path."
    )


def format_probe_result(result: ProbeResult) -> str:
    """Format a ProbeResult as a clear human-readable diagnostic report."""
    protocol_label = "EVision V2 (confirmed 0xAA 0x55)" if result.evision_v2_detected else "Unknown / Non-V2"
    lines = [
        "EVision Read-Only Protocol Probe",
        f"  Endpoint : {result.endpoint_path}",
        f"  Protocol : {protocol_label}",
    ]
    if result.map_size is not None:
        lines.append(f"  Map Size : {result.map_size}")
    if result.macros_size is not None:
        lines.append(f"  Macros   : {result.macros_size} bytes")

    if result.capabilities_response is not None:
        cap = result.capabilities_response
        lines.append(
            f"  CMD 0x03 : status={cap.status} | size={cap.size} | "
            f"payload={' '.join(f'{b:02X}' for b in cap.payload)}"
        )
    if result.config_response is not None:
        cfg = result.config_response
        lines.append(
            f"  CMD 0x05 : status={cfg.status} | size={cfg.size} | "
            f"payload={' '.join(f'{b:02X}' for b in cfg.payload)}"
        )
    if result.notes:
        lines.append("  Notes    :")
        for note in result.notes:
            lines.append(f"    - {note}")
    return "\n".join(lines)
