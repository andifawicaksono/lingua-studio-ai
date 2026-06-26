from __future__ import annotations

from typing import Literal, Optional

from pydantic import BaseModel, ConfigDict, Field


class UserVocabularyBase(BaseModel):
    word_id:    str
    video_id:   Optional[str] = None
    segment_id: Optional[str] = None
    notes:      Optional[str] = None


class UserVocabularyCreate(UserVocabularyBase):
    pass


class UserVocabularyUpdate(BaseModel):
    status:          Optional[Literal["new", "learning", "reviewing", "mastered"]] = None
    notes:           Optional[str]   = None
    last_reviewed_at: Optional[str]  = None
    review_count:    Optional[int]   = Field(default=None, ge=0)
    ease_factor:     Optional[float] = Field(default=None, ge=1.0, le=5.0)
    interval_days:   Optional[int]   = Field(default=None, ge=0)
    next_review_at:  Optional[str]   = None


class UserVocabularyResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id:               str
    word_id:          str
    video_id:         Optional[str]   = None
    segment_id:       Optional[str]   = None
    status:           str
    notes:            Optional[str]   = None
    saved_at:         str
    last_reviewed_at: Optional[str]   = None
    review_count:     int
    ease_factor:      float
    interval_days:    int
    next_review_at:   Optional[str]   = None


class VocabularySaveRequest(BaseModel):
    """One-shot request to look up / create a word and save it to vocabulary."""
    word:       str           = Field(min_length=1)
    context:    str           = Field(min_length=1, description="Sentence where the word appeared")
    video_id:   Optional[str] = None
    segment_id: Optional[str] = None
    target_lang: str          = Field(min_length=2, max_length=10)
