"""Unit tests for the EVision 64-byte HID protocol layer."""

from __future__ import annotations

import json

import pytest

from k87_rgb.cli import main
from k87_rgb.protocol import (
    CMD_BEGIN_CONFIGURE,
    CMD_READ_CAPABILITIES,
    CMD_READ_CONFIG,
    EVISION_PACKET_SIZE,
    EVISION_REPORT_ID,
    EVisionClient,
    EVisionProtocolError,
    build_packet,
    compute_checksum,
    find_vendor_endpoint_path,
    os_hid_error_hint,
    parse_response,
)


class _FakeTransport:
    """In-memory HidTransport stub for deterministic protocol unit tests."""

    def __init__(self, responses: list[bytes]) -> None:
        self.written: list[bytes] = []
        self._responses = list(responses)
        self.closed = False

    def write(self, data: bytes) -> int:
        self.written.append(bytes(data))
        return len(data)

    def read(self, max_length: int, timeout_ms: int) -> bytes:
        if not self._responses:
            return b""
        return self._responses.pop(0)[:max_length]

    def close(self) -> None:
        self.closed = True


def test_build_packet_begin_configure_matches_evision_spec() -> None:
    pkt = build_packet(CMD_BEGIN_CONFIGURE)
    assert len(pkt) == EVISION_PACKET_SIZE
    assert pkt[0] == EVISION_REPORT_ID
    assert pkt[1] == 0x01
    assert pkt[2] == 0x00
    assert pkt[3] == CMD_BEGIN_CONFIGURE
    assert compute_checksum(pkt) == 0x0001


def test_build_packet_checksum_and_offset_encoding() -> None:
    pkt = build_packet(CMD_READ_CAPABILITIES, offset=0x0102, size=7)
    assert pkt[3] == CMD_READ_CAPABILITIES
    assert pkt[4] == 7
    assert pkt[5] == 0x02
    assert pkt[6] == 0x01
    expected_sum = CMD_READ_CAPABILITIES + 7 + 0x02 + 0x01
    assert (pkt[1] | (pkt[2] << 8)) == expected_sum


def test_build_packet_rejects_oversized_payload() -> None:
    with pytest.raises(ValueError, match="0..56"):
        build_packet(CMD_READ_CONFIG, size=57)


def test_parse_response_validates_length() -> None:
    with pytest.raises(EVisionProtocolError, match="Incomplete EVision response"):
        parse_response(b"\x04\x00")


def test_probe_readonly_detects_evision_v2_magic() -> None:
    cap_reply = build_packet(
        CMD_READ_CAPABILITIES,
        offset=0,
        data=bytes((0xAA, 0x55, 0x01, 0x02, 0x03, 0x7E, 0x04)),
    )
    cfg_reply = build_packet(
        CMD_READ_CONFIG,
        offset=0,
        data=bytes(range(18)),
    )
    transport = _FakeTransport([cap_reply, cfg_reply])
    with EVisionClient(transport, endpoint_path="\\\\?\\HID#mock") as client:
        result = client.probe_readonly()

    assert transport.closed is True
    assert result.evision_v2_detected is True
    assert result.map_size == 0x7E
    assert result.macros_size == 0x04 * 0x80
    assert len(transport.written) == 2
    assert transport.written[0][3] == CMD_READ_CAPABILITIES
    assert transport.written[1][3] == CMD_READ_CONFIG


def test_probe_readonly_handles_timeout_gracefully() -> None:
    transport = _FakeTransport([])
    with EVisionClient(transport, endpoint_path="\\\\?\\HID#mock") as client:
        result = client.probe_readonly()

    assert result.evision_v2_detected is False
    assert result.capabilities_response is None
    assert result.config_response is None
    assert any("Timed out" in note for note in result.notes)


def test_query_skips_stale_mismatched_cmd_or_offset_replies() -> None:
    stale_dynamic = build_packet(0x12, offset=24, data=b"\x00\xa8\xff" * 8)
    expected_cfg = build_packet(CMD_READ_CONFIG, offset=0, data=bytes((0x00, 0x06, 0x04)))
    transport = _FakeTransport([stale_dynamic, expected_cfg])
    with EVisionClient(transport) as client:
        resp = client.query(CMD_READ_CONFIG, offset=0, size=3)

    assert resp.cmd == CMD_READ_CONFIG
    assert resp.offset == 0
    assert resp.payload[:3] == b"\x00\x06\x04"


def test_cli_probe_json_output(capsys: pytest.CaptureFixture[str]) -> None:
    cap_reply = build_packet(
        CMD_READ_CAPABILITIES,
        offset=0,
        data=bytes((0xAA, 0x55, 0x00, 0x00, 0x00, 0x57, 0x02)),
    )
    cfg_reply = build_packet(CMD_READ_CONFIG, offset=0, data=bytes([0x06] * 18))

    def fake_enum(_v: int, _p: int) -> list[dict[str, object]]:
        return [
            {
                "vendor_id": 0x320F,
                "product_id": 0x50C3,
                "interface_number": 1,
                "usage_page": 0xFF1C,
                "usage": 0x0092,
                "path": b"\\\\?\\HID#VID_320F&PID_50C3&MI_01&Col04#mock",
                "manufacturer_string": "Telink",
                "product_string": "Wireless Gaming Keyboard",
                "serial_number": "",
                "release_number": 0x0100,
            }
        ]

    exit_code = main(
        ["probe", "--json"],
        enumerator=fake_enum,
        transport_factory=lambda _path: _FakeTransport([cap_reply, cfg_reply]),
    )
    assert exit_code == 0
    payload = json.loads(capsys.readouterr().out)
    assert payload["evision_v2_detected"] is True
    assert payload["map_size"] == 0x57
    assert payload["macros_size"] == 256


def test_find_vendor_endpoint_linux_zero_usage_page_fallback() -> None:
    def linux_enum(_v: int, _p: int) -> list[dict[str, object]]:
        return [
            {"vendor_id": 0x320F, "product_id": 0x50C3, "interface_number": 0, "usage_page": 0, "usage": 0, "path": b"/dev/hidraw0"},
            {"vendor_id": 0x320F, "product_id": 0x50C3, "interface_number": 1, "usage_page": 0, "usage": 0, "path": b"/dev/hidraw1"},
        ]

    assert find_vendor_endpoint_path(enumerator=linux_enum) == "/dev/hidraw1"
    assert find_vendor_endpoint_path(interface_number=0, enumerator=linux_enum) == "/dev/hidraw0"
    assert find_vendor_endpoint_path(path_override="/dev/hidraw9", enumerator=linux_enum) == "/dev/hidraw9"


def test_os_hid_error_hint_messages() -> None:
    assert "udev-rules" in os_hid_error_hint("permission denied", platform="linux")
    assert "Input Monitoring" in os_hid_error_hint("not permitted", platform="darwin")
    assert "Windows" in os_hid_error_hint("open failed", platform="win32")


def test_cli_probe_with_explicit_path_override(capsys: pytest.CaptureFixture[str]) -> None:
    cap_reply = build_packet(CMD_READ_CAPABILITIES, offset=0, data=bytes((0xAA, 0x55, 0, 0, 0, 128, 2)))
    cfg_reply = build_packet(CMD_READ_CONFIG, offset=0, data=bytes(18))
    opened: list[str] = []

    def factory(path: str) -> _FakeTransport:
        opened.append(path)
        return _FakeTransport([cap_reply, cfg_reply])

    exit_code = main(["probe", "--path", "/dev/hidraw4", "--json"], transport_factory=factory)
    assert exit_code == 0
    assert opened == ["/dev/hidraw4"]
    assert json.loads(capsys.readouterr().out)["endpoint_path"] == "/dev/hidraw4"


def test_find_vendor_endpoint_auto_detects_wired_50c2() -> None:
    def wired_only_enum(_v: int, pid: int) -> list[dict[str, object]]:
        if pid != 0x50C2:
            return []
        return [
            {
                "vendor_id": 0x320F,
                "product_id": 0x50C2,
                "interface_number": 1,
                "usage_page": 0xFF1C,
                "usage": 0x0092,
                "path": b"DevSrvsID:4296615642",
                "manufacturer_string": "Telink",
                "product_string": "USB Gaming Keyboard",
                "serial_number": "",
                "release_number": 0x0103,
            }
        ]

    assert find_vendor_endpoint_path(enumerator=wired_only_enum) == "DevSrvsID:4296615642"


def test_find_vendor_endpoint_errors_when_missing_or_wrong_interface() -> None:
    def std_only_enum(_v: int, _p: int) -> list[dict[str, object]]:
        return [
            {
                "vendor_id": 0x320F,
                "product_id": 0x50C3,
                "interface_number": 0,
                "usage_page": 0x0001,
                "usage": 0x0006,
                "path": b"/dev/hidraw0",
            }
        ]

    with pytest.raises(EVisionProtocolError, match="No vendor-defined HID endpoint"):
        find_vendor_endpoint_path(enumerator=std_only_enum)

    with pytest.raises(EVisionProtocolError, match="interface 3"):
        find_vendor_endpoint_path(interface_number=3, enumerator=std_only_enum)
