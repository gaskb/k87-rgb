"""Unit tests for Windows Startup autostart launcher management."""

from __future__ import annotations

from pathlib import Path

from k87_rgb.autostart import (
    STARTUP_SCRIPT_NAME,
    build_startup_vbs,
    disable_autostart,
    enable_autostart,
    get_autostart_status,
)


def test_enable_status_and_disable_autostart(tmp_path: Path) -> None:
    fake_py = tmp_path / "python.exe"
    fake_pyw = tmp_path / "pythonw.exe"
    fake_py.write_text("", encoding="utf-8")
    fake_pyw.write_text("", encoding="utf-8")

    assert get_autostart_status(startup_dir=tmp_path)["enabled"] is False

    launcher = enable_autostart(startup_dir=tmp_path, python_exe=fake_py, port=8787)
    assert launcher == tmp_path / STARTUP_SCRIPT_NAME
    assert launcher.exists()

    content = launcher.read_text(encoding="utf-8")
    assert "pythonw.exe" in content
    assert "--no-browser --restore" in content
    assert get_autostart_status(startup_dir=tmp_path)["enabled"] is True

    assert disable_autostart(startup_dir=tmp_path) is True
    assert disable_autostart(startup_dir=tmp_path) is False
    assert get_autostart_status(startup_dir=tmp_path)["enabled"] is False


def test_build_startup_vbs_escapes_paths() -> None:
    vbs = build_startup_vbs(Path(r"C:\My Tools\pythonw.exe"), host="127.0.0.1", port=9000)
    assert "WScript.Shell" in vbs
    assert "--port 9000 --no-browser --restore" in vbs
