"""Subtitle parsing, storage, and retrieval service."""

from __future__ import annotations

import re
from pathlib import Path
from typing import Optional
from uuid import uuid4

from loguru import logger
from sqlalchemy import select

from app.database.connection import get_session_factory
from app.models.subtitle import Subtitle, SubtitleSegment


# ── SRT parser ────────────────────────────────────────────────────────────────

_SRT_TIMESTAMP = re.compile(
    r"(\d{2}):(\d{2}):(\d{2})[,.](\d{3})\s*-->\s*(\d{2}):(\d{2}):(\d{2})[,.](\d{3})"
)
_HTML_TAG = re.compile(r"<[^>]+>")


def _srt_ts_to_sec(h: str, m: str, s: str, ms: str) -> float:
    return int(h) * 3600 + int(m) * 60 + int(s) + int(ms) / 1000.0


def parse_srt(content: str) -> list[dict]:
    """Parse SRT text into list of {segment_index, start_time, end_time, text}.

    Times are in seconds (float) to match the DB schema.
    """
    segments: list[dict] = []
    blocks = re.split(r"\n{2,}", content.strip())
    for block in blocks:
        lines = block.strip().splitlines()
        if len(lines) < 2:
            continue
        ts_line = lines[1] if lines[0].isdigit() else lines[0]
        m = _SRT_TIMESTAMP.match(ts_line)
        if not m:
            continue
        start_time = _srt_ts_to_sec(*m.group(1, 2, 3, 4))
        end_time = _srt_ts_to_sec(*m.group(5, 6, 7, 8))
        text_lines = lines[2:] if lines[0].isdigit() else lines[1:]
        text = " ".join(
            _HTML_TAG.sub("", ln).strip() for ln in text_lines if ln.strip()
        )
        if text:
            segments.append({
                "segment_index": len(segments),
                "start_time": start_time,
                "end_time": end_time,
                "text": text,
            })
    return segments


# ── VTT parser ────────────────────────────────────────────────────────────────

_VTT_TIMESTAMP = re.compile(
    r"(\d{2}):(\d{2}):(\d{2})\.(\d{3})\s*-->\s*(\d{2}):(\d{2}):(\d{2})\.(\d{3})"
)
_VTT_TIMESTAMP_SHORT = re.compile(
    r"(\d{2}):(\d{2})\.(\d{3})\s*-->\s*(\d{2}):(\d{2})\.(\d{3})"
)
_VTT_TAG = re.compile(r"<[^>]+>|&amp;|&lt;|&gt;|&nbsp;")
_VTT_CUE_SETTINGS = re.compile(r"\s+\S+:\S+")


def _vtt_ts_long(h, m, s, ms) -> float:
    return int(h) * 3600 + int(m) * 60 + int(s) + int(ms) / 1000.0


def _vtt_ts_short(m, s, ms) -> float:
    return int(m) * 60 + int(s) + int(ms) / 1000.0


def _parse_vtt_timestamp(ts_line: str) -> tuple[float, float] | None:
    """Return (start_sec, end_sec) from a VTT timestamp line, or None if unparseable."""
    clean = _VTT_CUE_SETTINGS.sub("", ts_line).strip()
    m = _VTT_TIMESTAMP.match(clean)
    if m:
        return _vtt_ts_long(*m.group(1, 2, 3, 4)), _vtt_ts_long(*m.group(5, 6, 7, 8))
    m2 = _VTT_TIMESTAMP_SHORT.match(clean)
    if m2:
        return _vtt_ts_short(*m2.group(1, 2, 3)), _vtt_ts_short(*m2.group(4, 5, 6))
    return None


def _find_timestamp_line(lines: list[str]) -> tuple[int, int] | None:
    """Return (line_index, text_start_index) for the first '-->' line, or None."""
    for i, line in enumerate(lines):
        if "-->" in line:
            return i, i + 1
    return None


def parse_vtt(content: str) -> list[dict]:
    """Parse WebVTT text into list of {segment_index, start_time, end_time, text}.

    Times are in seconds (float).
    """
    # Strip WEBVTT header and NOTE blocks
    content = re.sub(r"^WEBVTT[^\n]*\n", "", content, flags=re.MULTILINE)
    content = re.sub(r"NOTE[^\n]*(?:\n(?!\n)[^\n]*)*", "", content)

    segments: list[dict] = []
    for block in re.split(r"\n{2,}", content.strip()):
        lines = block.strip().splitlines()
        if not lines:
            continue

        pos = _find_timestamp_line(lines)
        if pos is None:
            continue

        ts_idx, text_start = pos
        times = _parse_vtt_timestamp(lines[ts_idx])
        if times is None:
            continue

        start_time, end_time = times
        text = " ".join(
            _VTT_TAG.sub("", ln).strip() for ln in lines[text_start:] if ln.strip()
        )
        if text:
            segments.append({
                "segment_index": len(segments),
                "start_time": start_time,
                "end_time": end_time,
                "text": text,
            })
    return segments


# ── DB operations ─────────────────────────────────────────────────────────────

async def save_subtitle(
    video_id: str,
    segments: list[dict],
    language_code: str,
    source: str = "file",
) -> Subtitle:
    """Persist a subtitle track and its segments; overwrites if same source+lang exists."""
    factory = get_session_factory()
    async with factory() as session:
        stmt = select(Subtitle).where(
            Subtitle.video_id == video_id,
            Subtitle.source == source,
            Subtitle.language_code == language_code,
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
            session.add(Subtitle(
                id=subtitle_id,
                video_id=video_id,
                language_code=language_code,
                source=source,
            ))

        for seg in segments:
            session.add(SubtitleSegment(
                id=str(uuid4()),
                subtitle_id=subtitle_id,
                segment_index=seg["segment_index"],
                start_time=seg["start_time"],
                end_time=seg["end_time"],
                text=seg["text"],
                translation=seg.get("translation"),
            ))

        await session.commit()

        stmt2 = select(Subtitle).where(Subtitle.id == subtitle_id)
        result2 = await session.execute(stmt2)
        return result2.scalar_one()


async def get_subtitles_for_video(video_id: str) -> list[Subtitle]:
    factory = get_session_factory()
    async with factory() as session:
        result = await session.execute(
            select(Subtitle).where(Subtitle.video_id == video_id)
        )
        return list(result.scalars().all())


async def get_segments(subtitle_id: str) -> list[SubtitleSegment]:
    factory = get_session_factory()
    async with factory() as session:
        result = await session.execute(
            select(SubtitleSegment)
            .where(SubtitleSegment.subtitle_id == subtitle_id)
            .order_by(SubtitleSegment.segment_index)
        )
        return list(result.scalars().all())


async def get_segments_at_time(subtitle_id: str, time_ms: int) -> list[SubtitleSegment]:
    """Return segments whose time range contains *time_ms*.

    time_ms is the player position in milliseconds; the DB stores seconds.
    """
    time_sec = time_ms / 1000.0
    factory = get_session_factory()
    async with factory() as session:
        result = await session.execute(
            select(SubtitleSegment)
            .where(
                SubtitleSegment.subtitle_id == subtitle_id,
                SubtitleSegment.start_time <= time_sec,
                SubtitleSegment.end_time >= time_sec,
            )
            .order_by(SubtitleSegment.segment_index)
        )
        return list(result.scalars().all())


async def translate_segment(
    segment_id: str,
    translation: str,
) -> Optional[SubtitleSegment]:
    factory = get_session_factory()
    async with factory() as session:
        result = await session.execute(
            select(SubtitleSegment).where(SubtitleSegment.id == segment_id)
        )
        seg = result.scalar_one_or_none()
        if not seg:
            return None
        seg.translation = translation
        await session.commit()
        await session.refresh(seg)
        return seg
