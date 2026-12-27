"""Unit tests for cross-platform login autostart management (Windows, macOS, Linux)."""

from __future__ import annotations

import plistlib
from collections.abc import Sequence
from pathlib import Path

import pytest

from k87_rgb.autostart import (
    LAUNCHD_LABEL,
    LAUNCHD_PLIST_NAME,
    STARTUP_SCRIPT_NAME,
    SYSTEMD_UNIT_NAME,
    XDG_DESKTOP_NAME,
    build_startup_vbs,
    default_startup_dir,
    disable_autostart,
    enable_autostart,
    get_autostart_status,
)


def test_enable_status_and_disable_windows_autostart(tmp_path: Path) -> None:
    fake_py = tmp_path / "python.exe"
    fake_pyw = tmp_path / "pythonw.exe"
    fake_py.write_text("", encoding="utf-8")
    fake_pyw.write_text("", encoding="utf-8")

    assert get_autostart_status(startup_dir=tmp_path, platform="win32")["enabled"] is False

    launcher = enable_autostart(startup_dir=tmp_path, python_exe=fake_py, port=8787, platform="win32")
    assert launcher == tmp_path / STARTUP_SCRIPT_NAME
    assert launcher.exists()

    content = launcher.read_text(encoding="utf-8")
    assert "pythonw.exe" in content
    assert "--no-browser --restore" in content
    status = get_autostart_status(startup_dir=tmp_path, platform="win32")
    assert status["enabled"] is True
    assert status["backend"] == "windows-startup-vbs"

    assert disable_autostart(startup_dir=tmp_path, platform="win32") is True
    assert disable_autostart(startup_dir=tmp_path, platform="win32") is False
    assert get_autostart_status(startup_dir=tmp_path, platform="win32")["enabled"] is False


def test_build_startup_vbs_escapes_paths() -> None:
    vbs = build_startup_vbs(Path(r"C:\My Tools\pythonw.exe"), host="127.0.0.1", port=9000)
    assert "WScript.Shell" in vbs
    assert "--port 9000 --no-browser --restore" in vbs


def test_macos_launchagent_enable_status_and_disable(tmp_path: Path) -> None:
    commands: list[list[str]] = []

    def fake_runner(cmd: Sequence[str]) -> int:
        commands.append(list(cmd))
        return 0

    fake_py = tmp_path / "python3"
    launcher = enable_autostart(
        startup_dir=tmp_path,
        python_exe=fake_py,
        host="127.0.0.1",
        port=8787,
        platform="darwin",
        command_runner=fake_runner,
    )
    assert launcher == tmp_path / LAUNCHD_PLIST_NAME
    parsed = plistlib.loads(launcher.read_bytes())
    assert parsed["Label"] == LAUNCHD_LABEL
    assert parsed["RunAtLoad"] is True
    assert "--restore" in parsed["ProgramArguments"]
    assert any("bootstrap" in cmd for cmd in commands)

    status = get_autostart_status(startup_dir=tmp_path, platform="darwin")
    assert status["enabled"] is True
    assert status["backend"] == "macos-launchd"

    assert disable_autostart(startup_dir=tmp_path, platform="darwin", command_runner=fake_runner) is True
    assert not launcher.exists()
    assert any("bootout" in cmd for cmd in commands)


def test_linux_systemd_and_xdg_fallback_autostart(tmp_path: Path) -> None:
    commands: list[list[str]] = []

    def systemd_runner(cmd: Sequence[str]) -> int:
        commands.append(list(cmd))
        return 0

    systemd_dir = tmp_path / "systemd"
    launcher = enable_autostart(
        startup_dir=systemd_dir,
        python_exe=Path("/usr/bin/python3"),
        port=8790,
        platform="linux",
        command_runner=systemd_runner,
    )
    assert launcher == systemd_dir / SYSTEMD_UNIT_NAME
    unit_text = launcher.read_text(encoding="utf-8")
    assert "[Service]" in unit_text
    assert "--port 8790 --no-browser --restore" in unit_text
    assert any("enable" in cmd for cmd in commands)
    assert get_autostart_status(startup_dir=systemd_dir, platform="linux")["backend"] == "linux-systemd-user"
    assert disable_autostart(startup_dir=systemd_dir, platform="linux", command_runner=systemd_runner) is True
    assert not launcher.exists()

    # Fallback to XDG .desktop when systemctl --user is unavailable
    xdg_dir = tmp_path / "xdg"
    desktop = enable_autostart(
        startup_dir=xdg_dir,
        python_exe=Path("/usr/bin/python3"),
        port=8791,
        platform="linux",
        command_runner=lambda _cmd: 1,
    )
    assert desktop == xdg_dir / XDG_DESKTOP_NAME
    assert "[Desktop Entry]" in desktop.read_text(encoding="utf-8")
    assert get_autostart_status(startup_dir=xdg_dir, platform="linux")["backend"] == "linux-xdg-autostart"
    assert disable_autostart(startup_dir=xdg_dir, platform="linux") is True


def test_default_startup_dir_per_platform(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
    monkeypatch.setenv("APPDATA", str(tmp_path / "roaming"))
    assert default_startup_dir("win32").name == "Startup"
    assert default_startup_dir("darwin").name == "LaunchAgents"

    monkeypatch.setenv("XDG_CONFIG_HOME", str(tmp_path / "xdg_cfg"))
    assert default_startup_dir("linux", "systemd") == tmp_path / "xdg_cfg" / "systemd" / "user"
    assert default_startup_dir("linux", "xdg") == tmp_path / "xdg_cfg" / "autostart"

    with pytest.raises(RuntimeError, match="Unsupported platform"):
        default_startup_dir("freebsd")
