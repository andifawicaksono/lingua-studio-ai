"""Settings management — key-value CRUD and storage utilities."""

from __future__ import annotations

import asyncio
from datetime import datetime, timezone
from typing import Optional

from sqlalchemy import select

from app.config import get_settings
from app.database.connection import get_session_factory
from app.models.settings import Settings


def _now_iso() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


# ── CRUD ──────────────────────────────────────────────────────────────────────

async def get_all() -> dict[str, str]:
    """Return all settings as {key: value}."""
    factory = get_session_factory()
    async with factory() as session:
        rows = list(
            (await session.execute(select(Settings))).scalars().all()
        )
    return {r.key: r.value for r in rows}


async def get_row(key: str) -> Optional[Settings]:
    """Return a single Settings ORM row or None."""
    factory = get_session_factory()
    async with factory() as session:
        return (
            await session.execute(select(Settings).where(Settings.key == key))
        ).scalar_one_or_none()


async def bulk_update(updates: dict[str, str]) -> dict[str, str]:
    """Upsert multiple settings. Returns the complete settings dict after update."""
    factory = get_session_factory()
    now = _now_iso()
    async with factory() as session:
        for key, value in updates.items():
            row = (
                await session.execute(select(Settings).where(Settings.key == key))
            ).scalar_one_or_none()
            if row is not None:
                row.value = value
                row.updated_at = now
            else:
                session.add(Settings(key=key, value=value, updated_at=now))
        await session.commit()
    return await get_all()


# ── Storage utilities ──────────────────────────────────────────────────────────

def _dir_stats(path: object) -> dict:
    from pathlib import Path

    p = path if isinstance(path, Path) else None
    if p is None or not p.exists():
        return {"size_bytes": 0, "file_count": 0}
    total = 0
    count = 0
    for entry in p.rglob("*"):
        if entry.is_file():
            try:
                total += entry.stat().st_size
                count += 1
            except OSError:
                pass
    return {"size_bytes": total, "file_count": count}


async def get_storage_stats() -> dict:
    """Return per-category disk usage under the app data directory."""
    cfg = get_settings()

    def _compute() -> dict:
        db_path = cfg.DB_PATH
        db_size = db_path.stat().st_size if db_path and db_path.exists() else 0
        return {
            "videos":      _dir_stats(cfg.VIDEOS_DIR),
            "audio_cache": _dir_stats(cfg.AUDIO_CACHE_DIR),
            "subtitles":   _dir_stats(cfg.SUBTITLES_DIR),
            "exports":     _dir_stats(cfg.EXPORTS_DIR),
            "database":    {"size_bytes": db_size, "file_count": 1 if db_size else 0},
            "data_dir":    str(cfg.APP_DATA_DIR),
            "videos_dir":  str(cfg.VIDEOS_DIR),
        }

    return await asyncio.to_thread(_compute)


async def clear_audio_cache() -> dict:
    """Delete all files in the audio_cache directory."""
    cfg = get_settings()

    def _do_clear() -> dict:
        audio_dir = cfg.AUDIO_CACHE_DIR
        deleted = 0
        freed = 0
        if audio_dir and audio_dir.exists():
            for f in audio_dir.iterdir():
                if f.is_file():
                    try:
                        freed += f.stat().st_size
                        f.unlink()
                        deleted += 1
                    except OSError:
                        pass
        return {"deleted_count": deleted, "freed_bytes": freed}

    return await asyncio.to_thread(_do_clear)
