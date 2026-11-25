from __future__ import annotations

import logging
import os
import shutil
import tempfile
from pathlib import Path

from core.browser import BrowserSession
from core.capture import capture_frames
from core.config import RenderConfig, validate_config
from core.validator import validate_html
from services.video_service import encode_and_validate_video


class Renderer:
    def __init__(self, config: RenderConfig) -> None:
        self.config = config
        validate_config(config)
        self.logger = logging.getLogger("html_to_video.renderer")

    def render(self, html_path: Path, output_path: Path) -> Path:
        html_path = html_path.expanduser().resolve()
        output_path = output_path.expanduser().resolve()
        validate_html(html_path)
        if output_path.exists() and not self.config.overwrite:
            raise FileExistsError(
                f"El archivo ya existe y overwrite está desactivado: {output_path}"
            )
        if html_path == output_path:
            raise ValueError("La ruta HTML no puede ser también el archivo de salida.")
        output_path.parent.mkdir(parents=True, exist_ok=True)
        temp_root = self.config.temp_dir.resolve()
        temp_root.mkdir(parents=True, exist_ok=True)
        _check_disk_space(temp_root, self.config)
        _check_disk_space(output_path.parent, self.config)

        with tempfile.TemporaryDirectory(prefix="render_", dir=temp_root) as work_dir:
            frames_dir = Path(work_dir)
            self.logger.info("Renderizando %s hacia %s", html_path, output_path)
            with BrowserSession(self.config, self.logger) as browser:
                page = browser.new_page()
                try:
                    browser.load_html(page, html_path)
                    capture_frames(page, frames_dir, self.config, self.logger)
                finally:
                    page.context.close()
            fd, candidate_name = tempfile.mkstemp(
                prefix=f".{output_path.stem}_", suffix=".mp4", dir=output_path.parent
            )
            os.close(fd)
            candidate_path = Path(candidate_name)
            try:
                encode_and_validate_video(
                    frames_dir, candidate_path, self.config, self.logger
                )
                os.replace(candidate_path, output_path)
            finally:
                candidate_path.unlink(missing_ok=True)
        return output_path


def _check_disk_space(path: Path, config: RenderConfig) -> None:
    free = shutil.disk_usage(path).free
    # Reserve a conservative fraction of uncompressed frame size plus headroom.
    estimate = int(config.width * config.height * 3 * config.fps * config.duration * 0.15)
    required = estimate + 32 * 1024 * 1024
    if free < required:
        raise OSError(
            f"Espacio insuficiente para capturar fotogramas: "
            f"disponibles {free // (1024 * 1024)} MiB, estimados "
            f"{required // (1024 * 1024)} MiB."
        )
