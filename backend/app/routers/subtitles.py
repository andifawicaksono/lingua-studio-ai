"""Subtitle management endpoints."""

from __future__ import annotations

from pathlib import Path
from typing import Optional

from fastapi import APIRouter, HTTPException, status
from pydantic import BaseModel, Field

from app.services import subtitle_service, whisper_service as ws_module
from app.schemas.subtitle import SubtitleResponse, SubtitleSegmentResponse

router = APIRouter(prefix="/api/subtitles", tags=["subtitles"])

_whisper_svc = ws_module.whisper_service


# ── request bodies ────────────────────────────────────────────────────────────

class ParseSubtitleRequest(BaseModel):
    video_id: str
    content: str = Field(description="Raw SRT or VTT text content")
    format: str = Field(default="srt", description="'srt' or 'vtt'")
    language_code: str = Field(default="en")


class TranscribeRequest(BaseModel):
    video_id: str
    video_path: str = Field(description="Absolute path to the video file")
    language: Optional[str] = Field(default=None, description="ISO language code or null for auto-detect")
    model: str = Field(default="base", description="Whisper model name")


class TranslateSegmentRequest(BaseModel):
    translation: str


# ── endpoints ─────────────────────────────────────────────────────────────────

@router.get("/video/{video_id}", summary="List subtitle tracks for a video")
async def get_subtitles_for_video(video_id: str) -> list[SubtitleResponse]:
    subtitles = await subtitle_service.get_subtitles_for_video(video_id)
    return [SubtitleResponse.model_validate(s) for s in subtitles]


@router.post(
    "/parse",
    status_code=status.HTTP_201_CREATED,
    summary="Parse and save SRT/VTT subtitle content",
)
async def parse_subtitle(body: ParseSubtitleRequest) -> SubtitleResponse:
    try:
        if body.format.lower() == "vtt":
            segments = subtitle_service.parse_vtt(body.content)
        else:
            segments = subtitle_service.parse_srt(body.content)
    except Exception as exc:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail=f"Failed to parse {body.format.upper()}: {exc}",
        ) from exc

    if not segments:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail="No subtitle segments were parsed from the provided content.",
        )

    subtitle = await subtitle_service.save_subtitle(
        video_id=body.video_id,
        segments=segments,
        language_code=body.language_code,
        source="file",
    )
    return SubtitleResponse.model_validate(subtitle)


@router.post(
    "/transcribe",
    status_code=status.HTTP_202_ACCEPTED,
    summary="Transcribe video audio with Whisper",
)
async def transcribe_video(body: TranscribeRequest) -> SubtitleResponse:
    video_path = Path(body.video_path)
    if not video_path.exists():
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Video file not found: {body.video_path}",
        )
    try:
        subtitle = await _whisper_svc.transcribe_video(
            video_id=body.video_id,
            video_path=video_path,
            language=body.language,
            model_name=body.model,
        )
    except Exception as exc:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Transcription failed: {exc}",
        ) from exc
    return SubtitleResponse.model_validate(subtitle)


@router.get("/{subtitle_id}/segments", summary="Get all segments for a subtitle track")
async def get_segments(subtitle_id: str) -> list[SubtitleSegmentResponse]:
    segments = await subtitle_service.get_segments(subtitle_id)
    if not segments:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Subtitle track not found or has no segments.",
        )
    return [SubtitleSegmentResponse.model_validate(s) for s in segments]


@router.get("/{subtitle_id}/at", summary="Get segments active at a specific timestamp (ms)")
async def get_segments_at_time(subtitle_id: str, time_ms: int) -> list[SubtitleSegmentResponse]:
    segments = await subtitle_service.get_segments_at_time(subtitle_id, time_ms)
    return [SubtitleSegmentResponse.model_validate(s) for s in segments]


@router.post(
    "/segments/{segment_id}/translate",
    summary="Set or update the translation for a segment",
)
async def translate_segment(
    segment_id: str,
    body: TranslateSegmentRequest,
) -> SubtitleSegmentResponse:
    seg = await subtitle_service.translate_segment(segment_id, body.translation)
    if not seg:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail="Segment not found"
        )
    return SubtitleSegmentResponse.model_validate(seg)
