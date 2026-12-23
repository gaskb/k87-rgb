"""Command-line interface for k87-rgb."""

from __future__ import annotations

import argparse
import json
import logging
import sys
from collections.abc import Sequence

from k87_rgb import __version__
from k87_rgb.devices import K87_PROFILE, parse_hex_id
from k87_rgb.hid_inspector import (
    EnumeratorFn,
    HidInspectionError,
    enumerate_endpoints,
    format_inspection_report,
)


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
        "--json",
        dest="as_json",
        action="store_true",
        help="Output endpoint details as JSON.",
    )
    return parser


def main(
    argv: Sequence[str] | None = None,
    enumerator: EnumeratorFn | None = None,
) -> int:
    """CLI entry point returning a process exit code."""
    parser = build_parser()
    args = parser.parse_args(argv)

    logging.basicConfig(
        level=logging.INFO if args.verbose else logging.WARNING,
        format="%(levelname)s %(name)s: %(message)s",
    )

    if args.command == "inspect":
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

        if args.as_json:
            payload = {
                "vendor_id": f"0x{vid:04X}",
                "product_id": f"0x{pid:04X}",
                "count": len(endpoints),
                "vendor_defined_count": sum(1 for ep in endpoints if ep.is_vendor_defined),
                "endpoints": [ep.to_dict() for ep in endpoints],
            }
            print(json.dumps(payload, indent=2))
        else:
            print(format_inspection_report(endpoints, vid, pid))
        return 0

    return 2


if __name__ == "__main__":  # pragma: no cover
    raise SystemExit(main())
