"""Full-text search across words (FTS5), videos, and subtitle segments."""

from __future__ import annotations

import asyncio
from typing import Optional

from sqlalchemy import select, text

from app.database.connection import get_session_factory
from app.models.video import Video


# ── Helpers ───────────────────────────────────────────────────────────────────

def _escape_like(q: str) -> str:
    """Escape special LIKE characters so they match literally."""
    return q.replace("\\", "\\\\").replace("%", "\\%").replace("_", "\\_")


def _fts5_query(q: str) -> str:
    """Wrap query in FTS5 prefix-match syntax with quote escaping."""
    safe = q.strip().replace('"', '""')
    return f'"{safe}"*'


# ── Word search (FTS5) ────────────────────────────────────────────────────────

async def search_words(
    query: str,
    language: Optional[str] = None,
    limit: int = 20,
) -> list[dict]:
    """Query the words_fts virtual table and return matching word records."""
    if not query.strip():
        return []

    factory = get_session_factory()
    fts_q = _fts5_query(query)

    if language:
        sql = text(
            "SELECT w.id, w.word, w.language_code, w.reading, w.definition, w.cefr_level "
            "FROM words_fts "
            "JOIN words w ON words_fts.rowid = w.rowid "
            "WHERE words_fts MATCH :fts_query AND w.language_code = :lang "
            "ORDER BY rank LIMIT :lim"
        )
        params: dict = {"fts_query": fts_q, "lang": language, "lim": limit}
    else:
        sql = text(
            "SELECT w.id, w.word, w.language_code, w.reading, w.definition, w.cefr_level "
            "FROM words_fts "
            "JOIN words w ON words_fts.rowid = w.rowid "
            "WHERE words_fts MATCH :fts_query "
            "ORDER BY rank LIMIT :lim"
        )
        params = {"fts_query": fts_q, "lim": limit}

    async with factory() as session:
        rows = (await session.execute(sql, params)).fetchall()

    return [
        {
            "id": r[0],
            "word": r[1],
            "language_code": r[2],
            "reading": r[3],
            "definition": r[4],
            "cefr_level": r[5],
            "type": "word",
        }
        for r in rows
    ]


# ── Video search (LIKE) ───────────────────────────────────────────────────────

async def search_videos(query: str, limit: int = 10) -> list[dict]:
    """Search videos by title using LIKE."""
    if not query.strip():
        return []

    factory = get_session_factory()
    pattern = f"%{_escape_like(query)}%"

    async with factory() as session:
        rows = (
            await session.execute(
                select(
                    Video.id,
                    Video.title,
                    Video.source_type,
                    Video.duration_seconds,
                    Video.status,
                )
                .where(
                    Video.title.like(pattern, escape="\\"),
                    Video.status == "ready",
                )
                .order_by(Video.created_at.desc())
                .limit(limit)
            )
        ).fetchall()

    return [
        {
            "id": r[0],
            "title": r[1],
            "source_type": r[2],
            "duration_seconds": r[3],
            "status": r[4],
            "type": "video",
        }
        for r in rows
    ]


# ── Subtitle search (LIKE) ────────────────────────────────────────────────────

async def search_subtitles(
    query: str,
    video_id: Optional[str] = None,
    limit: int = 20,
) -> list[dict]:
    """Search subtitle segment text using LIKE, joining to video title."""
    if not query.strip():
        return []

    factory = get_session_factory()
    pattern = f"%{_escape_like(query)}%"

    base_sql = (
        "SELECT ss.id, ss.text, ss.start_time, ss.end_time, s.video_id, v.title "
        "FROM subtitle_segments ss "
        "JOIN subtitles s ON ss.subtitle_id = s.id "
        "JOIN videos v ON s.video_id = v.id "
        "WHERE ss.text LIKE :pattern ESCAPE '\\'"
    )

    if video_id:
        sql = text(base_sql + " AND s.video_id = :vid ORDER BY ss.start_time LIMIT :lim")
        params: dict = {"pattern": pattern, "vid": video_id, "lim": limit}
    else:
        sql = text(base_sql + " ORDER BY ss.start_time LIMIT :lim")
        params = {"pattern": pattern, "lim": limit}

    async with factory() as session:
        rows = (await session.execute(sql, params)).fetchall()

    return [
        {
            "id": r[0],
            "text": r[1],
            "start_time": r[2],
            "end_time": r[3],
            "video_id": r[4],
            "video_title": r[5],
            "type": "subtitle",
        }
        for r in rows
    ]


# ── Unified search ─────────────────────────────────────────────────────────────

async def search_all(query: str, limit: int = 20) -> dict:
    """Run all three searches concurrently and return combined results."""
    word_limit = min(limit // 2, 10)
    sub_limit = min(limit // 2, 10)

    words, videos, subtitles = await asyncio.gather(
        search_words(query, limit=word_limit),
        search_videos(query, limit=5),
        search_subtitles(query, limit=sub_limit),
    )
    return {"words": words, "videos": videos, "subtitles": subtitles}
