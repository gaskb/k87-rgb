"""Unit tests for the EVision V2 RGB controller and live RGB CLI commands."""

from __future__ import annotations

import pytest

from k87_rgb.cli import main
from k87_rgb.protocol import (
    CMD_BEGIN_CONFIGURE,
    CMD_END_CONFIGURE,
    CMD_READ_CAPABILITIES,
    CMD_READ_CONFIG,
    CMD_V2_END_DYNAMIC_COLORS,
    CMD_V2_SEND_DYNAMIC_COLORS,
    CMD_WRITE_CONFIG,
    CMD_WRITE_CUSTOM_COLORS,
    EVisionClient,
    build_packet,
)
from k87_rgb.rgb_controller import BLACK, EVisionMode, EVisionRGBController, RGBColor


class _EchoTransport:
    """In-memory HidTransport that echoes OK EVision replies for any command."""

    def __init__(self, map_size: int = 128) -> None:
        self.written: list[bytes] = []
        self._map_size = map_size
        self.closed = False

    def write(self, data: bytes) -> int:
        self.written.append(bytes(data))
        return len(data)

    def read(self, max_length: int, timeout_ms: int) -> bytes:
        last = self.written[-1]
        cmd = last[3]
        size = last[4]
        offset = last[5] | (last[6] << 8)
        if cmd == CMD_READ_CAPABILITIES:
            payload = bytes((0xAA, 0x55, 0x00, 0x00, 0x06, self._map_size, 0x18))
            return build_packet(cmd, offset=offset, data=payload)[:max_length]
        if cmd == CMD_READ_CONFIG:
            return build_packet(cmd, offset=offset, data=bytes(size))[:max_length]
        return build_packet(cmd, offset=offset, size=size)[:max_length]

    def close(self) -> None:
        self.closed = True


def _fake_enum(_v: int, _p: int) -> list[dict[str, object]]:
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


def test_rgb_color_from_hex_valid_and_invalid() -> None:
    c = RGBColor.from_hex("#00a8ff")
    assert (c.r, c.g, c.b) == (0x00, 0xA8, 0xFF)
    assert c.to_hex() == "#00A8FF"
    assert RGBColor.from_hex("FF1020").to_bytes() == b"\xff\x10\x20"

    with pytest.raises(ValueError):
        RGBColor.from_hex("#FFF")
    with pytest.raises(ValueError):
        RGBColor.from_hex("GGGGGG")


def test_set_direct_all_sends_16_chunked_packets_for_128_slots() -> None:
    transport = _EchoTransport(map_size=128)
    with EVisionClient(transport) as client:
        ctrl = EVisionRGBController(client, map_size=128)
        slots = ctrl.set_direct_all(RGBColor(0x10, 0x20, 0x30))

    assert slots == 128
    # 128 * 3 = 384 bytes -> 384 / 24 = 16 packets (Telink/EVision K87 24-byte LED chunk limit)
    assert len(transport.written) == 16
    assert all(pkt[3] == CMD_V2_SEND_DYNAMIC_COLORS for pkt in transport.written)
    assert all(pkt[4] == 24 for pkt in transport.written)
    assert transport.written[0][8:11] == b"\x10\x20\x30"


def test_set_direct_single_writes_exact_offset() -> None:
    transport = _EchoTransport(map_size=128)
    with EVisionClient(transport) as client:
        ctrl = EVisionRGBController(client, map_size=128)
        ctrl.set_direct_single(10, RGBColor(0xFF, 0x00, 0x80))

    assert len(transport.written) == 1
    pkt = transport.written[0]
    assert pkt[3] == CMD_V2_SEND_DYNAMIC_COLORS
    assert (pkt[5] | (pkt[6] << 8)) == 30
    assert pkt[8:11] == b"\xff\x00\x80"


def test_set_direct_single_rejects_out_of_range_index() -> None:
    transport = _EchoTransport(map_size=128)
    with EVisionClient(transport) as client:
        ctrl = EVisionRGBController(client, map_size=128)
        with pytest.raises(ValueError, match="out of range"):
            ctrl.set_direct_single(128, BLACK)


def test_set_hardware_mode_wraps_in_begin_and_end_configure() -> None:
    transport = _EchoTransport(map_size=128)
    with EVisionClient(transport) as client:
        ctrl = EVisionRGBController(client, map_size=128)
        ctrl.set_hardware_mode(EVisionMode.STATIC, color=RGBColor(0, 255, 0), brightness=4)

    cmds = [pkt[3] for pkt in transport.written]
    assert cmds[0] == CMD_BEGIN_CONFIGURE
    assert CMD_WRITE_CONFIG in cmds
    assert cmds[-1] == CMD_END_CONFIGURE
    write_pkt = next(pkt for pkt in transport.written if pkt[3] == CMD_WRITE_CONFIG)
    # Must write full 48-byte config starting at offset 0
    assert (write_pkt[5] | (write_pkt[6] << 8)) == 0
    assert write_pkt[4] == 48
    assert write_pkt[8 + 1] == int(EVisionMode.STATIC)
    assert write_pkt[8 + 6 : 8 + 9] == b"\x00\xff\x00"


def test_set_custom_colors_writes_24_byte_chunks_and_activates_mode_0x13() -> None:
    transport = _EchoTransport(map_size=128)
    with EVisionClient(transport) as client:
        ctrl = EVisionRGBController(client, map_size=128)
        slots = ctrl.set_custom_colors({0: RGBColor(255, 0, 0)}, colorset=0, brightness=4)

    assert slots == 128
    custom_pkts = [pkt for pkt in transport.written if pkt[3] == CMD_WRITE_CUSTOM_COLORS]
    assert len(custom_pkts) == 16
    assert all(pkt[4] == 24 for pkt in custom_pkts)
    assert custom_pkts[0][8:11] == b"\xff\x00\x00"

    write_cfg = next(pkt for pkt in transport.written if pkt[3] == CMD_WRITE_CONFIG)
    assert write_cfg[8 + 1] == 0x13
    assert EVisionMode.CUSTOM == 0x13


def test_cli_set_color_and_reset_direct(capsys: pytest.CaptureFixture[str]) -> None:
    transport = _EchoTransport(map_size=128)
    code = main(
        ["set-color", "#00FF88"],
        enumerator=_fake_enum,
        transport_factory=lambda _p: transport,
    )
    assert code == 0
    assert "Applied direct RAM color #00FF88 across 128 LED slots." in capsys.readouterr().out

    transport2 = _EchoTransport(map_size=128)
    code2 = main(
        ["reset-direct"],
        enumerator=_fake_enum,
        transport_factory=lambda _p: transport2,
    )
    assert code2 == 0
    assert transport2.written[0][3] == CMD_V2_END_DYNAMIC_COLORS


def test_cli_set_key_invalid_color_returns_2(capsys: pytest.CaptureFixture[str]) -> None:
    code = main(
        ["set-key", "0", "BADHEX"],
        enumerator=_fake_enum,
        transport_factory=lambda _p: _EchoTransport(),
    )
    assert code == 2
    assert "Error:" in capsys.readouterr().err
