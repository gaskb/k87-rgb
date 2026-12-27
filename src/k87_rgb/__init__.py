"""k87-rgb: Cross-platform RGB controller and HID inspector for Ziyoulang K87 (320F:50C3 / 320F:50C2)."""

from importlib.metadata import PackageNotFoundError, version

try:
    __version__ = version("k87-rgb")
except PackageNotFoundError:  # pragma: no cover - editable/uninstalled fallback
    __version__ = "0.12.0"

__all__ = ["__version__"]
