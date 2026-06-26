from __future__ import annotations

from typing import Optional

from pydantic import BaseModel, ConfigDict, Field


class LearningSessionBase(BaseModel):
    video_id:   Optional[str] = None
    started_at: str


class LearningSessionCreate(LearningSessionBase):
    pass


class LearningSessionUpdate(BaseModel):
    ended_at:               Optional[str] = None
    watch_duration_seconds: Optional[int] = Field(default=None, ge=0)
    words_clicked:          Optional[int] = Field(default=None, ge=0)
    words_saved:            Optional[int] = Field(default=None, ge=0)
    sentences_analyzed:     Optional[int] = Field(default=None, ge=0)


class LearningSessionResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id:                     str
    video_id:               Optional[str] = None
    started_at:             str
    ended_at:               Optional[str] = None
    watch_duration_seconds: int
    words_clicked:          int
    words_saved:            int
    sentences_analyzed:     int
