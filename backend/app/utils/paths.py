"""App data path resolver utilities."""

from __future__ import annotations

import sys
from pathlib import Path


def get_app_data_root() -> Path:
    """Return the OS-appropriate app data root for Lingua Studio."""
    if sys.platform == "win32":
        import os
        base = Path(os.environ.get("APPDATA", Path.home()))
    elif sys.platform == "darwin":
        base = Path.home() / "Library" / "Application Support"
    else:
        base = Path.home() / ".local" / "share"
    return base / "lingua-studio"


def ensure_dir(path: Path) -> Path:
    """Create *path* as a directory (including parents) and return it."""
    path.mkdir(parents=True, exist_ok=True)
    return path


def video_path(filename: str) -> Path:
    from app.config import get_settings
    return ensure_dir(get_settings().VIDEOS_DIR) / filename  # type: ignore[operator]


def subtitle_path(filename: str) -> Path:
    from app.config import get_settings
    return ensure_dir(get_settings().SUBTITLES_DIR) / filename  # type: ignore[operator]


def audio_cache_path(filename: str) -> Path:
    from app.config import get_settings
    return ensure_dir(get_settings().AUDIO_CACHE_DIR) / filename  # type: ignore[operator]


def export_path(filename: str) -> Path:
    from app.config import get_settings
    return ensure_dir(get_settings().EXPORTS_DIR) / filename  # type: ignore[operator]
