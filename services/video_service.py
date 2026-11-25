import logging
from pathlib import Path

from core.config import RenderConfig
from core.encoder import encode_video, validate_video


def encode_and_validate_video(
    frames_dir: Path,
    output_path: Path,
    config: RenderConfig,
    logger: logging.Logger,
) -> None:
    ffmpeg = encode_video(frames_dir, output_path, config, logger)
    validate_video(ffmpeg, output_path, config, logger)
