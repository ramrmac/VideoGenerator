from __future__ import annotations

import logging
import os
import re
import shutil
import subprocess
from pathlib import Path

import imageio_ffmpeg

from core.config import RenderConfig


def find_ffmpeg() -> str:
    executable = shutil.which("ffmpeg")
    return executable or imageio_ffmpeg.get_ffmpeg_exe()


def encode_video(
    frames_dir: Path,
    output_path: Path,
    config: RenderConfig,
    logger: logging.Logger,
) -> str:
    output_path.parent.mkdir(parents=True, exist_ok=True)
    ffmpeg = find_ffmpeg()
    command = [
        ffmpeg,
        "-hide_banner",
        "-loglevel",
        "error",
        "-y",
        "-framerate",
        str(config.fps),
        "-i",
        str(frames_dir / "frame_%06d.png"),
    ]
    audio = config.audio
    if audio is not None:
        if not audio.is_file():
            raise FileNotFoundError(f"No se encontró el archivo de audio: {audio}")
        command.extend(["-i", str(audio)])
    command.extend(
        [
            "-t",
            f"{config.duration:.6f}",
            "-frames:v",
            str(round(config.duration * config.fps)),
            "-c:v",
            config.codec,
        ]
    )
    if config.bitrate:
        command.extend(["-b:v", config.bitrate])
    elif config.codec == "libx264":
        command.extend(["-crf", str(config.crf), "-preset", config.preset])
    command.extend(["-pix_fmt", config.pixel_format])
    if audio is not None:
        command.extend(["-c:a", "aac"])
    if config.faststart:
        command.extend(["-movflags", "+faststart"])
    command.append(str(output_path))
    try:
        completed = subprocess.run(
            command,
            check=False,
            capture_output=True,
            text=True,
            timeout=config.render_timeout_seconds,
        )
    except subprocess.TimeoutExpired as exc:
        raise TimeoutError("FFmpeg excedió el tiempo máximo de codificación.") from exc
    if completed.returncode != 0:
        detail = (completed.stderr or completed.stdout).strip()
        raise RuntimeError(f"FFmpeg no pudo codificar el video: {detail}")
    logger.info("Video codificado con %s: %s", Path(ffmpeg).name, output_path)
    return ffmpeg


def validate_video(
    ffmpeg: str,
    output_path: Path,
    config: RenderConfig,
    logger: logging.Logger,
) -> None:
    if not output_path.is_file() or output_path.stat().st_size == 0:
        raise RuntimeError(f"El video no existe o está vacío: {output_path}")
    ffprobe = shutil.which("ffprobe")
    if ffprobe:
        command = [
            ffprobe,
            "-v",
            "error",
            "-select_streams",
            "v:0",
            "-show_entries",
            "stream=width,height,avg_frame_rate",
            "-show_entries",
            "format=duration",
            "-of",
            "default=noprint_wrappers=1",
            str(output_path),
        ]
        result = subprocess.run(command, capture_output=True, text=True, timeout=30)
        if result.returncode != 0:
            raise RuntimeError(f"ffprobe no pudo leer el video: {result.stderr.strip()}")
        values = dict(
            line.split("=", 1) for line in result.stdout.splitlines() if "=" in line
        )
        width, height = int(values["width"]), int(values["height"])
        numerator, denominator = map(int, values["avg_frame_rate"].split("/"))
        actual_fps = numerator / denominator
        duration = float(values["duration"])
        if (width, height) != (config.width, config.height):
            raise RuntimeError(f"Resolución inesperada en el MP4: {width}x{height}.")
        if abs(actual_fps - config.fps) > 0.01:
            raise RuntimeError(f"FPS inesperados en el MP4: {actual_fps:g}.")
        if abs(duration - config.duration) > 1 / config.fps:
            raise RuntimeError(f"Duración inesperada en el MP4: {duration:.3f}s.")
    else:
        _validate_with_ffmpeg(ffmpeg, output_path, config)
    decode = subprocess.run(
        [ffmpeg, "-v", "error", "-i", str(output_path), "-f", "null", os.devnull],
        capture_output=True,
        text=True,
        timeout=config.render_timeout_seconds,
    )
    if decode.returncode != 0:
        raise RuntimeError(f"El MP4 no se puede decodificar: {decode.stderr.strip()}")
    logger.info("MP4 validado: dimensiones, duración, FPS y decodificación correctos.")


def _validate_with_ffmpeg(ffmpeg: str, video: Path, config: RenderConfig) -> None:
    result = subprocess.run(
        [ffmpeg, "-hide_banner", "-i", str(video), "-f", "null", os.devnull],
        capture_output=True,
        text=True,
        timeout=30,
    )
    details = result.stderr
    size_match = re.search(r"(\d{2,5})x(\d{2,5})", details)
    fps_match = re.search(r"(\d+(?:\.\d+)?) fps", details)
    duration_match = re.search(r"Duration: (\d+):(\d+):(\d+(?:\.\d+)?)", details)
    if not (size_match and fps_match and duration_match):
        raise RuntimeError(
            "No se pudo inspeccionar el MP4; instala ffprobe junto a FFmpeg "
            "para validar sus metadatos."
        )
    width, height = map(int, size_match.groups())
    duration_hours, duration_minutes, duration_seconds = duration_match.groups()
    duration = int(duration_hours) * 3600 + int(duration_minutes) * 60 + float(duration_seconds)
    if (width, height) != (config.width, config.height):
        raise RuntimeError(f"Resolución inesperada en el MP4: {width}x{height}.")
    if abs(float(fps_match.group(1)) - config.fps) > 0.01:
        raise RuntimeError(f"FPS inesperados en el MP4: {fps_match.group(1)}.")
    if abs(duration - config.duration) > 1 / config.fps:
        raise RuntimeError(f"Duración inesperada en el MP4: {duration:.3f}s.")
