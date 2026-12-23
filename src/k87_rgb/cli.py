"""Command-line interface for k87-rgb."""

from __future__ import annotations

import argparse
import json
import logging
import sys
from collections.abc import Callable, Sequence
from typing import Any

from k87_rgb import __version__
from k87_rgb.devices import HidEndpointInfo, K87_PROFILE, parse_hex_id
from k87_rgb.hid_descriptor import (
    DescriptorReaderFn,
    HidDescriptorSummary,
    format_descriptor_summary,
    read_report_descriptor,
)
from k87_rgb.hid_inspector import (
    EnumeratorFn,
    HidInspectionError,
    enumerate_endpoints,
    format_inspection_report,
)
from k87_rgb.protocol import (
    DEFAULT_READ_TIMEOUT_MS,
    EVisionClient,
    EVisionProtocolError,
    HidTransport,
    HidapiTransport,
    find_vendor_endpoint_path,
    format_probe_result,
)

TransportFactoryFn = Callable[[str], HidTransport]


def build_parser() -> argparse.ArgumentParser:
    """Construct the CLI argument parser."""
    parser = argparse.ArgumentParser(
        prog="k87-rgb",
        description="Windows RGB lighting controller and HID inspector for Ziyoulang K87.",
    )
    parser.add_argument(
        "--version",
        action="version",
        version=f"%(prog)s {__version__}",
    )
    parser.add_argument(
        "-v",
        "--verbose",
        action="store_true",
        help="Enable diagnostic logging to stderr.",
    )

    subparsers = parser.add_subparsers(dest="command", required=True)

    inspect_cmd = subparsers.add_parser(
        "inspect",
        help="Read-only inspection of exposed HID interfaces (no writes sent).",
    )
    inspect_cmd.add_argument(
        "--vid",
        default=f"{K87_PROFILE.vendor_id:04X}",
        help=f"USB Vendor ID in hex (default: {K87_PROFILE.vendor_id:04X}).",
    )
    inspect_cmd.add_argument(
        "--pid",
        default=f"{K87_PROFILE.product_id:04X}",
        help=f"USB Product ID in hex (default: {K87_PROFILE.product_id:04X}).",
    )
    inspect_cmd.add_argument(
        "--vendor-only",
        action="store_true",
        help="Show only vendor-defined HID endpoints (UsagePage >= 0xFF00).",
    )
    inspect_cmd.add_argument(
        "--descriptors",
        action="store_true",
        help="Read and parse HID Report Descriptors (read-only).",
    )
    inspect_cmd.add_argument(
        "--json",
        dest="as_json",
        action="store_true",
        help="Output endpoint details as JSON.",
    )

    probe_cmd = subparsers.add_parser(
        "probe",
        help="Read-only EVision protocol handshake (CMD 0x03 & CMD 0x05, no flash writes).",
    )
    probe_cmd.add_argument(
        "--vid",
        default=f"{K87_PROFILE.vendor_id:04X}",
        help=f"USB Vendor ID in hex (default: {K87_PROFILE.vendor_id:04X}).",
    )
    probe_cmd.add_argument(
        "--pid",
        default=f"{K87_PROFILE.product_id:04X}",
        help=f"USB Product ID in hex (default: {K87_PROFILE.product_id:04X}).",
    )
    probe_cmd.add_argument(
        "--timeout-ms",
        type=int,
        default=DEFAULT_READ_TIMEOUT_MS,
        help=f"HID read timeout in milliseconds (default: {DEFAULT_READ_TIMEOUT_MS}).",
    )
    probe_cmd.add_argument(
        "--json",
        dest="as_json",
        action="store_true",
        help="Output probe result as JSON.",
    )
    return parser


def _collect_descriptors(
    endpoints: list[HidEndpointInfo],
    descriptor_reader: DescriptorReaderFn | None,
) -> dict[str, HidDescriptorSummary | str]:
    results: dict[str, HidDescriptorSummary | str] = {}
    for ep in endpoints:
        try:
            results[ep.path] = read_report_descriptor(ep.path, reader=descriptor_reader)
        except HidInspectionError as exc:
            results[ep.path] = str(exc)
    return results


def _format_with_descriptors(
    endpoints: list[HidEndpointInfo],
    vid: int,
    pid: int,
    descriptors: dict[str, HidDescriptorSummary | str],
) -> str:
    base = format_inspection_report(endpoints, vid, pid)
    if not endpoints or not descriptors:
        return base

    enriched_lines: list[str] = []
    for line in base.splitlines():
        enriched_lines.append(line)
        stripped = line.strip()
        if stripped.startswith("Path    : "):
            path = stripped.removeprefix("Path    : ")
            desc = descriptors.get(path)
            if isinstance(desc, HidDescriptorSummary):
                enriched_lines.append(format_descriptor_summary(desc))
            elif isinstance(desc, str):
                enriched_lines.append(f"      Descriptor Error: {desc}")
    return "\n".join(enriched_lines)


def _handle_inspect(
    args: argparse.Namespace,
    enumerator: EnumeratorFn | None,
    descriptor_reader: DescriptorReaderFn | None,
) -> int:
    try:
        vid = parse_hex_id(args.vid, label="VID")
        pid = parse_hex_id(args.pid, label="PID")
    except ValueError as exc:
        print(f"Error: {exc}", file=sys.stderr)
        return 2

    try:
        endpoints = enumerate_endpoints(vid, pid, enumerator=enumerator)
    except HidInspectionError as exc:
        print(f"Error: {exc}", file=sys.stderr)
        return 1

    if args.vendor_only:
        endpoints = [ep for ep in endpoints if ep.is_vendor_defined]

    descriptors: dict[str, HidDescriptorSummary | str] = {}
    if args.descriptors and endpoints:
        descriptors = _collect_descriptors(endpoints, descriptor_reader)

    if args.as_json:
        serialized_endpoints: list[dict[str, Any]] = []
        for ep in endpoints:
            item = ep.to_dict()
            if args.descriptors:
                desc = descriptors.get(ep.path)
                if isinstance(desc, HidDescriptorSummary):
                    item["descriptor"] = desc.to_dict()
                elif isinstance(desc, str):
                    item["descriptor_error"] = desc
            serialized_endpoints.append(item)

        payload = {
            "vendor_id": f"0x{vid:04X}",
            "product_id": f"0x{pid:04X}",
            "count": len(endpoints),
            "vendor_defined_count": sum(1 for ep in endpoints if ep.is_vendor_defined),
            "endpoints": serialized_endpoints,
        }
        print(json.dumps(payload, indent=2))
    else:
        print(_format_with_descriptors(endpoints, vid, pid, descriptors))
    return 0


def _handle_probe(
    args: argparse.Namespace,
    enumerator: EnumeratorFn | None,
    transport_factory: TransportFactoryFn | None,
) -> int:
    try:
        vid = parse_hex_id(args.vid, label="VID")
        pid = parse_hex_id(args.pid, label="PID")
    except ValueError as exc:
        print(f"Error: {exc}", file=sys.stderr)
        return 2

    try:
        if enumerator is not None:
            endpoints = enumerate_endpoints(vid, pid, enumerator=enumerator)
            vendor_eps = [ep for ep in endpoints if ep.is_vendor_defined]
            if not vendor_eps:
                raise EVisionProtocolError(
                    f"No vendor-defined HID endpoint found for {vid:04X}:{pid:04X}."
                )
            path = vendor_eps[0].path
        else:
            path = find_vendor_endpoint_path(vid, pid)

        factory = transport_factory or HidapiTransport
        with EVisionClient(
            factory(path), endpoint_path=path, timeout_ms=args.timeout_ms
        ) as client:
            result = client.probe_readonly()
    except (EVisionProtocolError, HidInspectionError) as exc:
        print(f"Error: {exc}", file=sys.stderr)
        return 1

    if args.as_json:
        print(json.dumps(result.to_dict(), indent=2))
    else:
        print(format_probe_result(result))
    return 0


def main(
    argv: Sequence[str] | None = None,
    enumerator: EnumeratorFn | None = None,
    descriptor_reader: DescriptorReaderFn | None = None,
    transport_factory: TransportFactoryFn | None = None,
) -> int:
    """CLI entry point returning a process exit code."""
    parser = build_parser()
    args = parser.parse_args(argv)

    logging.basicConfig(
        level=logging.INFO if args.verbose else logging.WARNING,
        format="%(levelname)s %(name)s: %(message)s",
    )

    if args.command == "inspect":
        return _handle_inspect(args, enumerator, descriptor_reader)
    if args.command == "probe":
        return _handle_probe(args, enumerator, transport_factory)
    return 2


if __name__ == "__main__":  # pragma: no cover
    raise SystemExit(main())
