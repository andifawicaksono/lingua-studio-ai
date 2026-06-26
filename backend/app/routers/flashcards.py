"""Flashcard deck and quiz session endpoints."""

from __future__ import annotations

from typing import Optional

from fastapi import APIRouter, HTTPException, status
from pydantic import BaseModel, Field

from app.schemas.flashcard import FlashcardDeckResponse, FlashcardResponse
from app.services import flashcard_service
from app.services.flashcard_service import QuizAnswerInput

router = APIRouter(prefix="/api/flashcards", tags=["flashcards"])


# ── request / response models ─────────────────────────────────────────────────

class CreateDeckRequest(BaseModel):
    name:          str           = Field(min_length=1, max_length=200)
    description:   Optional[str] = None
    language_code: str           = Field(min_length=2, max_length=10)


class AddCardRequest(BaseModel):
    vocabulary_id: str


class CreateSessionRequest(BaseModel):
    deck_id:         Optional[str] = None
    quiz_type:       str           = Field(default="flashcard")
    total_questions: int           = Field(default=0, ge=0)


class QuizAnswerBody(BaseModel):
    flashcard_id:  str
    vocabulary_id: Optional[str] = None
    user_answer:   str           = Field(default="")
    correct_answer: str
    is_correct:    bool
    quality:       int           = Field(ge=0, le=5)
    time_taken_ms: Optional[int] = None


class RecordResultsRequest(BaseModel):
    answers:          list[QuizAnswerBody]
    duration_seconds: Optional[int] = None


class DeckWithStatsResponse(FlashcardDeckResponse):
    due_count: int = 0


# ── deck endpoints ────────────────────────────────────────────────────────────

@router.post("/decks", status_code=status.HTTP_201_CREATED, summary="Create a flashcard deck")
async def create_deck(body: CreateDeckRequest) -> FlashcardDeckResponse:
    deck = await flashcard_service.create_deck(
        name=body.name,
        description=body.description,
        language=body.language_code,
    )
    return FlashcardDeckResponse.model_validate(deck)


@router.get("/decks", summary="List all decks with due-for-review counts")
async def list_decks() -> list[DeckWithStatsResponse]:
    decks = await flashcard_service.get_decks()
    result: list[DeckWithStatsResponse] = []
    for deck in decks:
        due = await flashcard_service.get_deck_due_count(deck.id)
        base = FlashcardDeckResponse.model_validate(deck)
        result.append(DeckWithStatsResponse(**base.model_dump(), due_count=due))
    return result


@router.get("/decks/{deck_id}", summary="Get a single deck")
async def get_deck(deck_id: str) -> DeckWithStatsResponse:
    deck = await flashcard_service.get_deck(deck_id)
    if not deck:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Deck not found")
    due = await flashcard_service.get_deck_due_count(deck_id)
    base = FlashcardDeckResponse.model_validate(deck)
    return DeckWithStatsResponse(**base.model_dump(), due_count=due)


@router.delete("/decks/{deck_id}", status_code=status.HTTP_204_NO_CONTENT, summary="Delete a deck")
async def delete_deck(deck_id: str) -> None:
    deleted = await flashcard_service.delete_deck(deck_id)
    if not deleted:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Deck not found")


# ── card endpoints ────────────────────────────────────────────────────────────

@router.post(
    "/decks/{deck_id}/cards",
    status_code=status.HTTP_201_CREATED,
    summary="Add a vocabulary word to a deck as a flashcard",
)
async def add_card(deck_id: str, body: AddCardRequest) -> FlashcardResponse:
    try:
        card = await flashcard_service.add_to_deck(deck_id, body.vocabulary_id)
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(exc)) from exc
    return FlashcardResponse.model_validate(card)


@router.get("/decks/{deck_id}/cards", summary="Get all cards in a deck")
async def get_deck_cards(deck_id: str, shuffled: bool = False) -> list[FlashcardResponse]:
    cards = await flashcard_service.get_deck_cards(deck_id, shuffled=shuffled)
    return [FlashcardResponse.model_validate(c) for c in cards]


# ── quiz session endpoints ────────────────────────────────────────────────────

@router.post(
    "/sessions",
    status_code=status.HTTP_201_CREATED,
    summary="Create a new quiz session",
)
async def create_session(body: CreateSessionRequest) -> dict:
    qs = await flashcard_service.create_quiz_session(
        deck_id=body.deck_id,
        quiz_type=body.quiz_type,
        total_questions=body.total_questions,
    )
    return {
        "id": qs.id,
        "deck_id": qs.deck_id,
        "quiz_type": qs.quiz_type,
        "total_questions": qs.total_questions,
        "created_at": qs.created_at,
    }


@router.post("/sessions/{session_id}/results", summary="Record quiz answers and update SRS")
async def record_results(session_id: str, body: RecordResultsRequest) -> dict:
    answers: list[QuizAnswerInput] = [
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
    qs = await flashcard_service.record_quiz_result(
        session_id=session_id,
        answers=answers,
        duration_seconds=body.duration_seconds,
    )
    if not qs:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Session not found")
    return {
        "id": qs.id,
        "correct_answers": qs.correct_answers,
        "total_questions": qs.total_questions,
        "score_percent": qs.score_percent,
        "duration_seconds": qs.duration_seconds,
        "completed_at": qs.completed_at,
    }
