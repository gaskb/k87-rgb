"""Command-line interface for k87-rgb."""

from __future__ import annotations

import argparse
import json
import logging
import sys
from collections.abc import Callable, Sequence
from typing import Any

from k87_rgb import __version__
from k87_rgb.devices import HidEndpointInfo, K87_PROFILE, format_udev_rules, parse_hex_id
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
from k87_rgb.rgb_controller import (
    BLACK,
    EVisionMode,
    EVisionRGBController,
    MAX_BRIGHTNESS,
    RGBColor,
)

TransportFactoryFn = Callable[[str], HidTransport]


def _add_device_args(
    subparser: argparse.ArgumentParser,
    with_timeout: bool = True,
    with_endpoint_override: bool = True,
) -> None:
    subparser.add_argument(
        "--vid",
        default=f"{K87_PROFILE.vendor_id:04X}",
        help=f"USB Vendor ID in hex (default: {K87_PROFILE.vendor_id:04X}).",
    )
    subparser.add_argument(
        "--pid",
        default=None,
        help="USB Product ID in hex (default: auto-detect 50C3 wireless / 50C2 wired).",
    )
    if with_endpoint_override:
        subparser.add_argument(
            "--interface",
            type=int,
            default=None,
            help="Force a specific USB HID interface number (useful on Linux if usage_page is 0).",
        )
        subparser.add_argument(
            "--path",
            default=None,
            help="Force an explicit HID device path (e.g. /dev/hidraw3 or OS path from 'inspect').",
        )
    if with_timeout:
        subparser.add_argument(
            "--timeout-ms",
            type=int,
            default=DEFAULT_READ_TIMEOUT_MS,
            help=f"HID read timeout in milliseconds (default: {DEFAULT_READ_TIMEOUT_MS}).",
        )


def build_parser() -> argparse.ArgumentParser:
    """Construct the CLI argument parser."""
    parser = argparse.ArgumentParser(
        prog="k87-rgb",
        description="Cross-platform (Windows/macOS/Linux) RGB lighting controller and HID inspector for Ziyoulang K87.",
    )
    parser.add_argument("--version", action="version", version=f"%(prog)s {__version__}")
    parser.add_argument("-v", "--verbose", action="store_true", help="Enable diagnostic logging.")

    subparsers = parser.add_subparsers(dest="command", required=True)

    inspect_cmd = subparsers.add_parser(
        "inspect",
        help="Read-only inspection of exposed HID interfaces (no writes sent).",
    )
    _add_device_args(inspect_cmd, with_timeout=False, with_endpoint_override=False)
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
    inspect_cmd.add_argument("--json", dest="as_json", action="store_true", help="JSON output.")

    probe_cmd = subparsers.add_parser(
        "probe",
        help="Read-only EVision protocol handshake (CMD 0x03 & CMD 0x05, no flash writes).",
    )
    _add_device_args(probe_cmd)
    probe_cmd.add_argument("--json", dest="as_json", action="store_true", help="JSON output.")

    set_color_cmd = subparsers.add_parser(
        "set-color",
        help="Set all keys to a solid RGB color (RAM direct mode by default).",
    )
    set_color_cmd.add_argument("color", help="Hex RGB color (e.g. #00A8FF or 00A8FF).")
    set_color_cmd.add_argument(
        "--persist",
        action="store_true",
        help="Persist color into hardware Static mode (CMD 0x06) instead of RAM direct mode.",
    )
    set_color_cmd.add_argument(
        "--brightness",
        type=int,
        default=MAX_BRIGHTNESS,
        help=f"Hardware brightness 0..{MAX_BRIGHTNESS} when --persist is used.",
    )
    _add_device_args(set_color_cmd)

    set_key_cmd = subparsers.add_parser(
        "set-key",
        help="Light a single LED matrix index (0..127) in RAM direct mode.",
    )
    set_key_cmd.add_argument("index", type=int, help="Firmware LED matrix index (0..127).")
    set_key_cmd.add_argument("color", help="Hex RGB color (e.g. #FF0000).")
    set_key_cmd.add_argument(
        "--clear",
        action="store_true",
        help="Turn off all other LEDs while lighting the target index (ideal for mapping keys).",
    )
    _add_device_args(set_key_cmd)

    reset_cmd = subparsers.add_parser(
        "reset-direct",
        help="Exit RAM direct RGB mode (CMD 0x13) and restore onboard lighting.",
    )
    _add_device_args(reset_cmd)

    ui_cmd = subparsers.add_parser(
        "ui",
        help="Launch the local gaskb-style web GUI (K87 RGB Studio).",
    )
    ui_cmd.add_argument("--host", default="127.0.0.1", help="Bind host (default: 127.0.0.1).")
    ui_cmd.add_argument("--port", type=int, default=8787, help="Bind port (default: 8787).")
    ui_cmd.add_argument(
        "--no-browser",
        action="store_true",
        help="Do not automatically open the default web browser.",
    )
    ui_cmd.add_argument(
        "--restore",
        action="store_true",
        help="Restore last saved per-key RGB state automatically on startup.",
    )
    _add_device_args(ui_cmd, with_timeout=False)

    auto_cmd = subparsers.add_parser(
        "autostart",
        help="Manage background login auto-start (Windows Startup, macOS LaunchAgent, Linux systemd/XDG).",
    )
    auto_cmd.add_argument(
        "action",
        choices=("enable", "disable", "status"),
        help="Enable, disable, or inspect login auto-start launcher.",
    )
    auto_cmd.add_argument("--host", default="127.0.0.1", help="Bind host (default: 127.0.0.1).")
    auto_cmd.add_argument("--port", type=int, default=8787, help="Bind port (default: 8787).")

    udev_cmd = subparsers.add_parser(
        "udev-rules",
        help="Print Linux udev rules and install instructions for non-root HID access.",
    )
    _add_device_args(udev_cmd, with_timeout=False, with_endpoint_override=False)
    udev_cmd.add_argument(
        "--raw",
        action="store_true",
        help="Print only the raw udev rules (ideal for piping to sudo tee).",
    )
    return parser


def _resolve_vendor_path(
    vid: int,
    pid: int | None,
    enumerator: EnumeratorFn | None,
    interface_number: int | None = None,
    path_override: str | None = None,
) -> str:
    return find_vendor_endpoint_path(
        vid,
        pid,
        interface_number=interface_number,
        path_override=path_override,
        enumerator=enumerator,
    )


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
    vid: int,
    pid: int | None,
    enumerator: EnumeratorFn | None,
    descriptor_reader: DescriptorReaderFn | None,
) -> int:
    candidate_pids = (
        (pid,)
        if pid is not None
        else (K87_PROFILE.all_product_ids if vid == K87_PROFILE.vendor_id else (K87_PROFILE.product_id,))
    )
    endpoints: list[HidEndpointInfo] = []
    matched_pid = candidate_pids[0]
    for cand_pid in candidate_pids:
        endpoints = enumerate_endpoints(vid, cand_pid, enumerator=enumerator)
        if endpoints:
            matched_pid = cand_pid
            break
    if args.vendor_only:
        endpoints = [ep for ep in endpoints if ep.is_vendor_defined]

    descriptors: dict[str, HidDescriptorSummary | str] = {}
    if args.descriptors and endpoints:
        descriptors = _collect_descriptors(endpoints, descriptor_reader)

    if args.as_json:
        serialized: list[dict[str, Any]] = []
        for ep in endpoints:
            item = ep.to_dict()
            if args.descriptors:
                desc = descriptors.get(ep.path)
                if isinstance(desc, HidDescriptorSummary):
                    item["descriptor"] = desc.to_dict()
                elif isinstance(desc, str):
                    item["descriptor_error"] = desc
            serialized.append(item)
        print(
            json.dumps(
                {
                    "vendor_id": f"0x{vid:04X}",
                    "product_id": f"0x{matched_pid:04X}",
                    "count": len(endpoints),
                    "vendor_defined_count": sum(1 for ep in endpoints if ep.is_vendor_defined),
                    "endpoints": serialized,
                },
                indent=2,
            )
        )
    else:
        print(_format_with_descriptors(endpoints, vid, matched_pid, descriptors))
    return 0


def _handle_evision_command(
    args: argparse.Namespace,
    vid: int,
    pid: int | None,
    enumerator: EnumeratorFn | None,
    transport_factory: TransportFactoryFn | None,
) -> int:
    path = _resolve_vendor_path(
        vid,
        pid,
        enumerator,
        interface_number=args.interface,
        path_override=args.path,
    )
    factory = transport_factory or HidapiTransport

    with EVisionClient(factory(path), endpoint_path=path, timeout_ms=args.timeout_ms) as client:
        if args.command == "probe":
            result = client.probe_readonly()
            if args.as_json:
                print(json.dumps(result.to_dict(), indent=2))
            else:
                print(format_probe_result(result))
            return 0

        controller = EVisionRGBController(client)
        if args.command == "set-color":
            color = RGBColor.from_hex(args.color)
            if args.persist:
                controller.set_hardware_mode(
                    EVisionMode.STATIC, color=color, brightness=args.brightness
                )
                print(f"Persisted hardware Static mode: {color.to_hex()} (brightness={args.brightness}).")
            else:
                slots = controller.set_direct_all(color)
                print(f"Applied direct RAM color {color.to_hex()} across {slots} LED slots.")
            return 0

        if args.command == "set-key":
            color = RGBColor.from_hex(args.color)
            if args.clear:
                slots = controller.set_direct_leds({args.index: color}, background=BLACK)
                print(f"Lit LED index #{args.index} with {color.to_hex()} (cleared {slots - 1} others).")
            else:
                controller.set_direct_single(args.index, color)
                print(f"Lit LED index #{args.index} with {color.to_hex()} in RAM.")
            return 0

        if args.command == "reset-direct":
            controller.end_direct()
            print("Exited direct RAM RGB mode; onboard keyboard lighting restored.")
            return 0

    return 2


def _handle_ui(args: argparse.Namespace, vid: int, pid: int | None) -> int:
    import threading
    import webbrowser

    import uvicorn

    from k87_rgb.web.app import create_app
    from k87_rgb.web.service import KeyboardService

    url = f"http://{args.host}:{args.port}"
    print(f"Starting K87 RGB Studio at {url} (Ctrl+C to stop)...")
    if not args.no_browser:
        threading.Timer(0.8, lambda: webbrowser.open(url)).start()

    service = KeyboardService(
        vendor_id=vid,
        product_id=pid,
        endpoint_resolver=lambda v, p: find_vendor_endpoint_path(
            v,
            p,
            interface_number=args.interface,
            path_override=args.path,
        ),
    )
    app = create_app(service=service, restore_on_start=args.restore)
    uvicorn.run(app, host=args.host, port=args.port, log_level="info" if args.verbose else "warning")
    return 0


def _handle_autostart(args: argparse.Namespace) -> int:
    from k87_rgb.autostart import disable_autostart, enable_autostart, get_autostart_status

    if args.action == "enable":
        launcher = enable_autostart(host=args.host, port=args.port)
        st = get_autostart_status()
        print(f"Autostart enabled ({st['backend']}): {launcher}")
        return 0
    if args.action == "disable":
        removed = disable_autostart()
        print("Autostart disabled." if removed else "Autostart was not enabled.")
        return 0
    st = get_autostart_status()
    state_label = "ENABLED" if st["enabled"] else "DISABLED"
    print(f"Autostart ({st['backend']}): {state_label} ({st['launcher_path']})")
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

    if args.command == "autostart":
        return _handle_autostart(args)

    try:
        vid = parse_hex_id(args.vid, label="VID")
        pid = parse_hex_id(args.pid, label="PID") if args.pid is not None else None
    except ValueError as exc:
        print(f"Error: {exc}", file=sys.stderr)
        return 2

    try:
        if args.command == "inspect":
            return _handle_inspect(args, vid, pid, enumerator, descriptor_reader)
        if args.command == "udev-rules":
            rules = format_udev_rules(vid, pid)
            if args.raw:
                print(rules, end="")
            else:
                print(rules)
                print("# Install on Linux:")
                print("k87-rgb udev-rules --raw | sudo tee /etc/udev/rules.d/99-k87-rgb.rules >/dev/null")
                print("sudo udevadm control --reload-rules && sudo udevadm trigger")
            return 0
        if args.command == "ui":
            return _handle_ui(args, vid, pid)
        return _handle_evision_command(args, vid, pid, enumerator, transport_factory)
    except ValueError as exc:
        print(f"Error: {exc}", file=sys.stderr)
        return 2
    except (EVisionProtocolError, HidInspectionError) as exc:
        print(f"Error: {exc}", file=sys.stderr)
        return 1


if __name__ == "__main__":  # pragma: no cover
    raise SystemExit(main())
