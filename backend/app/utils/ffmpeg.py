"""FFmpeg / FFprobe async subprocess wrappers."""

from __future__ import annotations

import asyncio
import json
import shutil
from pathlib import Path

from loguru import logger


# ── availability checks ───────────────────────────────────────────────────────

def ffmpeg_available() -> bool:
    return shutil.which("ffmpeg") is not None


def ffprobe_available() -> bool:
    return shutil.which("ffprobe") is not None


async def check_ffmpeg_installed() -> bool:
    """Async-friendly check: runs `ffmpeg -version` and verifies exit code."""
    try:
        proc = await asyncio.create_subprocess_exec(
            "ffmpeg", "-version",
            stdout=asyncio.subprocess.DEVNULL,
            stderr=asyncio.subprocess.DEVNULL,
        )
        await proc.wait()
        return proc.returncode == 0
    except FileNotFoundError:
        return False


# ── audio extraction ──────────────────────────────────────────────────────────

async def extract_audio(
    video_path: Path,
    output_path: Path,
    format: str = "wav",
    sample_rate: int = 16000,
    channels: int = 1,
) -> Path:
    """Extract audio track from *video_path*.

    Defaults produce a 16 kHz mono WAV suitable for Whisper transcription.
    """
    output_path.parent.mkdir(parents=True, exist_ok=True)
    cmd = [
        "ffmpeg", "-y",
        "-i", str(video_path),
        "-vn",
        "-ar", str(sample_rate),
        "-ac", str(channels),
        "-f", format,
        str(output_path),
    ]
    logger.debug("extract_audio: {}", " ".join(cmd))
    proc = await asyncio.create_subprocess_exec(
        *cmd,
        stdout=asyncio.subprocess.PIPE,
        stderr=asyncio.subprocess.PIPE,
    )
    _, stderr = await proc.communicate()
    if proc.returncode != 0:
        raise RuntimeError(f"ffmpeg extract_audio failed: {stderr.decode(errors='replace')}")
    return output_path


# ── duration ──────────────────────────────────────────────────────────────────

async def get_video_duration(video_path: Path) -> float:
    """Return video duration in seconds using ffprobe."""
    cmd = [
        "ffprobe", "-v", "error",
        "-show_entries", "format=duration",
        "-of", "default=noprint_wrappers=1:nokey=1",
        str(video_path),
    ]
    proc = await asyncio.create_subprocess_exec(
        *cmd,
        stdout=asyncio.subprocess.PIPE,
        stderr=asyncio.subprocess.PIPE,
    )
    stdout, stderr = await proc.communicate()
    if proc.returncode != 0:
        raise RuntimeError(f"ffprobe get_video_duration failed: {stderr.decode(errors='replace')}")
    text = stdout.decode().strip()
    try:
        return float(text)
    except ValueError:
        raise RuntimeError(f"ffprobe returned non-numeric duration: {text!r}")


# ── video metadata ────────────────────────────────────────────────────────────

async def get_video_metadata(video_path: Path) -> dict:
    """Return a dict with duration, width, height, codec via ffprobe JSON output."""
    cmd = [
        "ffprobe", "-v", "error",
        "-print_format", "json",
        "-show_streams", "-show_format",
        str(video_path),
    ]
    proc = await asyncio.create_subprocess_exec(
        *cmd,
        stdout=asyncio.subprocess.PIPE,
        stderr=asyncio.subprocess.PIPE,
    )
    stdout, stderr = await proc.communicate()
    if proc.returncode != 0:
        raise RuntimeError(f"ffprobe get_video_metadata failed: {stderr.decode(errors='replace')}")
    return json.loads(stdout.decode())


# ── thumbnail extraction ──────────────────────────────────────────────────────

async def extract_thumbnail(
    video_path: Path,
    output_path: Path,
    time: float = 5.0,
    width: int = 480,
) -> Path:
    """Extract a single JPEG frame from the video at *time* seconds."""
    output_path.parent.mkdir(parents=True, exist_ok=True)
    cmd = [
        "ffmpeg", "-y",
        "-ss", str(time),
        "-i", str(video_path),
        "-vframes", "1",
        "-vf", f"scale={width}:-1",
        "-q:v", "3",
        str(output_path),
    ]
    logger.debug("extract_thumbnail: {}", " ".join(cmd))
    proc = await asyncio.create_subprocess_exec(
        *cmd,
        stdout=asyncio.subprocess.PIPE,
        stderr=asyncio.subprocess.PIPE,
    )
    _, stderr = await proc.communicate()
    if proc.returncode != 0:
        raise RuntimeError(f"ffmpeg extract_thumbnail failed: {stderr.decode(errors='replace')}")
    return output_path


# back-compat alias
generate_thumbnail = extract_thumbnail
