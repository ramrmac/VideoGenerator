from __future__ import annotations

import logging
from dataclasses import dataclass
from pathlib import Path

from core.renderer import Renderer
from services.html_service import find_html_files


@dataclass
class BatchResult:
    succeeded: int = 0
    skipped: int = 0
    failed: int = 0


class BatchProcessor:
    def __init__(self, renderer: Renderer) -> None:
        self.renderer = renderer
        self.logger = logging.getLogger("html_to_video.batch")

    def process(self, input_dir: Path, output_dir: Path) -> BatchResult:
        input_dir = input_dir.expanduser().resolve()
        output_dir = output_dir.expanduser().resolve()
        if not input_dir.is_dir():
            raise NotADirectoryError(f"No existe la carpeta de entrada: {input_dir}")
        html_files = find_html_files(input_dir)
        if not html_files:
            raise ValueError(f"No se encontraron archivos .html en: {input_dir}")
        output_dir.mkdir(parents=True, exist_ok=True)
        result = BatchResult()
        total = len(html_files)
        for index, html_path in enumerate(html_files, start=1):
            relative = html_path.relative_to(input_dir).with_suffix(".mp4")
            output_path = output_dir / relative
            print(f"[{index}/{total}] {html_path.name}...", end=" ", flush=True)
            try:
                self.renderer.render(html_path, output_path)
            except FileExistsError as exc:
                result.skipped += 1
                self.logger.warning("%s", exc)
                print("omitido (ya existe)")
            except Exception:
                result.failed += 1
                self.logger.exception("Falló el procesamiento de %s", html_path)
                print("error (consulta logs/html_to_video.log)")
            else:
                result.succeeded += 1
                print("correcto")
        return result
