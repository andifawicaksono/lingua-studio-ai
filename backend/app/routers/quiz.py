"""Quiz generation and session completion endpoints."""

from __future__ import annotations

from typing import Annotated, Literal, Optional

from fastapi import APIRouter, HTTPException, Query, status
from pydantic import BaseModel, Field

from app.schemas.quiz import QuizSessionResponse
from app.services import quiz_service
from app.services.quiz_service import QuizAnswerInput

router = APIRouter(prefix="/api/quiz", tags=["quiz"])


# ── Request / response models ─────────────────────────────────────────────────

class GenerateQuizRequest(BaseModel):
    deck_id: str
    quiz_type: Literal["multiple_choice", "fill_blank", "listening"] = "multiple_choice"
    count: int = Field(default=10, ge=1, le=30)


class QuizAnswerBody(BaseModel):
    flashcard_id:  str
    vocabulary_id: Optional[str] = None
    user_answer:   str           = Field(default="")
    correct_answer: str
    is_correct:    bool
    quality:       int           = Field(ge=0, le=5)
    time_taken_ms: Optional[int] = None


class CompleteSessionRequest(BaseModel):
    answers:          list[QuizAnswerBody]
    duration_seconds: Optional[int] = None


# ── Endpoints ─────────────────────────────────────────────────────────────────

@router.post("/generate", summary="Generate quiz questions and start a session")
async def generate_quiz(body: GenerateQuizRequest) -> dict:
    try:
        session_id, questions = await quiz_service.generate_and_start(
            deck_id=body.deck_id,
            quiz_type=body.quiz_type,
            count=body.count,
        )
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_422_UNPROCESSABLE_ENTITY, detail=str(exc)) from exc

    return {"session_id": session_id, "questions": list(questions)}


@router.post(
    "/sessions/{session_id}/complete",
    summary="Submit all answers and finalize a quiz session",
)
async def complete_session(session_id: str, body: CompleteSessionRequest) -> dict:
    inputs: list[QuizAnswerInput] = [
        QuizAnswerInput(
            flashcard_id=a.flashcard_id,
            vocabulary_id=a.vocabulary_id,
            user_answer=a.user_answer,
            correct_answer=a.correct_answer,
            is_correct=a.is_correct,
            quality=a.quality,
            time_taken_ms=a.time_taken_ms,
        )
        for a in body.answers
    ]
    result = await quiz_service.complete_quiz_session(
        session_id=session_id,
        answers=inputs,
        duration_seconds=body.duration_seconds,
    )
    if result is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Session not found")
    return result


@router.get("/sessions/recent", summary="List recently completed quiz sessions")
async def recent_sessions(limit: Annotated[int, Query(ge=1, le=50)] = 10) -> list[QuizSessionResponse]:
    sessions = await quiz_service.get_recent_sessions(limit=limit)
    return [QuizSessionResponse.model_validate(s) for s in sessions]
