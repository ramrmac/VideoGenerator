from __future__ import annotations

import argparse
import logging
import sys
import webbrowser
from pathlib import Path

from core.batch_processor import BatchProcessor
from core.config import load_config
from core.renderer import Renderer
from services.logging_service import configure_logging


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description="Renderiza animaciones HTML a video MP4 usando Chromium y FFmpeg."
    )
    parser.add_argument("--config", type=Path, default=Path("config/settings.json"))
    parser.add_argument("--input", type=Path, help="Archivo HTML para renderizar.")
    parser.add_argument("--output", type=Path, help="Archivo de video de salida.")
    parser.add_argument("--batch", action="store_true", help="Procesa una carpeta.")
    parser.add_argument("--input-dir", type=Path, help="Carpeta con archivos HTML.")
    parser.add_argument("--output-dir", type=Path, help="Carpeta de videos generados.")
    parser.add_argument(
        "--resolution",
        choices=("vertical", "horizontal", "square"),
        help="Formato de video.",
    )
    parser.add_argument("--fps", type=int, help="Fotogramas por segundo (30 o 60).")
    parser.add_argument("--duration", type=float, help="Duración en segundos.")
    parser.add_argument(
        "--start-time", type=float, help="Tiempo de la animación donde inicia la captura."
    )
    parser.add_argument("--crf", type=int, help="Calidad H.264 (menor es mejor).")
    parser.add_argument("--codec", help="Códec de video FFmpeg.")
    parser.add_argument("--bitrate", help="Bitrate opcional, por ejemplo 8M.")
    parser.add_argument("--audio", type=Path, help="Archivo de audio opcional.")
    parser.add_argument(
        "--overwrite", action="store_true", help="Permite reemplazar videos existentes."
    )
    parser.add_argument(
        "--open-output",
        action="store_true",
        help="Abre la carpeta de salida al finalizar.",
    )
    return parser


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    config = load_config(args.config)
    configure_logging(Path(config.log_dir))
    logger = logging.getLogger(__name__)

    if args.resolution:
        width, height = config.resolutions[args.resolution]
        config.width, config.height = width, height
    for arg_name in ("fps", "duration", "start_time", "crf", "codec", "bitrate"):
        value = getattr(args, arg_name)
        if value is not None:
            setattr(config, arg_name, value)
    if args.audio is not None:
        config.audio = args.audio
    if args.overwrite:
        config.overwrite = True

    try:
        if args.batch:
            input_dir = args.input_dir or config.input_dir
            output_dir = args.output_dir or config.output_dir
            result = BatchProcessor(Renderer(config)).process(input_dir, output_dir)
            print(
                f"\nResumen: {result.succeeded} correcto(s), "
                f"{result.skipped} omitido(s), {result.failed} error(es)."
            )
            target_dir = output_dir
            exit_code = 1 if result.failed else 0
        else:
            if args.input is None:
                raise ValueError("Indica --input o ejecuta el modo --batch.")
            output = args.output or (config.output_dir / f"{args.input.stem}.mp4")
            Renderer(config).render(args.input, output)
            print(f"Video generado: {output}")
            target_dir = output.parent
            exit_code = 0
    except (ValueError, OSError, RuntimeError) as exc:
        logger.error("%s", exc)
        print(f"Error: {exc}", file=sys.stderr)
        return 1

    if args.open_output and target_dir.exists():
        webbrowser.open(target_dir.resolve().as_uri())
    return exit_code


if __name__ == "__main__":
    raise SystemExit(main())
