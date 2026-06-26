from __future__ import annotations

from typing import Literal, Optional

from pydantic import BaseModel, ConfigDict, Field, field_validator


class QuizSessionBase(BaseModel):
    deck_id:         Optional[str]                                    = None
    quiz_type:       Literal["multiple_choice", "fill_blank", "listening"]
    total_questions: int                                              = Field(ge=1)


class QuizSessionCreate(QuizSessionBase):
    pass


class QuizSessionUpdate(BaseModel):
    correct_answers: Optional[int]   = Field(default=None, ge=0)
    score_percent:   Optional[float] = Field(default=None, ge=0.0, le=100.0)
    duration_seconds: Optional[int]  = Field(default=None, ge=0)
    completed_at:    Optional[str]   = None


class QuizSessionResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id:               str
    deck_id:          Optional[str]   = None
    quiz_type:        str
    total_questions:  int
    correct_answers:  int
    score_percent:    Optional[float] = None
    duration_seconds: Optional[int]   = None
    completed_at:     Optional[str]   = None
    created_at:       str


# ─── Quiz Answer ──────────────────────────────────────────────────────────────

class QuizAnswerBase(BaseModel):
    session_id:     str
    flashcard_id:   str
    user_answer:    Optional[str] = None
    correct_answer: str
    is_correct:     bool
    time_taken_ms:  Optional[int] = Field(default=None, ge=0)


class QuizAnswerCreate(QuizAnswerBase):
    pass


class QuizAnswerResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id:             str
    session_id:     str
    flashcard_id:   str
    user_answer:    Optional[str] = None
    correct_answer: str
    is_correct:     bool
    time_taken_ms:  Optional[int] = None

    @field_validator("is_correct", mode="before")
    @classmethod
    def _coerce_int_to_bool(cls, v: object) -> bool:
        """SQLite stores is_correct as INTEGER (0/1); coerce to bool."""
        if isinstance(v, int):
            return bool(v)
        return v  # type: ignore[return-value]
