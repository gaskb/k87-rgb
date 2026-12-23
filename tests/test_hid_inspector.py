"""Unit tests for read-only HID endpoint enumeration and domain models."""

from __future__ import annotations

import pytest

from k87_rgb.devices import K87_PROFILE, parse_hex_id
from k87_rgb.hid_inspector import (
    HidInspectionError,
    enumerate_endpoints,
    format_inspection_report,
)


def _sample_raw_devices() -> list[dict[str, object]]:
    return [
        {
            "vendor_id": 0x320F,
            "product_id": 0x50C3,
            "interface_number": 1,
            "usage_page": 0xFF1C,
            "usage": 0x0092,
            "path": b"\\\\?\\HID#VID_320F&PID_50C3&MI_01&Col05#test",
            "manufacturer_string": "EVision",
            "product_string": "Wireless Gaming Keyboard",
            "serial_number": "",
            "release_number": 0x0100,
        },
        {
            "vendor_id": 0x320F,
            "product_id": 0x50C3,
            "interface_number": 0,
            "usage_page": 0x0001,
            "usage": 0x0006,
            "path": b"\\\\?\\HID#VID_320F&PID_50C3&MI_00#test",
            "manufacturer_string": "EVision",
            "product_string": "Wireless Gaming Keyboard",
            "serial_number": "",
            "release_number": 0x0100,
        },
    ]


def test_parse_hex_id_accepts_plain_and_prefixed() -> None:
    assert parse_hex_id("320F") == 0x320F
    assert parse_hex_id("0x50c3") == 0x50C3
    assert parse_hex_id(" 0X0001 ") == 1


@pytest.mark.parametrize("bad_value", ["", "   ", "ZZZZ", "10000", "-1"])
def test_parse_hex_id_rejects_invalid_values(bad_value: str) -> None:
    with pytest.raises(ValueError):
        parse_hex_id(bad_value, label="VID")


def test_enumerate_endpoints_sorts_and_flags_vendor_page() -> None:
    endpoints = enumerate_endpoints(
        K87_PROFILE.vendor_id,
        K87_PROFILE.product_id,
        enumerator=lambda _v, _p: _sample_raw_devices(),
    )
    assert len(endpoints) == 2
    assert endpoints[0].interface_number == 0
    assert endpoints[0].is_vendor_defined is False
    assert endpoints[1].interface_number == 1
    assert endpoints[1].is_vendor_defined is True
    assert endpoints[1].path.startswith("\\\\?\\HID#VID_320F")


def test_format_inspection_report_empty() -> None:
    report = format_inspection_report([], 0x320F, 0x50C3)
    assert "No matching HID interfaces found" in report
    assert "0x320F" in report


def test_format_inspection_report_with_endpoints() -> None:
    endpoints = enumerate_endpoints(
        0x320F, 0x50C3, enumerator=lambda _v, _p: _sample_raw_devices()
    )
    report = format_inspection_report(endpoints, 0x320F, 0x50C3)
    assert "Found 2 HID endpoint(s) (1 vendor-defined)" in report
    assert "[VENDOR]" in report
    assert "UsagePage=0xFF1C" in report


def test_enumerator_error_propagates_as_hid_inspection_error() -> None:
    def failing_enumerator(_v: int, _p: int) -> list[dict[str, object]]:
        raise HidInspectionError("driver unavailable")

    with pytest.raises(HidInspectionError, match="driver unavailable"):
        enumerate_endpoints(0x320F, 0x50C3, enumerator=failing_enumerator)
