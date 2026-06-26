"""Faster-whisper transcription service with lazy model loading."""

from __future__ import annotations

import asyncio
from pathlib import Path
from typing import Optional
from uuid import uuid4

from loguru import logger
from sqlalchemy import select

from app.config import get_settings
from app.database.connection import get_session_factory
from app.models.subtitle import Subtitle, SubtitleSegment
from app.utils.ffmpeg import extract_audio

cfg = get_settings()


class WhisperService:
    """Singleton wrapper around faster-whisper with lazy model loading."""

    def __init__(self) -> None:
        self._model = None
        self._model_name: Optional[str] = None
        self._lock = asyncio.Lock()

    async def load_model(self, model_name: str = "base", device: str = "cpu") -> None:
        async with self._lock:
            if self._model is not None and self._model_name == model_name:
                return

            logger.info("Loading Whisper model: {}", model_name)

            def _load():
                from faster_whisper import WhisperModel
                return WhisperModel(model_name, device=device, compute_type="int8")

            self._model = await asyncio.to_thread(_load)
            self._model_name = model_name
            logger.info("Whisper model loaded: {}", model_name)

    async def transcribe(
        self,
        audio_path: Path,
        language: Optional[str] = None,
        model_name: str = "base",
    ) -> list[dict]:
        """Return list of segment dicts: {start, end, text} with times in seconds."""
        await self.load_model(model_name)

        def _run():
            segments, _info = self._model.transcribe(
                str(audio_path),
                language=language,
                vad_filter=True,
                word_timestamps=False,
            )
            return [
                {"start": seg.start, "end": seg.end, "text": seg.text.strip()}
                for seg in segments
            ]

        logger.info("Transcribing: {}", audio_path)
        result = await asyncio.to_thread(_run)
        logger.info("Transcription complete: {} segments", len(result))
        return result

    async def transcribe_video(
        self,
        video_id: str,
        video_path: Path,
        language: Optional[str] = None,
        model_name: str = "base",
    ) -> Subtitle:
        """Full pipeline: extract audio → transcribe → save Subtitle + segments to DB."""
        audio_dir = Path(cfg.AUDIO_DIR)
        audio_dir.mkdir(parents=True, exist_ok=True)
        audio_path = audio_dir / f"{video_id}.wav"

        logger.info("Extracting audio for video {}", video_id)
        await extract_audio(video_path, audio_path)

        segments_raw = await self.transcribe(audio_path, language=language, model_name=model_name)

        factory = get_session_factory()
        async with factory() as session:
            stmt = select(Subtitle).where(
                Subtitle.video_id == video_id,
                Subtitle.source == "whisper",
            )
            result = await session.execute(stmt)
            existing = result.scalar_one_or_none()

            if existing:
                subtitle_id = existing.id
                from sqlalchemy import delete as sa_delete
                await session.execute(
                    sa_delete(SubtitleSegment).where(SubtitleSegment.subtitle_id == subtitle_id)
                )
            else:
                subtitle_id = str(uuid4())
                subtitle = Subtitle(
                    id=subtitle_id,
                    video_id=video_id,
                    language_code=language or "auto",
                    source="whisper",
                )
                session.add(subtitle)

            for i, seg in enumerate(segments_raw):
                session.add(SubtitleSegment(
                    id=str(uuid4()),
                    subtitle_id=subtitle_id,
                    segment_index=i,
                    start_time=seg["start"],
                    end_time=seg["end"],
                    text=seg["text"],
                ))

            await session.commit()

            stmt2 = select(Subtitle).where(Subtitle.id == subtitle_id)
            result2 = await session.execute(stmt2)
            subtitle_row = result2.scalar_one()

        logger.info("Whisper subtitle saved: {} segments for video {}", len(segments_raw), video_id)
        return subtitle_row


whisper_service = WhisperService()
