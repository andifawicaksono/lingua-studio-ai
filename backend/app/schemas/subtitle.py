from __future__ import annotations

from typing import Literal, Optional

from pydantic import BaseModel, ConfigDict, Field


class SubtitleBase(BaseModel):
    video_id:      str
    language_code: str                                              = Field(min_length=2, max_length=10)
    source:        Literal["whisper", "youtube", "file", "manual"]
    file_path:     Optional[str]                                    = None


class SubtitleCreate(SubtitleBase):
    pass


class SubtitleResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id:            str
    video_id:      str
    language_code: str
    source:        str
    file_path:     Optional[str] = None
    created_at:    str
    segment_count: int           = Field(default=0, description="Number of subtitle segments")


# ─── Subtitle Segments ────────────────────────────────────────────────────────

class SubtitleSegmentBase(BaseModel):
    subtitle_id:   str
    segment_index: int
    start_time:    float = Field(ge=0)
    end_time:      float = Field(ge=0)
    text:          str   = Field(min_length=1)
    translation:   Optional[str] = None


class SubtitleSegmentCreate(SubtitleSegmentBase):
    pass


class SubtitleSegmentUpdate(BaseModel):
    text:        Optional[str] = Field(default=None, min_length=1)
    translation: Optional[str] = None


class SubtitleSegmentBulkCreate(BaseModel):
    subtitle_id: str
    segments:    list[SubtitleSegmentCreate]


class SubtitleSegmentResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id:            str
    subtitle_id:   str
    segment_index: int
    start_time:    float
    end_time:      float
    text:          str
    translation:   Optional[str] = None
