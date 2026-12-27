"""Unit and integration tests for the K87 RGB Studio FastAPI web backend."""

from __future__ import annotations

import threading
from pathlib import Path

from fastapi.testclient import TestClient

from k87_rgb.layout import K87_TKL_LAYOUT
from k87_rgb.protocol import (
    CMD_READ_CAPABILITIES,
    CMD_READ_CONFIG,
    CMD_V2_END_DYNAMIC_COLORS,
    CMD_V2_SEND_DYNAMIC_COLORS,
    CMD_WRITE_CONFIG,
    CMD_WRITE_CUSTOM_COLORS,
    build_packet,
)
from k87_rgb.web.app import create_app
from k87_rgb.web.service import KeyboardService


class _MockTransport:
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


def _make_client(tmp_path: Path) -> tuple[TestClient, _MockTransport]:
    transport = _MockTransport(map_size=128)
    service = KeyboardService(
        config_dir=tmp_path,
        transport_factory=lambda _p: transport,
        endpoint_resolver=lambda _v, _p: "\\\\?\\HID#MOCK",
        keepalive_interval=60.0,
    )
    app = create_app(service=service)
    return TestClient(app), transport


def test_layout_has_87_keys() -> None:
    assert len(K87_TKL_LAYOUT) == 87
    assert len({k.key_id for k in K87_TKL_LAYOUT}) == 87


def test_index_and_status_endpoints(tmp_path: Path) -> None:
    client, _transport = _make_client(tmp_path)
    with client:
        index_res = client.get("/")
        assert index_res.status_code == 200
        assert "K87 RGB Studio" in index_res.text

        status_res = client.get("/api/status")
        assert status_res.status_code == 200
        data = status_res.json()
        assert data["connected"] is True
        assert data["evision_v2"] is True
        assert data["map_size"] == 128


def test_direct_custom_mode_and_reset_endpoints(tmp_path: Path) -> None:
    client, transport = _make_client(tmp_path)
    with client:
        res_direct = client.post(
            "/api/rgb/direct",
            json={"led_colors": {"0": "#FF0000", "18": "#00FF00"}, "background": "#000000"},
        )
        assert res_direct.status_code == 200
        assert any(pkt[3] == CMD_V2_SEND_DYNAMIC_COLORS for pkt in transport.written)

        res_custom = client.post(
            "/api/rgb/custom",
            json={"led_colors": {"0": "#00A8FF"}, "colorset": 0, "brightness": 4},
        )
        assert res_custom.status_code == 200
        assert any(pkt[3] == CMD_WRITE_CUSTOM_COLORS for pkt in transport.written)

        res_mode = client.post(
            "/api/rgb/mode",
            json={"mode": 6, "color": "#FF00FF", "brightness": 4, "speed": 2},
        )
        assert res_mode.status_code == 200
        assert any(pkt[3] == CMD_WRITE_CONFIG for pkt in transport.written)

        res_reset = client.post("/api/rgb/reset")
        assert res_reset.status_code == 200
        assert transport.written[-1][3] == CMD_V2_END_DYNAMIC_COLORS


def test_presets_and_keymap_override_persistence(tmp_path: Path) -> None:
    client, _transport = _make_client(tmp_path)
    with client:
        save_res = client.post(
            "/api/presets",
            json={"name": "Gaming", "colors": {"18": "#ff0055"}},
        )
        assert save_res.status_code == 200
        assert save_res.json()["presets"]["Gaming"]["18"] == "#FF0055"

        remap_res = client.post("/api/keymap", json={"key_id": "ESC", "led_index": 7})
        assert remap_res.status_code == 200

        layout_res = client.get("/api/layout")
        esc_key = next(k for k in layout_res.json()["keys"] if k["key_id"] == "ESC")
        assert esc_key["led_index"] == 7

        del_res = client.delete("/api/presets/Gaming")
        assert del_res.status_code == 200
        assert "Gaming" not in del_res.json()["presets"]


def test_invalid_color_returns_400(tmp_path: Path) -> None:
    client, _transport = _make_client(tmp_path)
    with client:
        res = client.post("/api/rgb/direct", json={"led_colors": {"0": "NOTACOLOR"}})
        assert res.status_code == 400


def test_saved_state_auto_restores_on_startup(tmp_path: Path) -> None:
    client1, _t1 = _make_client(tmp_path)
    with client1:
        res = client1.post(
            "/api/rgb/direct",
            json={"led_colors": {"0": "#00A8FF", "34": "#FF0000"}, "background": "#000000"},
        )
        assert res.status_code == 200
        state_res = client1.get("/api/state")
        assert state_res.json()["led_colors"]["0"] == "#00A8FF"

    transport2 = _MockTransport(map_size=128)
    service2 = KeyboardService(
        config_dir=tmp_path,
        transport_factory=lambda _p: transport2,
        endpoint_resolver=lambda _v, _p: "\\\\?\\HID#MOCK",
        keepalive_interval=60.0,
    )
    app2 = create_app(service=service2, restore_on_start=True)
    with TestClient(app2):
        assert any(pkt[3] == CMD_V2_SEND_DYNAMIC_COLORS for pkt in transport2.written)


def test_hardware_mode_updates_saved_state_and_skips_direct_restore(tmp_path: Path) -> None:
    client1, _t1 = _make_client(tmp_path)
    with client1:
        assert client1.post(
            "/api/rgb/direct",
            json={"led_colors": {"0": "#00A8FF"}, "background": "#000000"},
        ).status_code == 200
        assert client1.post(
            "/api/rgb/mode",
            json={"mode": 6, "color": "#FF00FF", "brightness": 4, "speed": 2},
        ).status_code == 200
        assert client1.get("/api/state").json() == {"mode": "hardware"}

    transport2 = _MockTransport(map_size=128)
    service2 = KeyboardService(
        config_dir=tmp_path,
        transport_factory=lambda _p: transport2,
        endpoint_resolver=lambda _v, _p: "\\\\?\\HID#MOCK",
        keepalive_interval=60.0,
    )
    app2 = create_app(service=service2, restore_on_start=True)
    with TestClient(app2):
        assert not any(pkt[3] == CMD_V2_SEND_DYNAMIC_COLORS for pkt in transport2.written)


def test_protocol_error_disconnects_and_allows_usb_reconnect(tmp_path: Path) -> None:
    created: list[_MockTransport] = []

    class _FlakyTransport(_MockTransport):
        def __init__(self, fail_writes: bool) -> None:
            super().__init__(map_size=128)
            self._fail_writes = fail_writes

        def write(self, data: bytes) -> int:
            if self._fail_writes and data[3] == CMD_V2_SEND_DYNAMIC_COLORS:
                return -1
            return super().write(data)

    def factory(_path: str) -> _MockTransport:
        t = _FlakyTransport(fail_writes=(len(created) == 0))
        created.append(t)
        return t

    service = KeyboardService(
        config_dir=tmp_path,
        transport_factory=factory,
        endpoint_resolver=lambda _v, _p: "\\\\?\\HID#MOCK",
        keepalive_interval=60.0,
    )
    app = create_app(service=service)
    with TestClient(app) as client:
        res_fail = client.post("/api/rgb/direct", json={"led_colors": {"0": "#FF0000"}})
        assert res_fail.status_code == 503
        assert len(created) == 1
        assert created[0].closed is True

        res_ok = client.post("/api/rgb/direct", json={"led_colors": {"0": "#00FF00"}})
        assert res_ok.status_code == 200
        assert len(created) == 2


def test_corrupted_json_files_fall_back_safely(tmp_path: Path) -> None:
    (tmp_path / "state.json").write_text("{corrupt json", encoding="utf-8")
    (tmp_path / "presets.json").write_text("not-json", encoding="utf-8")
    (tmp_path / "keymap.json").write_text("[broken", encoding="utf-8")

    client, _transport = _make_client(tmp_path)
    with client:
        assert client.get("/api/state").json() == {}
        assert client.get("/api/presets").json() == {"presets": {}}
        assert len(client.get("/api/layout").json()["keys"]) == 87

    # Invalid payload types / bad hex in state.json should not crash restore_saved_state
    (tmp_path / "state.json").write_text(
        '{"mode": "direct", "led_colors": {"0": "BADHEX"}}', encoding="utf-8"
    )
    transport2 = _MockTransport(map_size=128)
    service2 = KeyboardService(
        config_dir=tmp_path,
        transport_factory=lambda _p: transport2,
        endpoint_resolver=lambda _v, _p: "\\\\?\\HID#MOCK",
        keepalive_interval=60.0,
    )
    assert service2.restore_saved_state() is False
    service2.shutdown()


def test_all_rgb_endpoints_return_503_on_protocol_error(tmp_path: Path) -> None:
    class _BrokenTransport(_MockTransport):
        def write(self, data: bytes) -> int:
            if data[3] != CMD_READ_CAPABILITIES:
                return -1
            return super().write(data)

    service = KeyboardService(
        config_dir=tmp_path,
        transport_factory=lambda _p: _BrokenTransport(),
        endpoint_resolver=lambda _v, _p: "\\\\?\\HID#MOCK",
        keepalive_interval=60.0,
    )
    app = create_app(service=service)
    with TestClient(app) as client:
        assert client.post("/api/rgb/direct", json={"led_colors": {"0": "#FF0000"}}).status_code == 503
        assert client.post("/api/rgb/custom", json={"led_colors": {"0": "#FF0000"}}).status_code == 503
        assert client.post("/api/rgb/mode", json={"mode": 6}).status_code == 503
        assert client.post("/api/rgb/test-index", json={"led_index": 0}).status_code == 503
        assert client.post("/api/rgb/reset").status_code == 503


def test_custom_colors_updates_saved_state_and_validation_errors(tmp_path: Path) -> None:
    client, _transport = _make_client(tmp_path)
    with client:
        assert client.post("/api/rgb/direct", json={"led_colors": {"0": "#00A8FF"}}).status_code == 200
        assert client.post("/api/rgb/custom", json={"led_colors": {"0": "#FF0000"}}).status_code == 200
        assert client.get("/api/state").json() == {"mode": "hardware"}

        assert client.post("/api/presets", json={"name": "   ", "colors": {}}).status_code == 400
        assert client.post("/api/keymap", json={"key_id": "NO_SUCH_KEY", "led_index": 0}).status_code == 400
        assert client.post("/api/keymap", json={"key_id": "ESC", "led_index": 200}).status_code == 400


def test_keepalive_and_concurrent_requests_are_thread_safe(tmp_path: Path) -> None:
    transport = _MockTransport(map_size=128)
    service = KeyboardService(
        config_dir=tmp_path,
        transport_factory=lambda _p: transport,
        endpoint_resolver=lambda _v, _p: "\\\\?\\HID#MOCK",
        keepalive_interval=0.02,
    )
    errors: list[Exception] = []

    def worker(idx: int) -> None:
        try:
            for _ in range(5):
                service.apply_direct_frame({idx % 10: "#00A8FF"}, persist_state=False)
                st = service.get_status()
                assert st["connected"] is True
        except Exception as exc:  # pragma: no cover - failure capture
            errors.append(exc)

    try:
        threads = [threading.Thread(target=worker, args=(i,)) for i in range(4)]
        for t in threads:
            t.start()
        for t in threads:
            t.join(timeout=5.0)
        assert not errors
    finally:
        service.shutdown()
