"""Unit tests for USB HID 1.11 Report Descriptor parsing and formatting."""

from __future__ import annotations

import pytest

from k87_rgb.hid_descriptor import (
    format_descriptor_summary,
    parse_report_descriptor,
    read_report_descriptor,
)
from k87_rgb.hid_inspector import HidInspectionError


def _sample_vendor_descriptor() -> bytes:
    # Usage Page (0xFF1C), Usage (0x92), Collection (Application),
    # Report ID (0x04), Report Size (8), Report Count (63),
    # Output (Data,Var,Abs), Input (Data,Var,Abs), Feature (Data,Var,Abs),
    # End Collection
    return bytes(
        [
            0x06, 0x1C, 0xFF,  # Usage Page (0xFF1C)
            0x09, 0x92,        # Usage (0x92)
            0xA1, 0x01,        # Collection (Application)
            0x85, 0x04,        # Report ID (4)
            0x75, 0x08,        # Report Size (8)
            0x95, 0x3F,        # Report Count (63)
            0x91, 0x02,        # Output (Data,Var,Abs)
            0x81, 0x02,        # Input (Data,Var,Abs)
            0xB1, 0x02,        # Feature (Data,Var,Abs)
            0xC0,              # End Collection
        ]
    )


def test_parse_vendor_report_descriptor_extracts_ids_and_sizes() -> None:
    summary = parse_report_descriptor(_sample_vendor_descriptor())
    assert len(summary.reports) == 3

    out_rep, in_rep, feat_rep = summary.reports
    assert out_rep.direction == "output"
    assert out_rep.report_id == 0x04
    assert out_rep.payload_bytes == 63
    assert out_rep.total_bytes == 64
    assert out_rep.usage_page == 0xFF1C

    assert in_rep.direction == "input"
    assert in_rep.total_bytes == 64
    assert feat_rep.direction == "feature"
    assert feat_rep.total_bytes == 64


def test_parse_report_descriptor_accumulates_multiple_fields_same_report() -> None:
    raw = bytes(
        [
            0x06, 0x00, 0xFF,  # Usage Page (0xFF00)
            0x75, 0x08,        # Report Size (8)
            0x95, 0x04,        # Report Count (4) -> 32 bits
            0x91, 0x02,        # Output
            0x95, 0x04,        # Report Count (4) -> +32 bits = 64 bits (8 bytes)
            0x91, 0x02,        # Output
        ]
    )
    summary = parse_report_descriptor(raw)
    assert len(summary.reports) == 1
    assert summary.reports[0].report_id == 0
    assert summary.reports[0].payload_bytes == 8
    assert summary.reports[0].total_bytes == 8


def test_parse_report_descriptor_handles_truncated_bytes_gracefully() -> None:
    # Incomplete 2-byte Usage Page item at end
    summary = parse_report_descriptor(bytes([0x06, 0x1C]))
    assert summary.reports == ()


def test_format_descriptor_summary_contains_report_and_hex() -> None:
    summary = parse_report_descriptor(_sample_vendor_descriptor())
    text = format_descriptor_summary(summary)
    assert "OUTPUT" in text
    assert "ReportID=0x04" in text
    assert "Total=64 B" in text
    assert "06 1C FF" in text


def test_read_report_descriptor_propagates_reader_errors() -> None:
    def failing_reader(_path: str) -> bytes:
        raise HidInspectionError("access denied")

    with pytest.raises(HidInspectionError, match="access denied"):
        read_report_descriptor("\\\\?\\HID#mock", reader=failing_reader)
