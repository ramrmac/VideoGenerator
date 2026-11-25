from __future__ import annotations

import logging
import time
from collections.abc import Callable
from pathlib import Path

from playwright.sync_api import Page

from core.config import RenderConfig


def capture_frames(
    page: Page,
    destination: Path,
    config: RenderConfig,
    logger: logging.Logger,
    progress: Callable[[int, int], None] | None = None,
) -> int:
    frame_count = round(config.duration * config.fps)
    interval_ms = 1000 / config.fps
    start = time.monotonic()
    for index in range(frame_count):
        if time.monotonic() - start > config.render_timeout_seconds:
            raise TimeoutError(
                f"Captura excedió {config.render_timeout_seconds} segundos "
                f"en el fotograma {index + 1}/{frame_count}."
            )
        frame_path = destination / f"frame_{index:06d}.png"
        try:
            page.screenshot(path=str(frame_path), animations="allow")
        except Exception as exc:
            raise RuntimeError(f"Falló la captura del fotograma {index}: {exc}") from exc
        if progress is not None:
            progress(index + 1, frame_count)
        if index + 1 < frame_count:
            try:
                page.clock.run_for(interval_ms)
            except Exception as exc:
                raise RuntimeError(
                    "No se pudo avanzar el reloj virtual de Chromium. "
                    "Actualiza Playwright a una versión compatible."
                ) from exc
    logger.info("Capturados %d fotogramas a %d FPS.", frame_count, config.fps)
    return frame_count
