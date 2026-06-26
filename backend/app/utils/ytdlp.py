"""yt-dlp wrapper for video download and metadata extraction."""

from __future__ import annotations

import asyncio
import re
from pathlib import Path
from typing import Callable, Optional, TypedDict

import yt_dlp
from loguru import logger

_ANSI_RE = re.compile(r"\x1b\[[0-9;]*m")


# ── typed return shapes ───────────────────────────────────────────────────────

class VideoInfo(TypedDict):
    title: str
    duration: float
    thumbnail_url: str
    available_subtitles: list[str]
    video_id: str


class DownloadResult(TypedDict):
    video_path: str
    subtitle_paths: list[str]
    title: str
    duration: float
    thumbnail: str
    video_id: str


# ── subtitle languages to fetch ───────────────────────────────────────────────

_SUBTITLE_LANGS = ["en", "ja", "ko", "zh", "ar", "de", "fr"]

_BASE_OPTS: dict = {
    "quiet": True,
    "no_warnings": True,
    "no_color": True,
}


# ── metadata extraction ───────────────────────────────────────────────────────

async def get_video_info(url: str) -> VideoInfo:
    """Extract video metadata without downloading."""

    def _extract() -> dict:
        with yt_dlp.YoutubeDL({**_BASE_OPTS, "skip_download": True}) as ydl:
            return ydl.extract_info(url, download=False)

    info = await asyncio.to_thread(_extract)

    available = sorted(
        set(list(info.get("subtitles", {}).keys()) + list(info.get("automatic_captions", {}).keys()))
    )

    return VideoInfo(
        title=info.get("title", "Unknown"),
        duration=float(info.get("duration") or 0),
        thumbnail_url=info.get("thumbnail", ""),
        available_subtitles=available,
        video_id=info.get("id", ""),
    )


# ── download ──────────────────────────────────────────────────────────────────

async def download_video(
    url: str,
    output_dir: Path,
    progress_callback: Optional[Callable[[float, str, str], None]] = None,
) -> DownloadResult:
    """Download video + subtitles to *output_dir*.

    Subtitles are fetched in a separate yt-dlp pass so a YouTube rate-limit
    (HTTP 429) on subtitle endpoints never aborts the video download.

    *progress_callback(percent, speed_str, eta_str)* is called on each progress
    hook fired by yt-dlp (runs on a thread-pool thread — must be thread-safe).
    """
    output_dir.mkdir(parents=True, exist_ok=True)

    def _progress_hook(d: dict) -> None:
        if d.get("status") != "downloading" or progress_callback is None:
            return
        downloaded = d.get("downloaded_bytes") or 0
        total = d.get("total_bytes") or d.get("total_bytes_estimate") or 0
        percent = (downloaded / total * 100.0) if total > 0 else 0.0
        speed = d.get("_speed_str", "N/A")
        eta = d.get("_eta_str", "N/A")
        try:
            progress_callback(percent, speed, eta)
        except Exception:
            pass

    # ── Phase 1: video + thumbnail (subtitle download intentionally excluded) ──
    video_opts: dict = {
        **_BASE_OPTS,
        "format": "bestvideo[ext=mp4]+bestaudio[ext=m4a]/best[ext=mp4]/mp4",
        "outtmpl": str(output_dir / "%(id)s.%(ext)s"),
        "writethumbnail": True,
        "progress_hooks": [_progress_hook],
        "postprocessors": [{"key": "FFmpegMetadata"}],
    }

    def _download_video() -> dict:
        with yt_dlp.YoutubeDL(video_opts) as ydl:
            info = ydl.extract_info(url, download=True)
            return ydl.sanitize_info(info)

    logger.info("Starting yt-dlp download: {}", url)
    info = await asyncio.to_thread(_download_video)
    vid_id: str = info.get("id", "unknown")
    logger.info("Video stream downloaded: {}", vid_id)

    # ── Phase 2: subtitles only (skip_download = don't re-fetch the video) ────
    sub_opts: dict = {
        **_BASE_OPTS,
        "skip_download": True,
        "writesubtitles": True,
        "writeautomaticsub": True,
        "subtitleslangs": _SUBTITLE_LANGS,
        "subtitlesformat": "vtt/srt/best",
        "outtmpl": str(output_dir / "%(id)s.%(ext)s"),
    }

    def _download_subs() -> None:
        with yt_dlp.YoutubeDL(sub_opts) as ydl:
            ydl.extract_info(url, download=True)

    try:
        await asyncio.to_thread(_download_subs)
    except Exception as exc:
        logger.warning(
            "Subtitle download failed (non-fatal, use Whisper to transcribe): {}",
            _ANSI_RE.sub("", str(exc)),
        )

    # ── Resolve paths ─────────────────────────────────────────────────────────

    video_path = ""
    for ext in ("mp4", "mkv", "webm", "avi"):
        candidate = output_dir / f"{vid_id}.{ext}"
        if candidate.exists():
            video_path = str(candidate)
            break

    subtitle_paths: list[str] = []
    for pat in (f"{vid_id}*.vtt", f"{vid_id}*.srt"):
        subtitle_paths.extend(str(p) for p in output_dir.glob(pat))

    thumbnail = ""
    for pat in (f"{vid_id}*.jpg", f"{vid_id}*.webp", f"{vid_id}*.png"):
        found = list(output_dir.glob(pat))
        if found:
            thumbnail = str(found[0])
            break

    logger.info("Download complete: {} — video: {}", vid_id, video_path)
    return DownloadResult(
        video_path=video_path,
        subtitle_paths=subtitle_paths,
        title=info.get("title", "Unknown"),
        duration=float(info.get("duration") or 0),
        thumbnail=thumbnail,
        video_id=vid_id,
    )
