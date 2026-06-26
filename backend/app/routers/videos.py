"""Video management endpoints."""

from __future__ import annotations

from pathlib import Path
from typing import Optional

from fastapi import APIRouter, HTTPException, status
from fastapi.responses import FileResponse
from pydantic import BaseModel, Field

from app.services import video_service
from app.schemas.video import VideoResponse, VideoListResponse

router = APIRouter(prefix="/api/videos", tags=["videos"])


# ── request bodies ────────────────────────────────────────────────────────────

class ImportLocalRequest(BaseModel):
    file_path: str = Field(description="Absolute path to the local video file")
    title: Optional[str] = Field(default=None, description="Override title (defaults to filename)")


class DownloadRequest(BaseModel):
    url: str = Field(description="YouTube or supported video URL")
    title: Optional[str] = Field(default=None)


# ── endpoints ─────────────────────────────────────────────────────────────────

@router.get("", response_model=VideoListResponse, summary="List all videos")
async def list_videos(page: int = 1, per_page: int = 20, status: Optional[str] = None):
    videos, total = await video_service.list_videos(page=page, per_page=per_page, status=status)
    return VideoListResponse(
        items=[VideoResponse.model_validate(v) for v in videos],
        total=total,
        page=page,
        per_page=per_page,
    )


@router.post(
    "/import",
    response_model=VideoResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Import a local video file",
)
async def import_local(body: ImportLocalRequest) -> VideoResponse:
    try:
        video = await video_service.import_local(body.file_path, title=body.title)
    except FileNotFoundError as exc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(exc)) from exc
    except Exception as exc:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR, detail=str(exc)
        ) from exc
    return VideoResponse.model_validate(video)


@router.post(
    "/download",
    status_code=status.HTTP_202_ACCEPTED,
    summary="Start a YouTube download (returns video_id immediately)",
)
async def download_video(body: DownloadRequest) -> dict:
    video_id = await video_service.start_download(body.url, title_override=body.title)
    return {"video_id": video_id, "status": "pending"}


@router.get("/{video_id}", response_model=VideoResponse, summary="Get video by ID")
async def get_video(video_id: str) -> VideoResponse:
    video = await video_service.get_video(video_id)
    if not video:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Video not found")
    return VideoResponse.model_validate(video)


@router.delete("/{video_id}", status_code=status.HTTP_204_NO_CONTENT, summary="Delete a video")
async def delete_video(video_id: str) -> None:
    deleted = await video_service.delete_video(video_id)
    if not deleted:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Video not found")


@router.get("/{video_id}/status", summary="Poll download / processing status")
async def get_status(video_id: str) -> dict:
    progress = video_service.get_download_progress(video_id)
    if progress is not None:
        return {"video_id": video_id, **progress}

    # Check DB for final status
    video = await video_service.get_video(video_id)
    if not video:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Video not found")
    return {"video_id": video_id, "status": video.status, "percent": 100.0}


@router.get("/{video_id}/thumbnail", summary="Serve video thumbnail image")
async def get_thumbnail(video_id: str) -> FileResponse:
    video = await video_service.get_video(video_id)
    if not video:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Video not found")
    if not video.thumbnail_path or not Path(video.thumbnail_path).exists():
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Thumbnail not found")
    return FileResponse(video.thumbnail_path, media_type="image/jpeg")
