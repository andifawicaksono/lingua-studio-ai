"""Video import, download, and management service."""

from __future__ import annotations

import asyncio
import shutil
from pathlib import Path
from typing import Optional
from uuid import uuid4

from loguru import logger
from sqlalchemy import select

from app.config import get_settings
from app.database.connection import get_session_factory
from app.models.video import Video
from app.utils.ffmpeg import extract_thumbnail, get_video_duration
from app.utils.ytdlp import _ANSI_RE, download_video as ytdlp_download

cfg = get_settings()

# ── in-memory progress registry ──────────────────────────────────────────────
# Maps video_id → {"percent": float, "speed": str, "eta": str, "status": str}

_progress: dict[str, dict] = {}
_background_tasks: set[asyncio.Task] = set()


def get_download_progress(video_id: str) -> Optional[dict]:
    return _progress.get(video_id)


def clear_download_progress(video_id: str) -> None:
    _progress.pop(video_id, None)


# ── local import ──────────────────────────────────────────────────────────────

async def import_local(file_path: str, title: Optional[str] = None) -> Video:
    """Copy a local video file into the app media store and create a DB record."""
    src = Path(file_path)
    if not src.exists():
        raise FileNotFoundError(f"File not found: {file_path}")

    video_id = str(uuid4())
    dest_dir = Path(cfg.VIDEOS_DIR) / video_id
    dest_dir.mkdir(parents=True, exist_ok=True)
    dest_file = dest_dir / src.name

    logger.info("Importing local video {} → {}", src, dest_file)
    await asyncio.to_thread(shutil.copy2, str(src), str(dest_file))

    try:
        duration_seconds = await get_video_duration(dest_file)
    except Exception:
        duration_seconds = None

    file_size_bytes = dest_file.stat().st_size

    thumb_path = dest_dir / "thumbnail.jpg"
    try:
        ts = min(5.0, (duration_seconds or 10.0) * 0.1)
        await extract_thumbnail(dest_file, thumb_path, time=ts)
    except Exception as exc:
        logger.warning("Thumbnail extraction failed: {}", exc)

    factory = get_session_factory()
    async with factory() as session:
        video = Video(
            id=video_id,
            title=title or src.stem,
            local_path=str(dest_file),
            file_size_bytes=file_size_bytes,
            duration_seconds=duration_seconds,
            source_type="local",
            status="ready",
            thumbnail_path=str(thumb_path) if thumb_path.exists() else None,
        )
        session.add(video)
        await session.commit()
        await session.refresh(video)

    logger.info("Video imported: {}", video_id)
    return video


# ── YouTube download ──────────────────────────────────────────────────────────

async def start_download(url: str, title_override: Optional[str] = None) -> str:
    """Begin an async background download. Returns the video_id immediately."""
    video_id = str(uuid4())
    _progress[video_id] = {"percent": 0.0, "speed": "—", "eta": "—", "status": "pending"}
    task = asyncio.create_task(_download_task(video_id, url, title_override))
    _background_tasks.add(task)
    task.add_done_callback(_background_tasks.discard)
    await asyncio.sleep(0)  # yield to let the task start
    return video_id


async def _download_task(
    video_id: str,
    url: str,
    title_override: Optional[str],
) -> None:
    dest_dir = Path(cfg.VIDEOS_DIR) / video_id
    dest_dir.mkdir(parents=True, exist_ok=True)

    def _on_progress(percent: float, speed: str, eta: str) -> None:
        _progress[video_id] = {
            "percent": percent,
            "speed": speed,
            "eta": eta,
            "status": "downloading",
        }

    try:
        _progress[video_id]["status"] = "downloading"
        result = await ytdlp_download(url, dest_dir, progress_callback=_on_progress)

        video_path = Path(result["video_path"]) if result["video_path"] else None
        if not video_path or not video_path.exists():
            raise RuntimeError("Downloaded file not found on disk")

        try:
            duration_seconds = await get_video_duration(video_path)
        except Exception:
            duration_seconds = float(result.get("duration") or 0) or None

        file_size_bytes = video_path.stat().st_size

        thumb_path = dest_dir / "thumbnail.jpg"
        if not thumb_path.exists():
            try:
                await extract_thumbnail(video_path, thumb_path, time=5.0)
            except Exception as exc:
                logger.warning("Thumbnail extraction failed: {}", exc)

        factory = get_session_factory()
        async with factory() as session:
            video = Video(
                id=video_id,
                title=title_override or result["title"],
                local_path=str(video_path),
                source_url=url,
                file_size_bytes=file_size_bytes,
                duration_seconds=duration_seconds,
                source_type="youtube",
                status="ready",
                thumbnail_path=str(thumb_path) if thumb_path.exists() else None,
            )
            session.add(video)
            await session.commit()

        _progress[video_id]["status"] = "ready"
        _progress[video_id]["percent"] = 100.0
        logger.info("Download complete: {}", video_id)

    except Exception as exc:
        clean_msg = _ANSI_RE.sub("", str(exc))
        logger.error("Download failed for {}: {}", video_id, clean_msg)
        _progress[video_id] = {
            "percent": 0.0,
            "speed": "—",
            "eta": "—",
            "status": "error",
            "error": clean_msg,
        }


# ── list / get / delete ───────────────────────────────────────────────────────

async def list_videos(
    page: int = 1,
    per_page: int = 20,
    status: Optional[str] = None,
) -> tuple[list[Video], int]:
    factory = get_session_factory()
    async with factory() as session:
        base_stmt = select(Video)
        if status:
            base_stmt = base_stmt.where(Video.status == status)

        count_result = await session.execute(base_stmt)
        total = len(count_result.scalars().all())

        page_stmt = base_stmt.order_by(Video.created_at.desc()).offset((page - 1) * per_page).limit(per_page)
        result = await session.execute(page_stmt)
        return list(result.scalars().all()), total


async def get_video(video_id: str) -> Optional[Video]:
    factory = get_session_factory()
    async with factory() as session:
        result = await session.execute(select(Video).where(Video.id == video_id))
        return result.scalar_one_or_none()


async def delete_video(video_id: str) -> bool:
    factory = get_session_factory()
    async with factory() as session:
        result = await session.execute(select(Video).where(Video.id == video_id))
        video = result.scalar_one_or_none()
        if not video:
            return False
        video_dir = Path(cfg.VIDEOS_DIR) / video_id
        await session.delete(video)
        await session.commit()

    if video_dir.exists():
        try:
            await asyncio.to_thread(shutil.rmtree, str(video_dir))
        except Exception as exc:
            logger.warning("Failed to remove video dir {}: {}", video_dir, exc)

    clear_download_progress(video_id)
    logger.info("Video deleted: {}", video_id)
    return True
