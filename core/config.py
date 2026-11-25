from __future__ import annotations

import json
import math
from dataclasses import dataclass
from pathlib import Path
from typing import Any


@dataclass
class RenderConfig:
    width: int
    height: int
    device_scale_factor: float
    resolutions: dict[str, tuple[int, int]]
    fps: int
    duration: float
    start_time: float
    format: str
    codec: str
    crf: int
    preset: str
    bitrate: str | None
    pixel_format: str
    faststart: bool
    audio: Path | None
    input_dir: Path
    output_dir: Path
    temp_dir: Path
    log_dir: Path
    resource_timeout_ms: int
    render_timeout_seconds: int
    capture_mode: str
    overwrite: bool


def _project_path(value: str | None, base: Path) -> Path | None:
    if value is None:
        return None
    path = Path(value).expanduser()
    return path if path.is_absolute() else base / path


def _required_path(value: str, base: Path) -> Path:
    path = _project_path(value, base)
    if path is None:
        raise ValueError("Se requiere una ruta de directorio.")
    return path


def load_config(path: Path) -> RenderConfig:
    config_path = path.expanduser().resolve()
    try:
        raw: dict[str, Any] = json.loads(config_path.read_text(encoding="utf-8"))
    except FileNotFoundError as exc:
        raise ValueError(f"No se encontró el archivo de configuración: {config_path}") from exc
    except json.JSONDecodeError as exc:
        raise ValueError(f"JSON de configuración inválido: {exc}") from exc

    base = config_path.parent.parent
    resolution_key = raw.get("resolution", "vertical")
    raw_resolutions = raw.get("resolutions", {})
    if resolution_key not in raw_resolutions:
        raise ValueError(f"Resolución desconocida en configuración: {resolution_key}")
    resolutions = {
        key: (int(value[0]), int(value[1]))
        for key, value in raw_resolutions.items()
        if len(value) == 2 and int(value[0]) > 0 and int(value[1]) > 0
    }
    width, height = resolutions[resolution_key]

    cfg = RenderConfig(
        width=width,
        height=height,
        device_scale_factor=float(raw.get("device_scale_factor", 1)),
        resolutions=resolutions,
        fps=int(raw.get("fps", 30)),
        duration=float(raw.get("duration", 10)),
        start_time=float(raw.get("start_time", 0)),
        format=str(raw.get("format", "mp4")),
        codec=str(raw.get("codec", "libx264")),
        crf=int(raw.get("crf", 18)),
        preset=str(raw.get("preset", "medium")),
        bitrate=raw.get("bitrate"),
        pixel_format=str(raw.get("pixel_format", "yuv420p")),
        faststart=bool(raw.get("faststart", True)),
        audio=_project_path(raw.get("audio"), base),
        input_dir=_required_path(raw.get("input_dir", "input/animations"), base),
        output_dir=_required_path(raw.get("output_dir", "output/videos"), base),
        temp_dir=_required_path(raw.get("temp_dir", "output/temp"), base),
        log_dir=_required_path(raw.get("log_dir", "logs"), base),
        resource_timeout_ms=int(raw.get("resource_timeout_ms", 30000)),
        render_timeout_seconds=int(raw.get("render_timeout_seconds", 300)),
        capture_mode=str(raw.get("capture_mode", "screenshot_sequence")),
        overwrite=bool(raw.get("overwrite", False)),
    )
    validate_config(cfg)
    return cfg


def validate_config(cfg: RenderConfig) -> None:
    if cfg.fps not in (30, 60):
        raise ValueError("FPS debe ser 30 o 60.")
    if not math.isfinite(cfg.duration) or cfg.duration < 1 / cfg.fps or cfg.duration > 3600:
        raise ValueError(
            "La duración debe ser de al menos un fotograma y no superar 3600 segundos."
        )
    if not math.isfinite(cfg.start_time) or cfg.start_time < 0:
        raise ValueError("El tiempo de inicio no puede ser negativo.")
    if cfg.width <= 0 or cfg.height <= 0 or cfg.width % 2 or cfg.height % 2:
        raise ValueError("El ancho y alto deben ser positivos y pares para yuv420p.")
    if not math.isfinite(cfg.device_scale_factor) or cfg.device_scale_factor <= 0:
        raise ValueError("La escala de visualización debe ser positiva.")
    if not 0 <= cfg.crf <= 51:
        raise ValueError("CRF debe estar entre 0 y 51.")
    if cfg.format.lower() != "mp4":
        raise ValueError("El único formato de salida soportado actualmente es MP4.")
    if cfg.capture_mode != "screenshot_sequence":
        raise ValueError("El modo de captura soportado es screenshot_sequence.")
    if cfg.resource_timeout_ms <= 0 or cfg.render_timeout_seconds <= 0:
        raise ValueError("Los tiempos de espera deben ser positivos.")
