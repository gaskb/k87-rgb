"""FastAPI application serving the local K87 RGB Studio web UI and REST API."""

from __future__ import annotations

from contextlib import asynccontextmanager
from pathlib import Path
from typing import Any

from fastapi import FastAPI, HTTPException
from fastapi.responses import FileResponse, RedirectResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field

from k87_rgb import __version__
from k87_rgb.protocol import EVisionProtocolError
from k87_rgb.rgb_controller import EVisionMode, MAX_BRIGHTNESS
from k87_rgb.web.service import KeyboardService

STATIC_DIR = Path(__file__).parent / "static"


class DirectFrameRequest(BaseModel):
    led_colors: dict[int, str] = Field(default_factory=dict)
    background: str = "#000000"


class CustomSaveRequest(BaseModel):
    led_colors: dict[int, str] = Field(default_factory=dict)
    background: str = "#000000"
    colorset: int = Field(default=0, ge=0, le=9)
    brightness: int = Field(default=MAX_BRIGHTNESS, ge=0, le=MAX_BRIGHTNESS)


class HardwareModeRequest(BaseModel):
    mode: int
    color: str = "#00A8FF"
    brightness: int = Field(default=MAX_BRIGHTNESS, ge=0, le=MAX_BRIGHTNESS)
    speed: int = Field(default=2, ge=0, le=5)
    direction: int = Field(default=0, ge=0, le=255)
    random_colors: bool = False


class TestIndexRequest(BaseModel):
    led_index: int = Field(ge=0, le=255)
    color: str = "#FF3366"


class KeymapOverrideRequest(BaseModel):
    key_id: str
    led_index: int = Field(ge=0, le=255)


class PresetRequest(BaseModel):
    name: str
    colors: dict[str, str] = Field(default_factory=dict)


def create_app(
    service: KeyboardService | None = None,
    restore_on_start: bool = False,
) -> FastAPI:
    """Create and configure the local K87 RGB Studio FastAPI application."""
    kb_service = service or KeyboardService()

    @asynccontextmanager
    async def lifespan(_app: FastAPI):
        if restore_on_start:
            kb_service.restore_saved_state()
        yield
        kb_service.shutdown()

    app = FastAPI(
        title="K87 RGB Studio",
        version=__version__,
        lifespan=lifespan,
    )

    if STATIC_DIR.exists():
        app.mount("/static", StaticFiles(directory=STATIC_DIR), name="static")

    @app.get("/", include_in_schema=False)
    def serve_index() -> FileResponse:
        return FileResponse(STATIC_DIR / "index.html")

    @app.get("/favicon.ico", include_in_schema=False)
    def favicon_redirect() -> RedirectResponse:
        return RedirectResponse(url="/static/favicon.svg")

    @app.get("/api/status")
    def api_status() -> dict[str, Any]:
        return kb_service.get_status()

    @app.get("/api/layout")
    def api_layout() -> dict[str, Any]:
        return {
            "keys": kb_service.get_layout(),
            "modes": [{"id": int(m), "name": m.name.replace("_", " ").title()} for m in EVisionMode],
        }

    @app.post("/api/rgb/direct")
    def api_direct(req: DirectFrameRequest) -> dict[str, Any]:
        try:
            slots = kb_service.apply_direct_frame(req.led_colors, background_hex=req.background)
            return {"ok": True, "slots": slots, "direct_active": True}
        except ValueError as exc:
            raise HTTPException(status_code=400, detail=str(exc)) from exc
        except EVisionProtocolError as exc:
            raise HTTPException(status_code=503, detail=str(exc)) from exc

    @app.post("/api/rgb/custom")
    def api_custom(req: CustomSaveRequest) -> dict[str, Any]:
        try:
            slots = kb_service.save_custom_colors(
                req.led_colors,
                colorset=req.colorset,
                background_hex=req.background,
                brightness=req.brightness,
            )
            return {"ok": True, "slots": slots, "colorset": req.colorset}
        except ValueError as exc:
            raise HTTPException(status_code=400, detail=str(exc)) from exc
        except EVisionProtocolError as exc:
            raise HTTPException(status_code=503, detail=str(exc)) from exc

    @app.post("/api/rgb/mode")
    def api_mode(req: HardwareModeRequest) -> dict[str, Any]:
        try:
            kb_service.apply_hardware_mode(
                mode_value=req.mode,
                color_hex=req.color,
                brightness=req.brightness,
                speed=req.speed,
                direction=req.direction,
                random_colors=req.random_colors,
            )
            return {"ok": True, "mode": req.mode}
        except ValueError as exc:
            raise HTTPException(status_code=400, detail=str(exc)) from exc
        except EVisionProtocolError as exc:
            raise HTTPException(status_code=503, detail=str(exc)) from exc

    @app.post("/api/rgb/test-index")
    def api_test_index(req: TestIndexRequest) -> dict[str, Any]:
        try:
            slots = kb_service.test_single_index(req.led_index, color_hex=req.color)
            return {"ok": True, "led_index": req.led_index, "slots": slots}
        except ValueError as exc:
            raise HTTPException(status_code=400, detail=str(exc)) from exc
        except EVisionProtocolError as exc:
            raise HTTPException(status_code=503, detail=str(exc)) from exc

    @app.post("/api/rgb/reset")
    def api_reset() -> dict[str, Any]:
        try:
            kb_service.reset_direct()
            return {"ok": True, "direct_active": False}
        except EVisionProtocolError as exc:
            raise HTTPException(status_code=503, detail=str(exc)) from exc

    @app.post("/api/keymap")
    def api_keymap(req: KeymapOverrideRequest) -> dict[str, Any]:
        try:
            overrides = kb_service.update_keymap_override(req.key_id, req.led_index)
            return {"ok": True, "overrides": overrides}
        except ValueError as exc:
            raise HTTPException(status_code=400, detail=str(exc)) from exc

    @app.get("/api/presets")
    def api_list_presets() -> dict[str, Any]:
        return {"presets": kb_service.list_presets()}

    @app.get("/api/state")
    def api_state() -> dict[str, Any]:
        return kb_service.get_saved_state()

    @app.post("/api/presets")
    def api_save_preset(req: PresetRequest) -> dict[str, Any]:
        try:
            presets = kb_service.save_preset(req.name, req.colors)
            return {"ok": True, "presets": presets}
        except ValueError as exc:
            raise HTTPException(status_code=400, detail=str(exc)) from exc

    @app.delete("/api/presets/{name}")
    def api_delete_preset(name: str) -> dict[str, Any]:
        presets = kb_service.delete_preset(name)
        return {"ok": True, "presets": presets}

    return app
