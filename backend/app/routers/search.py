"""Full-text search endpoints — words (FTS5), videos, subtitles, and unified."""

from __future__ import annotations

from typing import Annotated, Optional

from fastapi import APIRouter, Query

from app.services import search_service

router = APIRouter(prefix="/api/search", tags=["search"])


@router.get("", summary="Unified search across words, videos, and subtitles")
async def search_all(
    q: Annotated[str, Query(min_length=1, description="Search query")],
    limit: Annotated[int, Query(ge=1, le=100)] = 20,
) -> dict:
    return await search_service.search_all(q, limit=limit)


@router.get("/words", summary="Search dictionary words using FTS5")
async def search_words(
    q: Annotated[str, Query(min_length=1, description="Search query")],
    language: Optional[str] = None,
    limit: Annotated[int, Query(ge=1, le=100)] = 20,
) -> list[dict]:
    return await search_service.search_words(q, language=language, limit=limit)


@router.get("/videos", summary="Search videos by title")
async def search_videos(
    q: Annotated[str, Query(min_length=1, description="Search query")],
    limit: Annotated[int, Query(ge=1, le=50)] = 10,
) -> list[dict]:
    return await search_service.search_videos(q, limit=limit)


@router.get("/subtitles", summary="Search subtitle segment text")
async def search_subtitles(
    q: Annotated[str, Query(min_length=1, description="Search query")],
    video_id: Optional[str] = None,
    limit: Annotated[int, Query(ge=1, le=100)] = 20,
) -> list[dict]:
    return await search_service.search_subtitles(q, video_id=video_id, limit=limit)
