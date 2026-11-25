from __future__ import annotations

import logging
import shutil
import subprocess
from pathlib import Path

import imageio_ffmpeg
import pytest

from core.config import load_config, validate_config
from core.renderer import Renderer
from core.validator import validate_html

ROOT = Path(__file__).resolve().parents[1]
FIXTURES = ROOT / "tests" / "fixtures"


def small_config(tmp_path: Path):
    config = load_config(ROOT / "config" / "settings.json")
    config.width = 320
    config.height = 240
    config.duration = 1
    config.output_dir = tmp_path / "videos"
    config.temp_dir = tmp_path / "temp"
    config.log_dir = tmp_path / "logs"
    return config


def test_default_config_and_validation():
    config = load_config(ROOT / "config" / "settings.json")
    assert (config.width, config.height, config.fps) == (1080, 1920, 30)
    assert config.duration == 20
    config.fps = 24
    with pytest.raises(ValueError, match="FPS"):
        validate_config(config)


def test_html_validation_rejects_empty_file(tmp_path: Path):
    empty = tmp_path / "empty.html"
    empty.write_text("  ", encoding="utf-8")
    with pytest.raises(ValueError, match="vacío"):
        validate_html(empty)


@pytest.mark.parametrize(
    "fixture",
    [
        "css_animation.html",
        "javascript_animation.html",
        "svg_animation.html",
        "canvas_animation.html",
        "transition_animation.html",
        "text_animation.html",
        "duration.html",
    ],
)
def test_render_creates_valid_non_black_mp4(tmp_path: Path, fixture: str):
    config = small_config(tmp_path)
    if fixture == "duration.html":
        config.start_time = 0.5
    output = tmp_path / "videos" / f"{fixture}.mp4"
    Renderer(config).render(FIXTURES / fixture, output)
    assert output.is_file() and output.stat().st_size > 1000

    ffmpeg = shutil.which("ffmpeg") or imageio_ffmpeg.get_ffmpeg_exe()
    decoded = subprocess.run(
        [
            ffmpeg,
            "-v",
            "error",
            "-i",
            str(output),
            "-frames:v",
            "1",
            "-f",
            "rawvideo",
            "-pix_fmt",
            "rgb24",
            "-",
        ],
        capture_output=True,
        check=True,
        timeout=30,
    )
    pixels = decoded.stdout
    assert len(pixels) == 320 * 240 * 3
    assert sum(pixels) / len(pixels) > 10


def test_render_rejects_existing_output(tmp_path: Path):
    config = small_config(tmp_path)
    output = tmp_path / "already.mp4"
    output.write_bytes(b"do not replace")
    with pytest.raises(FileExistsError, match="ya existe"):
        Renderer(config).render(FIXTURES / "css_animation.html", output)
    assert output.read_bytes() == b"do not replace"


@pytest.mark.integration
def test_full_cycle_duration_does_not_restart_before_video_ends(tmp_path: Path):
    config = small_config(tmp_path)
    config.duration = 20
    output = tmp_path / "videos" / "full-cycle.mp4"
    Renderer(config).render(FIXTURES / "cycle_20_seconds.html", output)

    ffmpeg = shutil.which("ffmpeg") or imageio_ffmpeg.get_ffmpeg_exe()
    sampled_frames = subprocess.run(
        [
            ffmpeg,
            "-i",
            str(output),
            "-vf",
            "scale=1:1",
            "-f",
            "rawvideo",
            "-pix_fmt",
            "rgb24",
            "-",
        ],
        capture_output=True,
        check=True,
        timeout=30,
    ).stdout
    red_levels = sampled_frames[0::3]
    assert len(red_levels) == 20 * config.fps
    assert 50 < red_levels[150] < 80
    assert 115 < red_levels[300] < 145
    assert 180 < red_levels[450] < 210
    restarts = [
        index
        for index in range(1, len(red_levels))
        if red_levels[index - 1] - red_levels[index] > 30
    ]
    assert len(restarts) == 1
    assert restarts[0] > len(red_levels) * 0.95


def test_batch_continues_after_invalid_html(tmp_path: Path):
    from core.batch_processor import BatchProcessor

    source = tmp_path / "source"
    source.mkdir()
    (source / "01-bad.html").write_text("", encoding="utf-8")
    shutil.copyfile(FIXTURES / "css_animation.html", source / "02-good.html")
    nested = source / "nested"
    nested.mkdir()
    shutil.copyfile(FIXTURES / "duration.html", nested / "03-good.html")
    result = BatchProcessor(Renderer(small_config(tmp_path))).process(
        source, tmp_path / "videos"
    )
    assert (result.failed, result.succeeded, result.skipped) == (1, 2, 0)
    assert (tmp_path / "videos" / "02-good.mp4").is_file()
    assert (tmp_path / "videos" / "nested" / "03-good.mp4").is_file()


@pytest.mark.integration
def test_vertical_render_keeps_requested_dimensions(tmp_path: Path):
    config = small_config(tmp_path)
    config.width, config.height = 1080, 1920
    config.duration = 1 / config.fps
    output = tmp_path / "vertical.mp4"
    Renderer(config).render(FIXTURES / "vertical.html", output)
    ffmpeg = shutil.which("ffmpeg") or imageio_ffmpeg.get_ffmpeg_exe()
    metadata = subprocess.run(
        [ffmpeg, "-hide_banner", "-i", str(output), "-f", "null", "-"],
        capture_output=True,
        text=True,
        timeout=30,
    ).stderr
    assert "1080x1920" in metadata


