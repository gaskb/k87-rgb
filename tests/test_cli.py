"""Unit tests for the k87-rgb CLI."""

from __future__ import annotations

import json

import pytest

from k87_rgb.cli import main
from k87_rgb.hid_inspector import HidInspectionError


def _mock_enumerator(_vid: int, _pid: int) -> list[dict[str, object]]:
    return [
        {
            "vendor_id": 0x320F,
            "product_id": 0x50C3,
            "interface_number": 1,
            "usage_page": 0xFF1C,
            "usage": 0x0092,
            "path": b"\\\\?\\HID#VID_320F&PID_50C3&MI_01#mock",
            "manufacturer_string": "EVision",
            "product_string": "Wireless Gaming Keyboard",
            "serial_number": "",
            "release_number": 0x0100,
        }
    ]


def test_cli_inspect_json_output(capsys: pytest.CaptureFixture[str]) -> None:
    exit_code = main(["inspect", "--json"], enumerator=_mock_enumerator)
    assert exit_code == 0
    captured = capsys.readouterr()
    data = json.loads(captured.out)
    assert data["vendor_id"] == "0x320F"
    assert data["product_id"] == "0x50C3"
    assert data["count"] == 1
    assert data["vendor_defined_count"] == 1
    assert data["endpoints"][0]["usage_page_hex"] == "0xFF1C"


def test_cli_inspect_invalid_hex_returns_2(capsys: pytest.CaptureFixture[str]) -> None:
    exit_code = main(["inspect", "--vid", "NOTHEX"], enumerator=_mock_enumerator)
    assert exit_code == 2
    assert "Invalid hexadecimal VID" in capsys.readouterr().err


def test_cli_inspect_backend_error_returns_1(capsys: pytest.CaptureFixture[str]) -> None:
    def broken(_vid: int, _pid: int) -> list[dict[str, object]]:
        raise HidInspectionError("hidapi missing")

    exit_code = main(["inspect"], enumerator=broken)
    assert exit_code == 1
    assert "hidapi missing" in capsys.readouterr().err


def test_cli_inspect_descriptors_json_output(capsys: pytest.CaptureFixture[str]) -> None:
    sample_desc = bytes([0x06, 0x1C, 0xFF, 0x85, 0x04, 0x75, 0x08, 0x95, 0x3F, 0x91, 0x02])
    exit_code = main(
        ["inspect", "--vendor-only", "--descriptors", "--json"],
        enumerator=_mock_enumerator,
        descriptor_reader=lambda _p: sample_desc,
    )
    assert exit_code == 0
    data = json.loads(capsys.readouterr().out)
    assert data["count"] == 1
    rep = data["endpoints"][0]["descriptor"]["reports"][0]
    assert rep["direction"] == "output"
    assert rep["report_id_hex"] == "0x04"
    assert rep["total_bytes"] == 64


def test_cli_inspect_descriptors_handles_endpoint_error(capsys: pytest.CaptureFixture[str]) -> None:
    def denied(_path: str) -> bytes:
        raise HidInspectionError("permission denied")

    exit_code = main(
        ["inspect", "--vendor-only", "--descriptors"],
        enumerator=_mock_enumerator,
        descriptor_reader=denied,
    )
    assert exit_code == 0
    assert "Descriptor Error: permission denied" in capsys.readouterr().out


def test_cli_udev_rules_output(capsys: pytest.CaptureFixture[str]) -> None:
    exit_code = main(["udev-rules"])
    assert exit_code == 0
    out = capsys.readouterr().out
    assert 'ATTRS{idVendor}=="320f"' in out
    assert 'ATTRS{idProduct}=="50c3"' in out
    assert "sudo udevadm control --reload-rules" in out

    exit_code_raw = main(["udev-rules", "--raw", "--vid", "1234", "--pid", "ABCD"])
    assert exit_code_raw == 0
    raw_out = capsys.readouterr().out
    assert 'ATTRS{idVendor}=="1234"' in raw_out
    assert 'ATTRS{idProduct}=="abcd"' in raw_out
    assert "sudo udevadm" not in raw_out
