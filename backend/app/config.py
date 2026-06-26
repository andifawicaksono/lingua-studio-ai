from __future__ import annotations

import sys
from functools import lru_cache
from pathlib import Path

from pydantic_settings import BaseSettings, SettingsConfigDict


def _default_app_data_dir() -> Path:
    """Resolve the OS-appropriate app data directory."""
    if sys.platform == "win32":
        import os
        base = Path(os.environ.get("APPDATA", Path.home()))
    elif sys.platform == "darwin":
        base = Path.home() / "Library" / "Application Support"
    else:
        base = Path.home() / ".local" / "share"
    return base / "lingua-studio"


class AppConfig(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )

    APP_NAME: str = "Lingua Studio AI"
    APP_VERSION: str = "0.1.0"

    APP_DATA_DIR: Path = _default_app_data_dir()

    # Sub-directories are derived from APP_DATA_DIR at validation time
    DB_PATH: Path | None = None
    VIDEOS_DIR: Path | None = None
    SUBTITLES_DIR: Path | None = None
    AUDIO_CACHE_DIR: Path | None = None
    EXPORTS_DIR: Path | None = None
    LOGS_DIR: Path | None = None

    WHISPER_MODEL: str = "base"
    MAX_VIDEO_SIZE_MB: int = 2000

    def model_post_init(self, __context: object) -> None:
        """Resolve sub-paths and create all directories."""
        if self.DB_PATH is None:
            object.__setattr__(self, "DB_PATH", self.APP_DATA_DIR / "database" / "lingua.db")
        if self.VIDEOS_DIR is None:
            object.__setattr__(self, "VIDEOS_DIR", self.APP_DATA_DIR / "videos")
        if self.SUBTITLES_DIR is None:
            object.__setattr__(self, "SUBTITLES_DIR", self.APP_DATA_DIR / "subtitles")
        if self.AUDIO_CACHE_DIR is None:
            object.__setattr__(self, "AUDIO_CACHE_DIR", self.APP_DATA_DIR / "audio_cache")
        if self.EXPORTS_DIR is None:
            object.__setattr__(self, "EXPORTS_DIR", self.APP_DATA_DIR / "exports")
        if self.LOGS_DIR is None:
            object.__setattr__(self, "LOGS_DIR", self.APP_DATA_DIR / "logs")

        self._create_directories()

    def _create_directories(self) -> None:
        dirs = [
            self.DB_PATH.parent,  # type: ignore[union-attr]
            self.VIDEOS_DIR,
            self.SUBTITLES_DIR,
            self.AUDIO_CACHE_DIR,
            self.EXPORTS_DIR,
            self.LOGS_DIR,
        ]
        for directory in dirs:
            if directory is not None:
                directory.mkdir(parents=True, exist_ok=True)


@lru_cache(maxsize=1)
def get_settings() -> AppConfig:
    return AppConfig()
