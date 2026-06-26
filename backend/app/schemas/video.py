from __future__ import annotations

from typing import Literal, Optional

from pydantic import BaseModel, ConfigDict, Field


class VideoBase(BaseModel):
    title:           str                              = Field(min_length=1, max_length=500)
    source_type:     Literal["local", "youtube"]
    source_url:      Optional[str]                    = None
    local_path:      Optional[str]                    = None
    language_code:   str                              = Field(min_length=2, max_length=10)
    target_language: Optional[str]                    = Field(default=None, min_length=2, max_length=10)


class VideoCreate(VideoBase):
    pass


class VideoUpdate(BaseModel):
    title:             Optional[str]                                                    = Field(default=None, min_length=1, max_length=500)
    thumbnail_path:    Optional[str]                                                    = None
    duration_seconds:  Optional[float]                                                  = Field(default=None, ge=0)
    file_size_bytes:   Optional[int]                                                    = Field(default=None, ge=0)
    status:            Optional[Literal["pending", "downloading", "processing", "ready", "error"]] = None
    error_message:     Optional[str]                                                    = None
    target_language:   Optional[str]                                                    = Field(default=None, min_length=2, max_length=10)


class VideoResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id:               str
    title:            str
    source_type:      str
    source_url:       Optional[str]   = None
    local_path:       Optional[str]   = None
    thumbnail_path:   Optional[str]   = None
    duration_seconds: Optional[float] = None
    file_size_bytes:  Optional[int]   = None
    language_code:    Optional[str]   = None
    target_language:  Optional[str]   = None
    status:           str
    error_message:    Optional[str]   = None
    created_at:       str
    updated_at:       str
    subtitle_count:   int             = Field(default=0, description="Number of subtitle tracks attached to this video")


class VideoListResponse(BaseModel):
    items:    list[VideoResponse]
    total:    int
    page:     int
    per_page: int
